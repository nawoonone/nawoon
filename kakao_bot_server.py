# -*- coding: utf-8 -*-
"""
카카오톡 오픈빌더 스킬 서버 + 로컬 테스트
  실행: python kakao_bot_server.py
  기본 포트: 5000
  엔드포인트:
    POST /kakao/skill   ← 카카오 스킬 URL
    GET  /health
    GET  /              ← 간단 안내
"""
from __future__ import annotations

import json
import re
import sys
import traceback
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import urlparse

BASE = Path(__file__).resolve().parent
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

USER_DIR = BASE / "user_data" / "kakao"
USER_DIR.mkdir(parents=True, exist_ok=True)

from daily_engine import generate_personalized_fortune, STEMS, BRANCHES

PORT = 5000
HOST = "0.0.0.0"

# ─── 사용자 저장 ─────────────────────────────────────────────────────────────
def _user_path(uid: str) -> Path:
    safe = re.sub(r"[^a-zA-Z0-9_\-]", "", uid)[:64] or "anon"
    return USER_DIR / f"{safe}.json"

def load_user(uid: str) -> dict:
    p = _user_path(uid)
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"uid": uid, "row": None, "pillars": "", "meta": {}, "awaiting": None}

def save_user(uid: str, data: dict):
    data["updated"] = datetime.now().isoformat()
    _user_path(uid).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

# ─── 카카오 응답 포맷 ─────────────────────────────────────────────────────────
def kakao_text(text: str, quick: Optional[list] = None) -> dict:
    outputs = [{"simpleText": {"text": text[:1000]}}]
    body: Dict[str, Any] = {"version": "2.0", "template": {"outputs": outputs}}
    if quick:
        body["template"]["quickReplies"] = [
            {"action": "message", "label": q[:14], "messageText": q} for q in quick[:10]
        ]
    return body

def kakao_list(title: str, items: list, buttons: Optional[list] = None) -> dict:
    """basicCard 여러 장 대신 텍스트 묶음."""
    lines = [title, ""] + items
    return kakao_text("\n".join(lines), buttons)

MENU_QUICK = ["오늘 운세", "사주 등록", "내 사주", "도움말"]

# ─── 파싱: 출생 / 팔자 ───────────────────────────────────────────────────────
def parse_birth(text: str) -> Optional[dict]:
    """
    예:
      1990-05-15 남 14시
      1990.5.15 여자
      197001272130남   (YYYYMMDDHHMM + 성별)
      19700127남
      생년월일 1988/03/01 남자 9시 30분
    """
    t = text.strip().replace(" ", "")
    gender = "남"
    if re.search(r"여|女|female", t, re.I):
        gender = "여"
    # compact: 197001272130남 / 1970012712남 / 19700127남
    m0 = re.match(r"^((?:19|20)\d{2})(\d{2})(\d{2})(\d{2})?(\d{2})?(남|여|男|女)?$", t)
    if m0:
        year = int(m0.group(1))
        month = int(m0.group(2))
        day = int(m0.group(3))
        hour = int(m0.group(4)) if m0.group(4) else 12
        minute = int(m0.group(5)) if m0.group(5) else 0
        if m0.group(6) in ("여", "女"):
            gender = "여"
        if not (1 <= month <= 12 and 1 <= day <= 31 and 0 <= hour <= 23 and 0 <= minute <= 59):
            return None
        return {"year": year, "month": month, "day": day, "hour": hour, "minute": minute, "gender": gender}
    # dotted / dashed
    m2 = re.search(r"((?:19|20)\d{2})\D+(\d{1,2})\D+(\d{1,2})", text)
    if not m2:
        return None
    year, month, day = int(m2.group(1)), int(m2.group(2)), int(m2.group(3))
    hour, minute = 12, 0
    mh = re.search(r"(\d{1,2})\s*시(?:\s*(\d{1,2})\s*분)?", text)
    if mh:
        hour = int(mh.group(1))
        if mh.group(2):
            minute = int(mh.group(2))
    if re.search(r"여|女|female", text, re.I):
        gender = "여"
    return {
        "year": year, "month": month, "day": day,
        "hour": hour, "minute": minute, "gender": gender,
    }

def parse_pillars(text: str) -> Optional[dict]:
    """갑자 을축 병인 정묘 또는 甲子乙丑丙寅丁卯"""
    t = text.strip().replace(" ", "")
    # 한글 천간지지
    kor_stem = {"갑":"甲","을":"乙","병":"丙","정":"丁","무":"戊","기":"己","경":"庚","신":"辛","임":"壬","계":"癸"}
    kor_br = {"자":"子","축":"丑","인":"寅","묘":"卯","진":"辰","사":"巳","오":"午","미":"未","신":"申","유":"酉","술":"戌","해":"亥"}
    # 한자 8글자
    han = re.findall(r"[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]", text)
    if len(han) >= 4:
        # 입력 순서를 시월일년 or 년월일시? 한국 관례 표기는 시 일 월 년인 경우 많음
        # 앱과 동일: 시 일 월 년
        parts = han[:4]
        return {
            "hour_stem": parts[0][0], "hour_branch": parts[0][1],
            "day_stem": parts[1][0], "day_branch": parts[1][1],
            "month_stem": parts[2][0], "month_branch": parts[2][1],
            "year_stem": parts[3][0], "year_branch": parts[3][1],
            "gender": "남" if "여" not in text else "여",
            "birth_year": 1990,
        }
    # 한글 4주
    chars = list(t)
    pairs = []
    i = 0
    while i < len(chars) - 1 and len(pairs) < 4:
        a, b = chars[i], chars[i + 1]
        if a in kor_stem and b in kor_br:
            pairs.append(kor_stem[a] + kor_br[b])
            i += 2
        else:
            i += 1
    if len(pairs) >= 4:
        return {
            "hour_stem": pairs[0][0], "hour_branch": pairs[0][1],
            "day_stem": pairs[1][0], "day_branch": pairs[1][1],
            "month_stem": pairs[2][0], "month_branch": pairs[2][1],
            "year_stem": pairs[3][0], "year_branch": pairs[3][1],
            "gender": "여" if "여" in text else "남",
            "birth_year": 1990,
        }
    return None

def try_build_chart_from_birth(info: dict) -> Optional[dict]:
    """saju_ml 있으면 정밀 계산, 없으면 근사 일주만."""
    try:
        from saju_ml.chart_calculator import BirthInput, calculate_chart
        bi = BirthInput(
            year=info["year"], month=info["month"], day=info["day"],
            hour=info.get("hour", 12), minute=info.get("minute", 0),
            gender=info.get("gender", "남"),
        )
        chart = calculate_chart(bi)
        row = {
            "year_stem": chart.year_stem, "year_branch": chart.year_branch,
            "month_stem": chart.month_stem, "month_branch": chart.month_branch,
            "day_stem": chart.day_stem, "day_branch": chart.day_branch,
            "hour_stem": chart.hour_stem, "hour_branch": chart.hour_branch,
            "gender": info.get("gender", "남"),
            "birth_year": info["year"],
            "birth_month": info["month"],
            "birth_day": info["day"],
        }
        pillars = (
            f"{chart.year_stem}{chart.year_branch} "
            f"{chart.month_stem}{chart.month_branch} "
            f"{chart.day_stem}{chart.day_branch} "
            f"{chart.hour_stem}{chart.hour_branch}"
        )
        return {"row": row, "pillars": pillars}
    except Exception:
        # 근사: 일주만 달력 기준
        from daily_engine import calendar_day_pillar, calendar_year_pillar, calendar_month_pillar, hour_branch_now, hour_stem_for
        from datetime import date
        d = date(info["year"], info["month"], info["day"])
        ds, db = calendar_day_pillar(d)
        ys = calendar_year_pillar(info["year"])
        ms = calendar_month_pillar(info["year"], info["month"])
        hb = "子"
        # map hour to branch roughly
        h = info.get("hour", 12)
        for a, b, br in [
            (23, 1, "子"), (1, 3, "丑"), (3, 5, "寅"), (5, 7, "卯"),
            (7, 9, "辰"), (9, 11, "巳"), (11, 13, "午"), (13, 15, "未"),
            (15, 17, "申"), (17, 19, "酉"), (19, 21, "戌"), (21, 23, "亥"),
        ]:
            if a > b:
                if h >= a or h < b:
                    hb = br
                    break
            elif a <= h < b:
                hb = br
                break
        hs = hour_stem_for(ds, hb)
        row = {
            "year_stem": ys[0], "year_branch": ys[1],
            "month_stem": ms[0], "month_branch": ms[1],
            "day_stem": ds, "day_branch": db,
            "hour_stem": hs, "hour_branch": hb,
            "gender": info.get("gender", "남"),
            "birth_year": info["year"],
            "birth_month": info["month"],
            "birth_day": info["day"],
        }
        pillars = f"{ys} {ms} {ds}{db} {hs}{hb}"
        return {"row": row, "pillars": pillars, "approx": True}

def format_fortune(fort: dict) -> str:
    lines = [
        f"☀️ 오늘의 운세 ({fort.get('date')} {fort.get('time','')})",
        f"일운 {fort.get('ilwoon')} · 시운 {fort.get('siwoon')} · 세운 {fort.get('sewoon')}",
        "",
        fort.get("headline", ""),
        fort.get("message", ""),
        "",
        f"점수: {fort.get('score')}점 · {fort.get('day_shishen')} / {fort.get('branch_rel')}",
        "",
        "✅ 하면 좋은 것",
    ]
    for g in fort.get("good") or []:
        lines.append(f"· {g}")
    lines.append("")
    lines.append("⚠️ 피하면 좋은 것")
    for b in fort.get("bad") or []:
        lines.append(f"· {b}")
    bio = fort.get("biorhythm") or {}
    if bio:
        lines += [
            "",
            "바이오리듬",
            f"· 신체 {bio.get('physical',0):+.2f} · 감정 {bio.get('emotional',0):+.2f} · 지성 {bio.get('intellectual',0):+.2f}",
        ]
    for t in fort.get("bio_tips") or []:
        lines.append(f"↻ {t}")
    lines.append("")
    lines.append(fort.get("hour_line") or "")
    return "\n".join(lines)

# ─── 대화 처리 ───────────────────────────────────────────────────────────────
def handle_utterance(uid: str, utterance: str) -> dict:
    u = load_user(uid)
    text = (utterance or "").strip()
    low = text.lower()

    if not text or text in ("시작", "메뉴", "도움말", "help", "하이", "안녕"):
        return kakao_text(
            "🔮 사주 ML 카카오 봇입니다.\n\n"
            "① 사주 등록\n"
            "  · 생년월일: 1990-05-15 남 14시\n"
            "  · 팔자: 庚戌 戊寅 辛酉 壬午 여\n\n"
            "② 등록 후 «오늘 운세»\n"
            "③ «내 사주» 로 확인\n\n"
            "웹 앱과 같은 명식 맞춤·시운·바이오리듬을 사용합니다.",
            MENU_QUICK,
        )

    if text in ("사주 등록", "등록"):
        u["awaiting"] = "saju"
        save_user(uid, u)
        return kakao_text(
            "사주를 보내 주세요.\n\n"
            "예시1) 1990-05-15 남 14시\n"
            "예시2) 甲子 丙寅 戊午 庚申 여\n"
            "예시3) 갑자 병인 무오 경신 남",
            ["취소"],
        )

    if text == "취소":
        u["awaiting"] = None
        save_user(uid, u)
        return kakao_text("취소했습니다.", MENU_QUICK)

    if text in ("내 사주", "사주"):
        if not u.get("row"):
            return kakao_text("아직 등록된 사주가 없습니다. «사주 등록»을 눌러 주세요.", MENU_QUICK)
        row = u["row"]
        return kakao_text(
            f"등록 사주\n{u.get('pillars')}\n"
            f"일간 {row.get('day_stem')} · 성별 {row.get('gender')}\n"
            f"출생 {row.get('birth_year')}-{row.get('birth_month','?')}-{row.get('birth_day','?')}",
            MENU_QUICK,
        )

    if text in ("오늘 운세", "운세", "오늘"):
        if not u.get("row"):
            return kakao_text("먼저 사주를 등록해 주세요. «사주 등록»", ["사주 등록", "도움말"])
        fort = generate_personalized_fortune(
            u["row"],
            pillars=u.get("pillars") or "",
            birth_year=u["row"].get("birth_year"),
            birth_month=u["row"].get("birth_month"),
            birth_day=u["row"].get("birth_day"),
        )
        return kakao_text(format_fortune(fort), MENU_QUICK)

    # 등록 대기 또는 본문에 생년월일/팔자
    birth = parse_birth(text)
    pillars_row = parse_pillars(text)
    if birth or pillars_row or u.get("awaiting") == "saju":
        if birth:
            built = try_build_chart_from_birth(birth)
            if not built:
                return kakao_text("출생 정보를 해석하지 못했습니다. 예: 1990-05-15 남 14시", MENU_QUICK)
            u["row"] = built["row"]
            u["pillars"] = built["pillars"]
            u["awaiting"] = None
            u["approx"] = built.get("approx", False)
            save_user(uid, u)
            note = " (근사 계산 — 웹 앱·saju_ml 있으면 더 정확)" if built.get("approx") else ""
            fort = generate_personalized_fortune(
                u["row"], pillars=u["pillars"],
                birth_year=birth["year"], birth_month=birth["month"], birth_day=birth["day"],
            )
            return kakao_text(
                f"✅ 사주 등록 완료{note}\n{u['pillars']}\n\n" + format_fortune(fort),
                MENU_QUICK,
            )
        if pillars_row:
            gender = pillars_row.pop("gender", "남")
            by = pillars_row.pop("birth_year", 1990)
            row = {**pillars_row, "gender": gender, "birth_year": by}
            pillars = (
                f"{row['year_stem']}{row['year_branch']} "
                f"{row['month_stem']}{row['month_branch']} "
                f"{row['day_stem']}{row['day_branch']} "
                f"{row['hour_stem']}{row['hour_branch']}"
            )
            # parse_pillars 순서가 시일월년이었음 → 표시는 년월일시 관례로 재배열 가능
            # 앱 팔자 입력과 동일하게 유지
            u["row"] = row
            u["pillars"] = pillars
            u["awaiting"] = None
            save_user(uid, u)
            fort = generate_personalized_fortune(row, pillars=pillars, birth_year=by)
            return kakao_text(f"✅ 팔자 등록 완료\n{pillars}\n\n" + format_fortune(fort), MENU_QUICK)
        if u.get("awaiting") == "saju":
            return kakao_text(
                "형식을 인식하지 못했습니다.\n예: 1990-05-15 남 14시\n또는 甲子 丙寅 戊午 庚申",
                ["취소", "도움말"],
            )

    # 간단 질문 → 운세 + 힌트
    if u.get("row"):
        fort = generate_personalized_fortune(
            u["row"], pillars=u.get("pillars") or "",
            birth_year=u["row"].get("birth_year"),
            birth_month=u["row"].get("birth_month"),
            birth_day=u["row"].get("birth_day"),
        )
        return kakao_text(
            f"«{text}» 에 대해\n오늘 흐름은 **{fort.get('theme')}** ({fort.get('day_shishen')}) 입니다.\n\n"
            f"{fort.get('message')}\n\n"
            f"DO: {(fort.get('good') or ['흐름을 관찰하세요'])[0]}\n"
            f"DON'T: {(fort.get('bad') or ['과한 결정'])[0]}\n\n"
            "자세한 상담은 웹 앱 «상담» 탭을 이용해 주세요.",
            MENU_QUICK,
        )

    return kakao_text(
        "사주를 먼저 등록해 주세요.\n예: 1990-05-15 남 14시",
        MENU_QUICK,
    )

def extract_kakao_payload(body: dict) -> tuple:
    """카카오 스킬 요청에서 userId, utterance 추출."""
    uid = "anon"
    utter = ""
    try:
        uid = (
            body.get("userRequest", {}).get("user", {}).get("id")
            or body.get("userRequest", {}).get("user", {}).get("properties", {}).get("botUserKey")
            or "anon"
        )
        utter = body.get("userRequest", {}).get("utterance") or ""
    except Exception:
        pass
    return str(uid), str(utter)

# ─── HTTP 서버 ───────────────────────────────────────────────────────────────
class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print(f"[kakao] {self.address_string()} {fmt % args}")

    def _send(self, code: int, data: dict, content_type="application/json"):
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(raw)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        path = urlparse(self.path).path.rstrip("/") or "/"
        # normalize
        low = path.lower()
        if low in ("/health", "/kakao/health") or low.endswith("/health"):
            self._send(200, {"ok": True, "service": "saju-kakao-bot", "time": datetime.now().isoformat()})
            return
        if ("skill" in path.lower()) or path in ("/kakao/skill", "/skill", "/api/kakao"):
            # Browser GET: show status (Kakao uses POST)
            html = f"""<!doctype html><html><head><meta charset=utf-8>
            <title>Kakao Skill OK</title>
            <style>body{{font-family:sans-serif;max-width:640px;margin:40px auto;background:#0f0f14;color:#e2e8f0}}
            code{{background:#1e1e2e;padding:2px 6px;border-radius:4px}}
            .ok{{color:#4ade80;font-weight:700}}</style></head><body>
            <h1 class=ok>Kakao Skill Server OK</h1>
            <p>POST endpoint ready for Kakao OpenBuilder.</p>
            <p>Local: <code>http://127.0.0.1:5000/kakao/skill</code></p>
            <p>Register public URL: <code>https://YOUR-TUNNEL/kakao/skill</code></p>
            <p>Time: {datetime.now().isoformat()}</p>
            <p><a href="/" style="color:#a5b4fc">Home</a> · <a href="/health" style="color:#a5b4fc">Health</a></p>
            </body></html>"""
            raw = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return
        if path == "/":
            html = """<!doctype html><html><head><meta charset=utf-8>
            <title>사주 ML 카카오 봇</title></head><body style="font-family:sans-serif;max-width:640px;margin:40px auto">
            <h1>🔮 사주 ML 카카오 스킬 서버</h1>
            <p>상태: 동작 중</p>
            <ul>
              <li>POST <code>/kakao/skill</code> — 카카오 오픈빌더 스킬 URL</li>
              <li>GET <code>/health</code> — 헬스체크</li>
            </ul>
            <p>로컬 테스트: 아래 폼 (실제 카카오 JSON 시뮬레이션)</p>
            <form method=post action="/kakao/skill">
              <input name="utterance" style="width:70%" placeholder="1990-05-15 남 14시" />
              <button>보내기</button>
            </form>
            <p>카카오 개발자 센터 → 오픈빌더 → 스킬에<br>
            <b>https://YOUR-TUNNEL/kakao/skill</b> 을 등록하세요.</p>
            </body></html>"""
            raw = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return
        # fallback: anything with skill -> OK page
        if "skill" in path.lower():
            html = b"<html><body><h1>Kakao Skill Server OK</h1></body></html>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return
        self._send(404, {"error": "not found", "path": path})

    def do_POST(self):
        path = urlparse(self.path).path.rstrip("/") or "/"
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        ctype = (self.headers.get("Content-Type") or "").lower()

        # HTML form test
        if "application/x-www-form-urlencoded" in ctype:
            from urllib.parse import parse_qs
            qs = parse_qs(raw.decode("utf-8", errors="ignore"))
            utter = (qs.get("utterance") or [""])[0]
            body = {"userRequest": {"user": {"id": "web-test"}, "utterance": utter}}
        else:
            try:
                body = json.loads(raw.decode("utf-8") or "{}")
            except Exception:
                body = {}

        if ("skill" in path.lower()) or path in ("/kakao/skill", "/skill", "/api/kakao"):
            try:
                uid, utter = extract_kakao_payload(body)
                # form fallback
                if not utter and isinstance(body, dict):
                    utter = body.get("utterance") or ""
                    uid = body.get("userId") or uid
                print(f"  uid={uid!r} utter={utter!r}")
                resp = handle_utterance(uid, utter)
                self._send(200, resp)
            except Exception as e:
                traceback.print_exc()
                self._send(200, kakao_text(f"오류가 발생했습니다: {e}", MENU_QUICK))
            return

        # unknown POST but looks like skill -> still answer
        if "skill" in path.lower() or "kakao" in path.lower():
            try:
                uid, utter = extract_kakao_payload(body if isinstance(body, dict) else {})
                if not utter:
                    utter = "시작"
                self._send(200, handle_utterance(uid or "anon", utter))
            except Exception as e:
                self._send(200, kakao_text(f"일시 오류: {e}", MENU_QUICK))
            return
        self._send(200, kakao_text("지원하지 않는 경로입니다. /kakao/skill 을 사용해 주세요.", MENU_QUICK))


def main():
    port = PORT
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except Exception:
            pass
    server = HTTPServer((HOST, port), Handler)
    print("=" * 50)
    print(" 사주 ML 카카오 스킬 서버")
    print(f" http://127.0.0.1:{port}/")
    print(f" 스킬 URL: http://127.0.0.1:{port}/kakao/skill")
    print(" 외부 접속: START_KAKAO.bat 이 cloudflared/ngrok 터널을 켭니다")
    print("=" * 50)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n중지됨")
        server.server_close()


if __name__ == "__main__":
    main()
