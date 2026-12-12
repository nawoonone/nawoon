import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
import time
import urllib.error
import urllib.request
import webbrowser
import zipfile
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox

DEFAULT_REPO_URL = "https://github.com/nawoonone/nawoon.git"
DEFAULT_LIVE_URL = "https://nawoon.onrender.com"

# GitHub 단일 파일 하드 리밋 100MB → 여유 두고 90MB부터 차단
SIZE_LIMIT_BYTES = 90 * 1024 * 1024

# GitHub secret scanning / push protection 대상이 되기 쉬운 파일명
SECRET_FILE_NAMES = {
    "api.txt",
    "api_key.txt",
    "openai_api_key.txt",
    "secrets.txt",
    "secret.txt",
    "credentials.txt",
    "credential.txt",
    ".env",
    ".env.local",
    ".env.production",
    ".env.development",
    "render_api_key.txt",
    "github_token.txt",
    "token.txt",
    "keys.txt",
    "private_key.pem",
    "id_rsa",
    "id_ed25519",
}

SECRET_NAME_PATTERNS = (
    re.compile(r"(?i)^.*api[_-]?key.*\.(txt|json|env|cfg|ini)$"),
    re.compile(r"(?i)^.*secret.*\.(txt|json|env|cfg|ini)$"),
    re.compile(r"(?i)^.*credential.*\.(txt|json|env|cfg|ini)$"),
    re.compile(r"(?i)^.*token.*\.(txt|json|env|cfg|ini)$"),
    re.compile(r"(?i)^\.env(\..+)?$"),
)

DOCKERFILE_CONTENT = """FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \\
    PYTHONUNBUFFERED=1 \\
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false \\
    PORT=10000

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir --upgrade pip && \\
    pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 10000
CMD ["sh", "-c", "if [ -f app_final.py ]; then exec streamlit run app_final.py --server.port ${PORT:-10000} --server.address 0.0.0.0 --server.headless true; else exec streamlit run app.py --server.port ${PORT:-10000} --server.address 0.0.0.0 --server.headless true; fi"]
"""

# ZIP에 requirements.txt 가 없을 때 사용하는 기본 의존성
DEFAULT_REQUIREMENTS = """streamlit>=1.28.0
pandas>=2.0.0
numpy>=1.24.0
requests>=2.31.0
python-dotenv>=1.0.0
"""

DOCKERIGNORE_CONTENT = """__pycache__/
*.py[cod]
*.zip
_quick_zip_tmp/
.git/
.venv/
venv/
logs/
*.log
api.txt
.env
.env.*
"""

GITIGNORE_CONTENT = """# 대용량/압축 (GitHub 100MB 제한)
*.zip
*.rar
*.7z
*.tar
*.tar.gz
*.tgz
_quick_zip_tmp/

# 비밀/키 파일 (GitHub secret scanning 차단)
api.txt
api_key.txt
openai_api_key.txt
secrets.txt
secret.txt
credentials.txt
credential.txt
token.txt
keys.txt
.env
.env.*
*.pem
id_rsa
id_ed25519
deploy_prefs.json

# 파이썬/캐시
__pycache__/
*.py[cod]
.venv/
venv/
logs/
*.log
.DS_Store
Thumbs.db
"""

RENDER_YAML = """services:
  - type: web
    name: nawoon
    runtime: python
    buildCommand: pip install -r requirements.txt
    startCommand: if [ -f app_final.py ]; then streamlit run app_final.py --server.port $PORT --server.address 0.0.0.0 --server.headless true; else streamlit run app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true; fi
    envVars:
      - key: PYTHON_VERSION
        value: 3.11.9
      - key: STREAMLIT_BROWSER_GATHER_USAGE_STATS
        value: "false"
"""

HOOK_RE = re.compile(r"https://api\.render\.com/deploy/srv-[a-zA-Z0-9_-]+\?key=[a-zA-Z0-9_-]+")
API_KEY_RE = re.compile(r"\brnd_[a-zA-Z0-9]{20,}\b")
SERVICE_ID_RE = re.compile(r"\bsrv-[a-zA-Z0-9]{15,}\b")


class QuickDeployApp:
    def __init__(self, root: tk.Tk, base_dir: Path) -> None:
        self.root = root
        self.base_dir = base_dir
        self.prefs_file = base_dir / "deploy_prefs.json"
        self.root.title("나운명리 원클릭 업로드 · 배포기 (v12.1 requirements수정)")
        self.root.geometry("800x630")
        self.root.configure(bg="#12151c")

        saved = self._load_prefs()
        self.target_dir = tk.StringVar(value=saved.get("target_dir") or str(base_dir))
        self.source_path = tk.StringVar(value=saved.get("source_path") or "")
        self.repo_url = tk.StringVar(value=saved.get("repo_url") or os.getenv("GIT_REPO_URL", DEFAULT_REPO_URL))
        self.live_url = tk.StringVar(value=saved.get("live_url") or os.getenv("RENDER_SERVICE_URL", DEFAULT_LIVE_URL))
        self.deploy_hook = tk.StringVar(value=saved.get("deploy_hook") or os.getenv("RENDER_DEPLOY_HOOK", ""))
        self.render_api_key = tk.StringVar(value=saved.get("render_api_key") or os.getenv("RENDER_API_KEY", ""))
        self.render_service_id = tk.StringVar(value=saved.get("render_service_id") or os.getenv("RENDER_SERVICE_ID", ""))
        self.commit_msg = tk.StringVar(value="")
        self.running = False
        self.api_auth_failed = False
        # 다중 파일 선택 시 경로 목록 (세미콜론 구분 source_path 와 병행)
        self._multi_files: list[str] = []

        self._build_ui()
        self._bind_auto_save()
        self._auto_fill_all()

    def _load_prefs(self) -> dict:
        if self.prefs_file.is_file():
            try:
                return json.loads(self.prefs_file.read_text(encoding="utf-8"))
            except Exception:
                return {}
        return {}

    def _save_prefs(self, *_: object) -> None:
        data = {
            "target_dir": self.target_dir.get().strip(),
            "source_path": self.source_path.get().strip(),
            "repo_url": self.repo_url.get().strip(),
            "live_url": self.live_url.get().strip(),
            "deploy_hook": self.deploy_hook.get().strip(),
            "render_api_key": self.render_api_key.get().strip(),
            "render_service_id": self.render_service_id.get().strip(),
        }
        try:
            self.prefs_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _bind_auto_save(self) -> None:
        for var in (
            self.target_dir,
            self.source_path,
            self.repo_url,
            self.live_url,
            self.deploy_hook,
            self.render_api_key,
            self.render_service_id,
        ):
            var.trace_add("write", self._save_prefs)

    def _build_ui(self) -> None:
        fg = "#f3f4f6"
        muted = "#9ca3af"
        card = "#1b202c"
        entry_bg = "#252c3b"
        accent = "#eab308"

        header = tk.Frame(self.root, bg="#12151c", padx=18, pady=10)
        header.pack(fill="x")
        tk.Label(
            header,
            text="파일 업로드 & Render 실반영 검증 원클릭 실행기  [v12]",
            font=("맑은 고딕", 13, "bold"),
            bg="#12151c",
            fg=accent,
        ).pack(anchor="w")
        tk.Label(
            header,
            text="동일파일 삭제후교체 · ZIP완전교체 · 시크릿/대용량차단 · Git이력초기화 · 강제푸시 · Render검증",
            font=("맑은 고딕", 9),
            bg="#12151c",
            fg=muted,
        ).pack(anchor="w", pady=(2, 0))

        form = tk.Frame(self.root, bg=card, padx=14, pady=10)
        form.pack(fill="x", padx=18)

        def add_row(r: int, label: str, var: tk.StringVar, browse_mode: str | None = None) -> None:
            tk.Label(form, text=label, font=("맑은 고딕", 9, "bold"), bg=card, fg=fg, width=14, anchor="w").grid(
                row=r, column=0, sticky="w", pady=3
            )
            ent = tk.Entry(
                form,
                textvariable=var,
                font=("맑은 고딕", 9),
                bg=entry_bg,
                fg=fg,
                insertbackground=fg,
                relief="flat",
            )
            ent.grid(row=r, column=1, sticky="ew", padx=(4, 6), pady=3, ipady=3)
            if browse_mode == "zip_or_file":
                tk.Button(
                    form,
                    text="ZIP/파일 선택",
                    font=("맑은 고딕", 8, "bold"),
                    bg="#374151",
                    fg=fg,
                    relief="flat",
                    command=self._pick_file,
                ).grid(row=r, column=2, padx=2)
                tk.Button(
                    form,
                    text="폴더 선택",
                    font=("맑은 고딕", 8, "bold"),
                    bg="#374151",
                    fg=fg,
                    relief="flat",
                    command=self._pick_source_dir,
                ).grid(row=r, column=3, padx=2)
            elif browse_mode == "repo_dir":
                tk.Button(
                    form,
                    text="프로젝트 폴더",
                    font=("맑은 고딕", 8, "bold"),
                    bg="#374151",
                    fg=fg,
                    relief="flat",
                    command=self._pick_target_dir,
                ).grid(row=r, column=2, columnspan=2, padx=2, sticky="ew")
            elif browse_mode == "rescan":
                tk.Button(
                    form,
                    text="PC 자동탐색",
                    font=("맑은 고딕", 8, "bold"),
                    bg="#374151",
                    fg=fg,
                    relief="flat",
                    command=self._auto_fill_all,
                ).grid(row=r, column=2, columnspan=2, padx=2, sticky="ew")

        form.columnconfigure(1, weight=1)
        add_row(0, "업로드 대상", self.source_path, "zip_or_file")
        add_row(1, "로컬 저장소", self.target_dir, "repo_dir")
        add_row(2, "GitHub URL", self.repo_url)
        add_row(3, "Render Hook", self.deploy_hook, "rescan")
        add_row(4, "Render API Key", self.render_api_key)
        add_row(5, "Service ID", self.render_service_id)
        add_row(6, "라이브 URL", self.live_url)
        add_row(7, "커밋 메모", self.commit_msg)

        btn_bar = tk.Frame(self.root, bg="#12151c", padx=18, pady=8)
        btn_bar.pack(fill="x")

        self.run_btn = tk.Button(
            btn_bar,
            text="▶ 첨부파일 교체 + 배포 + 검증 시작",
            font=("맑은 고딕", 10, "bold"),
            bg=accent,
            fg="#111827",
            activebackground="#facc15",
            relief="flat",
            padx=14,
            pady=7,
            command=self._start_deploy,
        )
        self.run_btn.pack(side="left")

        tk.Button(
            btn_bar,
            text="🔑 Render 대시보드 열기",
            font=("맑은 고딕", 9),
            bg="#252c3b",
            fg=fg,
            relief="flat",
            padx=10,
            pady=7,
            command=lambda: webbrowser.open("https://dashboard.render.com"),
        ).pack(side="left", padx=(8, 0))

        tk.Button(
            btn_bar,
            text="로그 지우기",
            font=("맑은 고딕", 9),
            bg="#252c3b",
            fg=fg,
            relief="flat",
            padx=10,
            pady=7,
            command=self._clear_log,
        ).pack(side="right")

        self.log_box = tk.Text(
            self.root,
            font=("Consolas", 9),
            bg="#0b0e14",
            fg="#e5e7eb",
            insertbackground=fg,
            relief="flat",
            padx=10,
            pady=10,
        )
        self.log_box.pack(fill="both", expand=True, padx=18, pady=(0, 14))

    def _scan_pc_credentials(self) -> tuple[str, str, str]:
        hook = self.deploy_hook.get().strip()
        api_key = self.render_api_key.get().strip()
        service_id = self.render_service_id.get().strip()

        scan_roots = [
            self.base_dir,
            Path.home() / "Desktop",
            Path.home() / "Downloads",
            Path.home() / "Documents",
            Path.home() / "Desktop" / "saju_ml_FINAL",
        ]
        allowed_exts = {".env", ".txt", ".json", ".bat", ".ps1", ".py", ".yaml", ".yml", ".cfg", ".ini"}
        skip_dirs = {".git", "__pycache__", ".venv", "venv", "node_modules"}

        for root_p in scan_roots:
            if not root_p.is_dir():
                continue
            for dirpath, dirnames, filenames in os.walk(root_p):
                dirnames[:] = [d for d in dirnames if d not in skip_dirs]
                depth = len(Path(dirpath).relative_to(root_p).parts)
                if depth > 3:
                    dirnames[:] = []
                    continue
                for fname in filenames:
                    fp = Path(dirpath) / fname
                    if fp.suffix.lower() not in allowed_exts and not fname.startswith(".env"):
                        continue
                    try:
                        if fp.stat().st_size > 512 * 1024:
                            continue
                        txt = fp.read_text(encoding="utf-8", errors="ignore")
                    except Exception:
                        continue

                    if not hook:
                        m_h = HOOK_RE.search(txt)
                        if m_h and "YOUR_SERVICE_ID" not in m_h.group(0):
                            hook = m_h.group(0)
                    if not api_key:
                        m_k = API_KEY_RE.search(txt)
                        if m_k:
                            api_key = m_k.group(0)
                    if not service_id:
                        m_s = SERVICE_ID_RE.search(txt)
                        if m_s and "YOUR_SERVICE_ID" not in m_s.group(0):
                            service_id = m_s.group(0)
                    if hook and api_key and service_id:
                        return hook, api_key, service_id

        return hook, api_key, service_id

    def _discover_service_id_via_api(self, api_key: str) -> str:
        if not api_key or self.api_auth_failed:
            return ""
        req = urllib.request.Request(
            "https://api.render.com/v1/services?limit=20",
            headers={"Authorization": f"Bearer {api_key}", "User-Agent": "nawoon-quick-gui/12.0"},
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                items = json.loads(resp.read().decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                self.api_auth_failed = True
                self._log(f"[경고] Render API 키 인증 실패(HTTP {e.code}) — Auto-Deploy/라이브 검증으로 진행합니다.")
                return ""
            raise
        if not isinstance(items, list):
            return ""
        live_host = self.live_url.get().strip().replace("https://", "").replace("http://", "").rstrip("/")
        for entry in items:
            svc = entry.get("service", entry)
            sid = svc.get("id", "")
            name = (svc.get("name") or "").lower()
            svc_url = ((svc.get("serviceDetails") or {}).get("url") or "").lower()
            if live_host and live_host.lower() in svc_url:
                return sid
            if "nawoon" in name:
                return sid
        if items:
            first = items[0].get("service", items[0])
            return first.get("id", "")
        return ""

    def _auto_fill_all(self) -> None:
        hook, api_key, service_id = self._scan_pc_credentials()
        if hook and not self.deploy_hook.get().strip():
            self.deploy_hook.set(hook)
        if api_key and not self.render_api_key.get().strip():
            self.render_api_key.set(api_key)
        if service_id and not self.render_service_id.get().strip():
            self.render_service_id.set(service_id)

        if self.render_api_key.get().strip() and not self.render_service_id.get().strip():
            def fetch_sid() -> None:
                try:
                    sid = self._discover_service_id_via_api(self.render_api_key.get().strip())
                    if sid:
                        self.root.after(0, lambda: self.render_service_id.set(sid))
                except Exception:
                    pass

            threading.Thread(target=fetch_sid, daemon=True).start()

        self._save_prefs()

    def _pick_file(self) -> None:
        """ZIP 1개 또는 일반 파일 여러 개 선택 가능."""
        paths = filedialog.askopenfilenames(
            title="업로드할 ZIP 또는 파일 선택 (여러 개 가능)",
            filetypes=[
                ("ZIP / 소스 파일", "*.zip *.py *.txt *.json *.yaml *.yml *.md *.toml *.cfg *.ini *.html *.css *.js"),
                ("ZIP 파일", "*.zip"),
                ("모든 파일", "*.*"),
            ],
        )
        if not paths:
            return
        path_list = [str(p) for p in paths]
        self._multi_files = path_list
        if len(path_list) == 1:
            self.source_path.set(path_list[0])
        else:
            # 여러 파일이면 세미콜론으로 표시
            self.source_path.set("; ".join(path_list))

    def _pick_source_dir(self) -> None:
        p = filedialog.askdirectory(title="업로드할 소스 폴더 선택")
        if p:
            self._multi_files = []
            self.source_path.set(p)

    def _pick_target_dir(self) -> None:
        p = filedialog.askdirectory(title="로컬 Git 저장소 폴더 선택")
        if p:
            self.target_dir.set(p)

    def _clear_log(self) -> None:
        self.log_box.delete("1.0", "end")

    def _log(self, msg: str) -> None:
        def append() -> None:
            self.log_box.insert("end", msg + "\n")
            self.log_box.see("end")

        self.root.after(0, append)

    def _run_cmd(self, args: list[str], cwd: Path, check: bool = False) -> tuple[int, str]:
        proc = subprocess.run(
            args,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        out = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
        if check and proc.returncode != 0:
            raise RuntimeError(f"{' '.join(args)} 실패:\n{out}")
        return proc.returncode, out

    def _ensure_deploy_files(self, target_dir: Path) -> None:
        (target_dir / "Dockerfile").write_text(DOCKERFILE_CONTENT, encoding="utf-8")
        (target_dir / ".dockerignore").write_text(DOCKERIGNORE_CONTENT, encoding="utf-8")
        (target_dir / "render.yaml").write_text(RENDER_YAML, encoding="utf-8")
        (target_dir / ".gitignore").write_text(GITIGNORE_CONTENT, encoding="utf-8")

        # requirements.txt 가 없거나 비어 있으면 기본값 생성 (Docker COPY 실패 방지)
        req_path = target_dir / "requirements.txt"
        need_default = True
        if req_path.is_file():
            try:
                content = req_path.read_text(encoding="utf-8", errors="ignore").strip()
                if content:
                    need_default = False
            except Exception:
                pass
        if need_default:
            req_path.write_text(DEFAULT_REQUIREMENTS, encoding="utf-8")
            self._log("[1/4] requirements.txt 없음 → 기본 의존성 파일 자동 생성")
        else:
            # streamlit 이 빠져 있으면 한 줄 추가
            try:
                txt = req_path.read_text(encoding="utf-8", errors="ignore")
                if "streamlit" not in txt.lower():
                    req_path.write_text(txt.rstrip() + "\nstreamlit>=1.28.0\n", encoding="utf-8")
                    self._log("[1/4] requirements.txt 에 streamlit 추가")
            except Exception:
                pass

        entry_name = "app_final.py" if (target_dir / "app_final.py").exists() else "app.py"
        self._log(f"[1/4] Dockerfile · render.yaml · .gitignore · requirements.txt 준비 완료 (시작 파일: {entry_name})")

    def _clean_existing_project_files(self, target_dir: Path, keep_names: set[str]) -> None:
        for item in target_dir.iterdir():
            if item.name in keep_names:
                continue
            if item.is_dir():
                shutil.rmtree(item, ignore_errors=True)
            else:
                item.unlink(missing_ok=True)
        self._log("[1/4] 기존 프로젝트 파일·폴더 완전 초기화 완료")

    @staticmethod
    def _is_secret_filename(name: str) -> bool:
        lower = name.lower()
        if lower in SECRET_FILE_NAMES or name in SECRET_FILE_NAMES:
            return True
        for pat in SECRET_NAME_PATTERNS:
            if pat.match(name):
                return True
        return False

    def _remove_blocked_files(self, target_dir: Path) -> list[str]:
        """ZIP/대용량/시크릿 파일을 디스크에서 제거 (Git에 올리지 않음)."""
        removed: list[str] = []
        for dirpath, dirnames, filenames in os.walk(target_dir, topdown=True):
            dirnames[:] = [d for d in dirnames if d != ".git"]
            for fname in filenames:
                fp = Path(dirpath) / fname
                try:
                    sz = fp.stat().st_size
                except Exception:
                    continue

                is_archive = fname.lower().endswith((".zip", ".rar", ".7z", ".tar", ".tgz")) or fname.lower().endswith(
                    ".tar.gz"
                )
                is_large = sz > SIZE_LIMIT_BYTES
                is_secret = self._is_secret_filename(fname)

                if is_archive or is_large or is_secret:
                    try:
                        size_mb = sz / (1024 * 1024)
                        rel = str(fp.relative_to(target_dir))
                        reason = []
                        if is_archive:
                            reason.append("압축")
                        if is_large:
                            reason.append(f"{size_mb:.1f}MB")
                        if is_secret:
                            reason.append("시크릿")
                        fp.unlink(missing_ok=True)
                        removed.append(f"{rel}[{'+'.join(reason)}]")
                    except Exception as e:
                        self._log(f"[경고] 파일 삭제 실패: {fp} ({e})")

        if removed:
            self._log(f"[차단] 제외된 파일: {', '.join(removed)}")
        else:
            self._log("[차단] 제외할 ZIP/대용량/시크릿 파일 없음")
        return removed

    def _replace_same_name_file(self, src_file: Path, dest_file: Path) -> str:
        """
        동일 이름(경로) 파일이 있으면 먼저 삭제한 뒤 첨부 파일로 교체.
        반환: '교체' | '신규' | '생략'
        """
        if self._is_secret_filename(src_file.name):
            return "생략(시크릿)"
        if src_file.suffix.lower() in {".zip", ".rar", ".7z"}:
            return "생략(압축)"
        try:
            if src_file.stat().st_size > SIZE_LIMIT_BYTES:
                return "생략(대용량)"
        except Exception:
            return "생략(읽기실패)"

        dest_file.parent.mkdir(parents=True, exist_ok=True)
        if dest_file.exists():
            try:
                if dest_file.is_dir():
                    shutil.rmtree(dest_file, ignore_errors=True)
                else:
                    dest_file.unlink(missing_ok=True)
            except Exception as e:
                self._log(f"  [경고] 기존 파일 삭제 실패 {dest_file.name}: {e}")
            shutil.copy2(src_file, dest_file)
            return "교체"
        shutil.copy2(src_file, dest_file)
        return "신규"

    def _replace_files_from_list(self, file_paths: list[Path], target_dir: Path) -> None:
        """여러 첨부 파일을 대상 폴더에 동일 이름 기준 삭제 후 교체."""
        replaced = 0
        created = 0
        skipped = 0
        for src in file_paths:
            if not src.is_file():
                continue
            dest = target_dir / src.name
            result = self._replace_same_name_file(src, dest)
            if result == "교체":
                replaced += 1
                self._log(f"  [교체] {src.name}")
            elif result == "신규":
                created += 1
                self._log(f"  [신규] {src.name}")
            else:
                skipped += 1
                self._log(f"  [{result}] {src.name}")
        self._log(f"[1/4] 첨부 파일 처리 완료 — 교체 {replaced} / 신규 {created} / 생략 {skipped}")

    def _parse_source_inputs(self, src_str: str) -> list[Path]:
        """source_path 문자열 또는 multi_files 에서 실제 경로 목록 추출."""
        paths: list[Path] = []
        if self._multi_files:
            for p in self._multi_files:
                pp = Path(p.strip())
                if pp.exists():
                    paths.append(pp)
            if paths:
                return paths
        # 세미콜론/파이프 구분 다중 경로
        raw = src_str.strip()
        if not raw:
            return []
        for part in re.split(r"[;|]", raw):
            part = part.strip().strip('"').strip("'")
            if not part:
                continue
            pp = Path(part)
            if pp.exists():
                paths.append(pp)
        return paths

    def _apply_source(self, src_str: str, target_dir: Path) -> None:
        preserve = {
            ".git",
            ".github",
            ".venv",
            "venv",
            "quick_upload_deploy.py",
            "시작_업로드배포.bat",
            "deploy_prefs.json",
            "_quick_zip_tmp",
        }

        inputs = self._parse_source_inputs(src_str)

        if not inputs:
            self._log("[1/4] 별도 선택 파일 없음 — 현재 저장소 폴더 기준으로 진행")
            self._ensure_deploy_files(target_dir)
            self._remove_blocked_files(target_dir)
            return

        # ----- 단일 ZIP → 완전 교체 -----
        if len(inputs) == 1 and inputs[0].is_file() and inputs[0].suffix.lower() == ".zip":
            src = inputs[0]
            self._log(f"[1/4] 새 ZIP으로 기존 파일 완전 교체 중: {src.name}")
            tmp_dir = target_dir / "_quick_zip_tmp"
            if tmp_dir.exists():
                shutil.rmtree(tmp_dir, ignore_errors=True)
            tmp_dir.mkdir(parents=True, exist_ok=True)

            with zipfile.ZipFile(src, "r") as zf:
                zf.extractall(tmp_dir)

            for nested_name in ("saju_ml_FINAL", "DEPLOY_READY"):
                nested = tmp_dir / nested_name
                if nested.is_dir():
                    for item in nested.iterdir():
                        dest = tmp_dir / item.name
                        if item.is_dir():
                            shutil.copytree(item, dest, dirs_exist_ok=True)
                        else:
                            shutil.copy2(item, dest)
                    shutil.rmtree(nested, ignore_errors=True)

            dup_bot = tmp_dir / "bot_backend" / "bot_backend"
            if dup_bot.is_dir():
                shutil.rmtree(dup_bot, ignore_errors=True)

            for c in tmp_dir.rglob("__pycache__"):
                shutil.rmtree(c, ignore_errors=True)
            for pyc in tmp_dir.rglob("*.pyc"):
                pyc.unlink(missing_ok=True)
            logs_d = tmp_dir / "logs"
            if logs_d.is_dir():
                shutil.rmtree(logs_d, ignore_errors=True)

            # 임시 폴더 내 차단 대상 제거
            for z in list(tmp_dir.rglob("*")):
                if z.is_file() and (
                    z.suffix.lower() in {".zip", ".rar", ".7z"}
                    or self._is_secret_filename(z.name)
                    or z.stat().st_size > SIZE_LIMIT_BYTES
                ):
                    z.unlink(missing_ok=True)

            self._clean_existing_project_files(target_dir, preserve)

            # ZIP 내용: 동일 이름 파일이 있으면 삭제 후 교체 (폴더는 통째 복사)
            for item in tmp_dir.iterdir():
                if item.name in preserve:
                    continue
                if item.is_file() and (
                    item.suffix.lower() in {".zip", ".rar", ".7z"} or self._is_secret_filename(item.name)
                ):
                    continue
                dest = target_dir / item.name
                if item.is_dir():
                    if dest.exists():
                        shutil.rmtree(dest, ignore_errors=True)
                    shutil.copytree(item, dest)
                    self._log(f"  [교체/폴더] {item.name}")
                else:
                    if item.stat().st_size > SIZE_LIMIT_BYTES:
                        continue
                    result = self._replace_same_name_file(item, dest)
                    self._log(f"  [{result}] {item.name}")

            shutil.rmtree(tmp_dir, ignore_errors=True)

            if src.resolve().parent == target_dir.resolve():
                try:
                    src.unlink(missing_ok=True)
                    self._log(f"[1/4] 원본 ZIP 삭제 완료: {src.name}")
                except Exception as e:
                    self._log(f"[1/4] 원본 ZIP 삭제 실패(무시): {e}")

        # ----- 단일/다중 일반 파일 → 동일 이름만 삭제 후 교체 (나머지 유지) -----
        elif all(p.is_file() for p in inputs):
            self._log(f"[1/4] 첨부 파일 {len(inputs)}개 — 동일 이름 파일 삭제 후 교체")
            self._replace_files_from_list(inputs, target_dir)

        # ----- 폴더 → 완전 동기화 (동일 이름 삭제 후 교체) -----
        elif len(inputs) == 1 and inputs[0].is_dir() and inputs[0].resolve() != target_dir.resolve():
            src = inputs[0]
            self._log(f"[1/4] 폴더 완전 교체 동기화: {src.name}")
            self._clean_existing_project_files(target_dir, preserve)
            for item in src.iterdir():
                if item.name in preserve or item.name in {"__pycache__", "logs"}:
                    continue
                if item.is_file() and (
                    item.suffix.lower() in {".zip", ".rar", ".7z"}
                    or self._is_secret_filename(item.name)
                    or item.stat().st_size > SIZE_LIMIT_BYTES
                ):
                    continue
                dest = target_dir / item.name
                if item.is_dir():
                    if dest.exists():
                        shutil.rmtree(dest, ignore_errors=True)
                    shutil.copytree(item, dest)
                    self._log(f"  [교체/폴더] {item.name}")
                else:
                    result = self._replace_same_name_file(item, dest)
                    self._log(f"  [{result}] {item.name}")
        else:
            self._log("[1/4] 대상 저장소 폴더 직접 사용 — 기존 파일 유지 후 배포 설정만 갱신")

        self._ensure_deploy_files(target_dir)
        self._remove_blocked_files(target_dir)

    def _local_app_fingerprint(self, target_dir: Path) -> str:
        entry = target_dir / "app_final.py"
        if not entry.exists():
            entry = target_dir / "app.py"
        if not entry.exists():
            return "NO_APP"
        return f"{entry.name}:{hashlib.sha256(entry.read_bytes()).hexdigest()[:10]}"

    def _trigger_render(self) -> str:
        hook = self.deploy_hook.get().strip()
        api_key = self.render_api_key.get().strip()
        service_id = self.render_service_id.get().strip()

        if hook and "YOUR_SERVICE_ID" not in hook:
            try:
                req = urllib.request.Request(hook, method="POST", headers={"User-Agent": "nawoon-quick-gui/12.0"})
                with urllib.request.urlopen(req, timeout=20) as resp:
                    return f"Render Deploy Hook 호출 성공 (HTTP {resp.status})"
            except Exception as e:
                self._log(f"  [주의] Deploy Hook 호출 실패({e}) — Auto-Deploy로 계속 진행합니다.")

        if api_key and service_id and not self.api_auth_failed:
            url = f"https://api.render.com/v1/services/{service_id}/deploys"
            req = urllib.request.Request(
                url,
                data=b'{"clearCache":"clear"}',
                method="POST",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                    "User-Agent": "nawoon-quick-gui/12.0",
                },
            )
            try:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    data = json.loads(resp.read().decode("utf-8", errors="replace"))
                    dep_id = data.get("id") or (data.get("deploy") or {}).get("id", "")
                    return f"Render API (캐시클리어 재배포) 요청 성공 (deploy_id={dep_id})"
            except urllib.error.HTTPError as e:
                if e.code in (401, 403):
                    self.api_auth_failed = True
                    return f"Render API 인증 실패(HTTP {e.code}) — Auto-Deploy/라이브 검증으로 계속 진행합니다."
                return f"Render API 호출 오류(HTTP {e.code}) — Auto-Deploy로 계속 진행합니다."
            except Exception as e:
                return f"Render API 호출 주의({e}) — Auto-Deploy로 계속 진행합니다."

        return "GitHub 푸시 완료 — Render Auto-Deploy 반영 대기"

    def _fetch_live_snapshot(self, url: str) -> tuple[int, str, str]:
        sep = "&" if "?" in url else "?"
        probe = f"{url.rstrip('/')}{sep}_v={int(time.time() * 1000)}"
        req = urllib.request.Request(
            probe,
            headers={
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "User-Agent": "nawoon-quick-gui/12.0",
            },
        )
        with urllib.request.urlopen(req, timeout=25) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            m = re.search(r"<title>(.*?)</title>", raw, re.IGNORECASE | re.DOTALL)
            title = re.sub(r"\s+", " ", m.group(1)).strip() if m else "NO_TITLE"
            digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:10]
            return resp.status, f"status={resp.status} bytes={len(raw)} title={title[:36]} hash={digest}", raw

    def _verify_render_deployment(self, url: str, before_sig: str, commit_sha: str, timeout_sec: int = 240) -> None:
        url = url.strip()
        if not url:
            self._log("  [검증생략] 라이브 URL 미입력")
            return

        api_key = self.render_api_key.get().strip()
        service_id = self.render_service_id.get().strip()
        deadline = time.time() + timeout_sec
        changed = False
        last_summary = ""

        while time.time() < deadline:
            if api_key and service_id and not self.api_auth_failed:
                try:
                    d_url = f"https://api.render.com/v1/services/{service_id}/deploys?limit=1"
                    d_req = urllib.request.Request(
                        d_url,
                        headers={"Authorization": f"Bearer {api_key}", "User-Agent": "nawoon-quick-gui/12.0"},
                    )
                    with urllib.request.urlopen(d_req, timeout=15) as d_resp:
                        items = json.loads(d_resp.read().decode("utf-8", errors="replace"))
                        if isinstance(items, list) and items:
                            dep = items[0].get("deploy", items[0])
                            status = dep.get("status", "")
                            dep_commit = (dep.get("commit") or {}).get("id", "")[:7]
                            if dep_commit == commit_sha[:7]:
                                self._log(f"  [Render API] 커밋 {dep_commit} 상태={status}")
                                if status == "live":
                                    changed = True
                                    break
                                if status in ("build_failed", "update_failed", "canceled"):
                                    self._log(f"  [빌드실패] 커밋 {dep_commit} 배포 실패(status={status}).")
                                    return
                            else:
                                self._log(f"  [Render API] 현재 배포 커밋={dep_commit} (목표={commit_sha[:7]}) 대기중...")
                except urllib.error.HTTPError as e:
                    if e.code in (401, 403):
                        self.api_auth_failed = True
                        self._log(f"  [안내] Render API 인증 실패(HTTP {e.code}) — 라이브 URL 응답 변화로 직접 검증합니다.")
                    else:
                        self._log(f"  [Render API 조회 주의] HTTP {e.code}")
                except Exception as e:
                    self._log(f"  [Render API 조회 주의] {e}")

            try:
                code, summary, _ = self._fetch_live_snapshot(url)
                last_summary = summary
                sig = f"{code}:{summary.split('bytes=')[-1]}"
                if code == 200 and before_sig and sig != before_sig:
                    changed = True
                    self._log(f"  [반영감지] 이전 응답({before_sig})과 달라짐 -> {summary}")
                    break
                self._log(f"  [대기중] {summary}")
            except urllib.error.HTTPError as e:
                last_summary = f"HTTP {e.code} ({e.reason})"
                self._log(f"  [대기중] {last_summary}")
            except Exception as e:
                last_summary = f"ERR: {e}"
                self._log(f"  [대기중] {last_summary}")

            time.sleep(12)

        if changed:
            self._log(f"  [검증완료] 라이브 반영 완료 -> {last_summary}")
        else:
            self._log("  [안내] 아직 이전 응답이 유지 중일 수 있습니다. Render Deploys 로그에서 최신 커밋 상태를 확인하세요.")
            self._log(f"  [현재응답] {last_summary}")

    def _start_deploy(self) -> None:
        if self.running:
            return
        self.api_auth_failed = False
        self._save_prefs()
        self.running = True
        self.run_btn.config(state="disabled", text="⏳ 교체·배포·검증 중...")
        threading.Thread(target=self._worker, daemon=True).start()

    def _list_staged_sizes(self, target_dir: Path) -> list[tuple[str, float]]:
        result: list[tuple[str, float]] = []
        rc, out = self._run_cmd(["git", "ls-files", "-z"], target_dir)
        if rc != 0 or not out:
            return result
        for rel in out.split("\0"):
            if not rel:
                continue
            fp = target_dir / rel
            try:
                if fp.is_file():
                    result.append((rel, fp.stat().st_size / (1024 * 1024)))
            except Exception:
                pass
        return result

    def _worker(self) -> None:
        try:
            target_dir = Path(self.target_dir.get().strip() or str(self.base_dir))
            target_dir.mkdir(parents=True, exist_ok=True)
            repo_url = self.repo_url.get().strip() or DEFAULT_REPO_URL
            live_url = self.live_url.get().strip()

            self._log("=" * 66)
            self._log(f"[v12] 대상 저장소: {target_dir}")

            before_sig = ""
            if live_url:
                try:
                    code, summary, _ = self._fetch_live_snapshot(live_url)
                    before_sig = f"{code}:{summary.split('bytes=')[-1]}"
                    self._log(f"[사전스냅샷] 현재 라이브 상태 -> {summary}")
                except Exception as e:
                    self._log(f"[사전스냅샷] 조회 실패(무시): {e}")

            self._apply_source(self.source_path.get().strip(), target_dir)
            app_fp = self._local_app_fingerprint(target_dir)
            self._log(f"[1/4] 로컬 실행 파일 지문: {app_fp}")

            self._log("[2/4] Git 이력 완전 초기화 및 깨끗한 커밋 생성...")

            git_dir = target_dir / ".git"
            if git_dir.exists():
                self._log("[2/4] 기존 .git 삭제 (이전 ZIP/시크릿 이력 제거)")
                shutil.rmtree(git_dir, ignore_errors=True)
                time.sleep(0.3)

            self._remove_blocked_files(target_dir)
            self._ensure_deploy_files(target_dir)

            self._run_cmd(["git", "init"], target_dir, check=True)
            self._run_cmd(["git", "branch", "-M", "main"], target_dir, check=True)
            self._run_cmd(["git", "config", "user.name", "nawoon"], target_dir, check=True)
            self._run_cmd(["git", "config", "user.email", "kss22654242@gmail.com"], target_dir, check=True)
            self._run_cmd(["git", "remote", "add", "origin", repo_url], target_dir, check=True)
            self._run_cmd(["git", "config", "http.postBuffer", "524288000"], target_dir)
            self._run_cmd(["git", "config", "http.lowSpeedLimit", "0"], target_dir)
            self._run_cmd(["git", "config", "http.lowSpeedTime", "999999"], target_dir)

            self._run_cmd(
                [
                    "git",
                    "add",
                    "-A",
                    "--",
                    ".",
                    ":(exclude)*.zip",
                    ":(exclude)**/*.zip",
                    ":(exclude)api.txt",
                    ":(exclude)**/api.txt",
                    ":(exclude).env",
                    ":(exclude)**/.env",
                    ":(exclude).env.*",
                ],
                target_dir,
                check=True,
            )

            staged = self._list_staged_sizes(target_dir)
            bad: list[str] = []
            for rel, mb in staged:
                name = Path(rel).name
                if rel.lower().endswith((".zip", ".rar", ".7z")) or mb > 90 or self._is_secret_filename(name):
                    bad.append(f"{rel} ({mb:.1f}MB)")
            if bad:
                self._log(f"[차단] 스테이징에서 강제 제외: {', '.join(bad)}")
                for rel, mb in staged:
                    name = Path(rel).name
                    if rel.lower().endswith((".zip", ".rar", ".7z")) or mb > 90 or self._is_secret_filename(name):
                        self._run_cmd(["git", "rm", "--cached", "-f", "--ignore-unmatch", "--", rel], target_dir)
                        try:
                            (target_dir / rel).unlink(missing_ok=True)
                        except Exception:
                            pass

            staged = self._list_staged_sizes(target_dir)
            total_mb = sum(m for _, m in staged)
            self._log(f"[2/4] 스테이징 파일 {len(staged)}개, 합계 {total_mb:.1f}MB")
            for rel, mb in sorted(staged, key=lambda x: -x[1])[:20]:
                self._log(f"      {mb:7.2f} MB  {rel}")

            still_bad = [
                f"{rel} ({mb:.1f}MB)"
                for rel, mb in staged
                if rel.lower().endswith(".zip") or mb > 90 or self._is_secret_filename(Path(rel).name)
            ]
            if still_bad:
                raise RuntimeError(
                    "ZIP/대용량/시크릿 파일이 여전히 스테이징되어 있습니다:\n"
                    + "\n".join(still_bad)
                    + "\n\n폴더에서 해당 파일을 수동 삭제 후 다시 실행하세요."
                )

            rc_diff, _ = self._run_cmd(["git", "diff", "--cached", "--quiet"], target_dir)
            msg = self.commit_msg.get().strip() or f"deploy({app_fp}): {time.strftime('%Y-%m-%d %H:%M:%S')}"
            if rc_diff != 0:
                self._run_cmd(["git", "commit", "-m", msg], target_dir, check=True)
                self._log(f"[2/4] 커밋 완료: {msg}")
            else:
                self._run_cmd(["git", "commit", "--allow-empty", "-m", msg], target_dir, check=True)
                self._log(f"[2/4] 빈 커밋 생성: {msg}")

            _, sha_out = self._run_cmd(["git", "rev-parse", "HEAD"], target_dir, check=True)
            commit_sha = sha_out.strip()
            branch = "main"

            self._log(f"[3/4] GitHub 강제 푸시 ({repo_url} -> {branch}, HEAD={commit_sha[:7]})...")
            rc_push, push_out = self._run_cmd(["git", "push", "-u", "origin", branch, "--force"], target_dir)
            if rc_push != 0:
                hint = ""
                if "secret" in push_out.lower() or "GH013" in push_out:
                    hint = (
                        "\n\n[시크릿 차단] api.txt 등 키 파일이 커밋에 포함되어 GitHub가 거부했습니다.\n"
                        "이 버전은 api.txt / .env 를 자동 제외합니다.\n"
                        "그래도 실패하면 폴더에서 api.txt 삭제 후 재실행하거나\n"
                        "GitHub Allow secret 링크를 브라우저에서 여세요."
                    )
                raise RuntimeError(f"GitHub 푸시 실패:\n{push_out}{hint}")
            self._log("[3/4] GitHub 푸시 완료!")

            self._log("[4/4] Render 재배포 및 실반영 검증 중...")
            self._log("  " + self._trigger_render())
            self._verify_render_deployment(live_url, before_sig, commit_sha, timeout_sec=240)
            self._log("=" * 66)
            self._log("[완료] 배포 프로세스 종료")
        except Exception as e:
            self._log(f"[오류] {e}")
            self.root.after(0, lambda err=str(e): messagebox.showerror("오류", err))
        finally:
            self.running = False
            self.root.after(
                0,
                lambda: self.run_btn.config(state="normal", text="▶ 첨부파일 교체 + 배포 + 검증 시작"),
            )


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    root = tk.Tk()
    QuickDeployApp(root, base_dir)
    root.mainloop()


if __name__ == "__main__":
    main()
