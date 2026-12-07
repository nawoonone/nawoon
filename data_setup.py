"""
data_setup.py — 최대 공개 사주/팔자 데이터 자동 다운로드
─────────────────────────────────────────────────────
지원 데이터 (자동 다운로드 가능 최대치):
1. Hugging Face: brandonrhie/korean-public-figures-saju (39,494명 실명 유명인 + 사주)
2. GitHub ChenJiangxi/BaziQA : 2010~2026 전 대회 555문항 + 차트 (전부)
3. GitHub DestinyLinker/MingLi-Bench : 160문항 + 사전계산 차트 + raw
4. Hugging Face 추가 데이터셋 (선택):
   - dclef/bazi-non-reasoning-10k (11k+ 전문가 답변)
   - czuo03/bazi-calculate-rlvr (26만+ 배반 계산 샘플)
   - czuo03/bazi-reasoning-300
사용법:
    from data_setup import ensure_all_data
    ensure_all_data(force=False, max_mode=True)
"""

import os
import json
import shutil
from pathlib import Path
from typing import Optional, Callable, List

import pandas as pd
import requests
from tqdm import tqdm

try:
    from huggingface_hub import snapshot_download, hf_hub_download
except ImportError:
    snapshot_download = None
    hf_hub_download = None

# ─────────────────────────────────────────────
# 경로 설정
# ─────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
INDEX_DIR = DATA_DIR / "index"

HF_REPO_ID = "brandonrhie/korean-public-figures-saju"
BAZIQA_REPO = "ChenJiangxi/BaziQA"
MINGLI_REPO = "DestinyLinker/MingLi-Bench"

# 추가 HF 데이터셋 (max_mode 시)
EXTRA_HF_DATASETS = [
    "dclef/bazi-non-reasoning-10k",      # 11k+ 전문가 답변
    "czuo03/bazi-calculate-rlvr",        # 26만+ 배반 계산
    "czuo03/bazi-reasoning-300",         # 327 추론
]


def setup_dirs():
    """데이터 디렉토리 생성"""
    for d in [
        RAW_DIR / "hf_public_figures",
        RAW_DIR / "baziqa",
        RAW_DIR / "mingli_bench",
        RAW_DIR / "hf_extra",
        RAW_DIR / "kci",
        PROCESSED_DIR,
        INDEX_DIR,
    ]:
        d.mkdir(parents=True, exist_ok=True)
    print(f"✅ 디렉토리 준비 완료: {DATA_DIR}")


# ─────────────────────────────────────────────
# 공통 유틸
# ─────────────────────────────────────────────
def _download_github_raw(repo: str, branch: str, filepath: str,
                         dest: Path, timeout: int = 60) -> bool:
    """GitHub raw URL에서 단일 파일 다운로드"""
    url = f"https://raw.githubusercontent.com/{repo}/{branch}/{filepath}"
    try:
        r = requests.get(url, timeout=timeout, stream=True)
        r.raise_for_status()
        total = int(r.headers.get("content-length", 0))
        dest.parent.mkdir(parents=True, exist_ok=True)
        with open(dest, "wb") as f, tqdm(
            total=total, unit="B", unit_scale=True,
            desc=f"  {dest.name}", leave=False
        ) as pbar:
            for chunk in r.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    pbar.update(len(chunk))
        return True
    except Exception as e:
        print(f"  ⚠️  다운로드 실패 ({filepath}): {e}")
        return False


def _get_github_file_list(repo: str, branch: str = "main") -> list:
    """GitHub API로 저장소 전체 파일 목록 조회 (recursive)"""
    try:
        r = requests.get(
            f"https://api.github.com/repos/{repo}/git/trees/{branch}?recursive=1",
            timeout=30,
            headers={"Accept": "application/vnd.github.v3+json"},
        )
        r.raise_for_status()
        data = r.json()
        return [item["path"] for item in data.get("tree", [])
                if item["type"] == "blob"]
    except Exception as e:
        print(f"⚠️  GitHub 파일 목록 조회 실패 ({repo}): {e}")
        return []


# ─────────────────────────────────────────────
# 1. Hugging Face 메인 데이터셋 (39,494명)
# ─────────────────────────────────────────────
def download_hf_dataset(
    force: bool = False,
    progress_callback: Optional[Callable[[str], None]] = None,
) -> Path:
    target = RAW_DIR / "hf_public_figures"

    if not force and (target / "train.parquet").exists():
        print(f"⏭️  Hugging Face 메인 데이터 이미 존재: {target}")
        return target

    if snapshot_download is None:
        print("❌ huggingface_hub 미설치. pip install huggingface_hub 필요")
        return target

    msg = f"📥 Hugging Face 다운로드 중: {HF_REPO_ID} (약 39,494명)"
    print(msg)
    if progress_callback:
        progress_callback(msg)

    try:
        snapshot_download(
            repo_id=HF_REPO_ID,
            repo_type="dataset",
            local_dir=str(target),
            allow_patterns=["*.parquet", "*.xlsx", "*.md", "*.py", "*.json"],
            ignore_patterns=["*.gitattributes"],
        )
        print(f"✅ Hugging Face 메인 다운로드 완료: {target}")
        return target
    except Exception as e:
        print(f"❌ Hugging Face 다운로드 실패: {e}")
        raise


# ─────────────────────────────────────────────
# 2. BaziQA 전체 (2010~2026, 555문항 최대)
# ─────────────────────────────────────────────
def download_baziqa(
    force: bool = False,
    progress_callback: Optional[Callable[[str], None]] = None,
) -> Path:
    """BaziQA 저장소의 모든 JSON / 데이터 파일을 최대한 다운로드"""
    target = RAW_DIR / "baziqa"
    target.mkdir(parents=True, exist_ok=True)

    existing = list(target.glob("**/*"))
    if not force and len([f for f in existing if f.suffix in (".json", ".jsonl")]) >= 10:
        print(f"⏭️  BaziQA 데이터 이미 존재: {len(existing)}개 파일")
        return target

    msg = f"📥 BaziQA 전체 다운로드 중: {BAZIQA_REPO} (2010~2026 최대 555문항)"
    print(msg)
    if progress_callback:
        progress_callback(msg)

    files = _get_github_file_list(BAZIQA_REPO, branch="main")
    if not files:
        files = _get_github_file_list(BAZIQA_REPO, branch="master")

    # JSON / JSONL / CSV / MD 전부 받기 (차트·문제·점수 포함)
    candidates = [
        f for f in files
        if f.lower().endswith((".json", ".jsonl", ".csv", ".md", ".txt"))
        and not f.startswith(".")
        and "node_modules" not in f
        and "__pycache__" not in f
    ]

    # 우선순위: contest* / data / charts / answers
    priority = sorted(
        candidates,
        key=lambda x: (
            0 if "contest" in x.lower() else
            1 if any(k in x.lower() for k in ["data", "chart", "answer", "score", "case"]) else
            2
        )
    )

    print(f"  발견된 후보 파일: {len(priority)}개")
    downloaded = 0
    for fpath in priority:
        dest = target / Path(fpath).name
        # 하위 폴더 구조 유지하고 싶으면: dest = target / fpath
        if not force and dest.exists() and dest.stat().st_size > 100:
            continue
        if _download_github_raw(BAZIQA_REPO, "main", fpath, dest):
            downloaded += 1
        else:
            _download_github_raw(BAZIQA_REPO, "master", fpath, dest)

    # 알려진 주요 파일 강제 시도 (API 실패 대비)
    known = [
        "contest8_2021.json", "contest8_2022.json", "contest8_2023.json",
        "contest8_2024.json", "contest8_2025.json", "contest8_2026.json",
        "data.json", "cases.json", "charts.json", "answers.json",
        "benchmark_report.md", "README.md",
    ]
    for fname in known:
        dest = target / fname
        if not force and dest.exists():
            continue
        for branch in ["main", "master"]:
            if _download_github_raw(BAZIQA_REPO, branch, fname, dest):
                downloaded += 1
                break

    final_count = len(list(target.glob("**/*.*")))
    print(f"✅ BaziQA 다운로드 완료: {final_count}개 파일 → {target}")
    return target


# ─────────────────────────────────────────────
# 3. MingLi-Bench (160문항 + 사전계산 차트)
# ─────────────────────────────────────────────
def download_mingli_bench(
    force: bool = False,
    progress_callback: Optional[Callable[[str], None]] = None,
) -> Path:
    target = RAW_DIR / "mingli_bench"
    target.mkdir(parents=True, exist_ok=True)

    key_files = ["data/data.json", "data/fortune_api_results.json"]
    if not force and all((target / Path(f).name).exists() for f in key_files):
        print(f"⏭️  MingLi-Bench 데이터 이미 존재: {target}")
        return target

    msg = f"📥 MingLi-Bench 다운로드 중: {MINGLI_REPO}"
    print(msg)
    if progress_callback:
        progress_callback(msg)

    files = _get_github_file_list(MINGLI_REPO, branch="main")
    if not files:
        files = _get_github_file_list(MINGLI_REPO, branch="master")

    # data/ 아래 전부 + raw/
    candidates = [
        f for f in files
        if (f.startswith("data/") or f.startswith("data\\"))
        and f.lower().endswith((".json", ".txt", ".csv", ".md"))
    ]

    print(f"  발견된 data 파일: {len(candidates)}개")
    for fpath in candidates:
        dest = target / Path(fpath).name
        if not force and dest.exists() and dest.stat().st_size > 50:
            continue
        _download_github_raw(MINGLI_REPO, "main", fpath, dest)

    # 핵심 파일 강제
    for fpath in ["data/data.json", "data/fortune_api_results.json", "README.md"]:
        dest = target / Path(fpath).name
        if not force and dest.exists():
            continue
        _download_github_raw(MINGLI_REPO, "main", fpath, dest)

    final_count = len(list(target.glob("*.*")))
    print(f"✅ MingLi-Bench 다운로드 완료: {final_count}개 파일 → {target}")
    return target


# ─────────────────────────────────────────────
# 4. 추가 Hugging Face 데이터셋 (max_mode)
# ─────────────────────────────────────────────
def download_extra_hf(
    force: bool = False,
    progress_callback: Optional[Callable[[str], None]] = None,
) -> dict:
    """추가 공개 팔자/사주 관련 HF 데이터셋 다운로드"""
    results = {}
    if snapshot_download is None:
        print("⚠️  huggingface_hub 없음 → 추가 HF 스킵")
        return results

    for repo_id in EXTRA_HF_DATASETS:
        name = repo_id.split("/")[-1]
        target = RAW_DIR / "hf_extra" / name
        target.mkdir(parents=True, exist_ok=True)

        # 이미 파일이 있으면 스킵
        if not force and any(target.iterdir()):
            print(f"⏭️  추가 HF 이미 존재: {name}")
            results[name] = target
            continue

        msg = f"📥 추가 HF 다운로드 중: {repo_id}"
        print(msg)
        if progress_callback:
            progress_callback(msg)

        try:
            snapshot_download(
                repo_id=repo_id,
                repo_type="dataset",
                local_dir=str(target),
                allow_patterns=["*.parquet", "*.json", "*.jsonl", "*.csv", "*.md", "*.txt"],
                ignore_patterns=["*.gitattributes", "*.gif", "*.png", "*.jpg"],
                max_workers=4,
            )
            print(f"✅ {name} 다운로드 완료 → {target}")
            results[name] = target
        except Exception as e:
            print(f"⚠️  {name} 다운로드 실패 (스킵): {e}")
            results[name] = None

    return results


# ─────────────────────────────────────────────
# 5. KCI (수동)
# ─────────────────────────────────────────────
def check_kci_data() -> bool:
    target = RAW_DIR / "kci" / "disease_1819.csv"
    if target.exists():
        print(f"✅ KCI 데이터 발견: {target}")
        return True
    print("⚠️  KCI 질병 1,819건은 자동 다운로드 불가 (논문 데이터 비공개).")
    print("   https://www.kci.go.kr/kciportal/landing/article.kci?arti_id=ART002535789")
    return False


# ─────────────────────────────────────────────
# 메인 진입점
# ─────────────────────────────────────────────
def ensure_all_data(
    force: bool = False,
    max_mode: bool = True,
    progress_callback: Optional[Callable[[str], None]] = None,
) -> dict:
    """
    모든 공개 데이터를 로컬에 확보 (max_mode=True 시 가능한 최대치).

    Returns:
        status dict
    """
    setup_dirs()
    status = {
        "hf": None,
        "baziqa": None,
        "mingli": None,
        "hf_extra": {},
        "kci": False,
    }

    print("\n" + "=" * 60)
    print("🚀 최대 공개 사주/팔자 DB 다운로드 시작")
    print("=" * 60)

    # 1. 메인 HF (가장 중요, 39k 실명)
    try:
        status["hf"] = download_hf_dataset(force, progress_callback)
    except Exception as e:
        print(f"❌ Hugging Face 메인 실패: {e}")

    # 2. BaziQA 전체
    try:
        status["baziqa"] = download_baziqa(force, progress_callback)
    except Exception as e:
        print(f"❌ BaziQA 실패: {e}")

    # 3. MingLi-Bench
    try:
        status["mingli"] = download_mingli_bench(force, progress_callback)
    except Exception as e:
        print(f"❌ MingLi-Bench 실패: {e}")

    # 4. 추가 HF (max_mode)
    if max_mode:
        try:
            status["hf_extra"] = download_extra_hf(force, progress_callback)
        except Exception as e:
            print(f"⚠️  추가 HF 일부 실패: {e}")

    # 5. KCI
    status["kci"] = check_kci_data()

    # 요약
    print("\n" + "=" * 60)
    print("📊 데이터 확보 요약 (최대 모드)")
    print("=" * 60)
    print(f"  1. HF 유명인 39,494명 : {'✅' if status['hf'] else '❌'}")
    print(f"  2. BaziQA (2010~2026) : {'✅' if status['baziqa'] else '❌'}")
    print(f"  3. MingLi-Bench       : {'✅' if status['mingli'] else '❌'}")
    extra_ok = sum(1 for v in status["hf_extra"].values() if v)
    print(f"  4. 추가 HF 데이터셋   : {extra_ok}/{len(EXTRA_HF_DATASETS)}개")
    print(f"  5. KCI (수동)         : {'✅' if status['kci'] else '⚠️  수동 필요'}")
    print("=" * 60)
    print("💡 메인 ML 파이프라인은 HF 39,494명 데이터를 사용합니다.")
    print("   BaziQA / MingLi-Bench 는 추가 사례·검증용으로 활용 가능.")
    return status


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="최대 공개 사주 DB 다운로드")
    parser.add_argument("--force", action="store_true", help="기존 파일 무시하고 재다운로드")
    parser.add_argument("--max", action="store_true", help="추가 HF 대용량 데이터까지 다운로드 (수 시간 가능)")
    args = parser.parse_args()
    print("기본은 빠른 모드입니다. 대용량은 --max 옵션을 쓰세요.")
    ensure_all_data(force=args.force, max_mode=bool(args.max))
