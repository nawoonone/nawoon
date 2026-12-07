# -*- coding: utf-8 -*-
"""
Saju API (https://saju-api.pages.dev) REST 클라이언트 — 전체 엔드포인트

권장 아키텍처
-------------
- Streamlit 앱: 이 모듈로 REST 직접 호출 (calculate / interpret / compatibility / daily)
- Claude·Cursor 등 AI: npm 패키지 `saju-mcp` (MCP 서버) + SAJU_API_KEY
  → MCP는 AI 클라이언트가 대화 중 도구로 호출하는 용도.
  → Streamlit 프로세스 안에서 MCP를 돌릴 필요 없음 (REST가 더 단순·안정).

엔드포인트
----------
POST /api/v1/calculate      사주팔자·오행·일간·띠
POST /api/v1/interpret      십신·지장간·용신·대운·해석 요약
POST /api/v1/compatibility  두 사람 궁합 0–100
GET  /api/v1/daily          일일 운세 (day_master + date)
GET  /api/v1/usage          키 잔여 쿼터
POST /api/v1/keys/create    무료 키 발급

인증: 헤더 X-API-Key
환경변수: SAJU_API_KEY (또는 SAJU_KEY)
선택: SAJU_API_BASE (기본 https://saju-api.pages.dev)
키 파일: <project>/config/saju_api_key.txt
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Optional

PROJECT = Path(__file__).resolve().parent.parent
KEY_FILE = PROJECT / "config" / "saju_api_key.txt"

DEFAULT_BASE = "https://saju-api.pages.dev"
LAST_PAYLOAD: Dict[str, Any] = {}


def get_api_base() -> str:
    return (os.environ.get("SAJU_API_BASE") or DEFAULT_BASE).rstrip("/")


def get_api_key() -> str:
    for env in ("SAJU_API_KEY", "SAJU_KEY"):
        v = (os.environ.get(env) or "").strip()
        if v:
            return v
    if KEY_FILE.is_file():
        try:
            return KEY_FILE.read_text(encoding="utf-8").strip()
        except Exception:
            pass
    return ""


def save_api_key(key: str) -> None:
    key = (key or "").strip()
    KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
    KEY_FILE.write_text(key, encoding="utf-8")
    if key:
        os.environ["SAJU_API_KEY"] = key


def create_free_key(email: str, timeout: float = 15.0) -> Dict[str, Any]:
    """무료 API 키 발급 (이메일 1회, 100회/일)."""
    import requests
    url = f"{get_api_base()}/api/v1/keys/create"
    r = requests.post(url, json={"email": email}, timeout=timeout)
    try:
        data = r.json()
    except Exception:
        data = {"raw": r.text, "status_code": r.status_code}
    if r.ok and isinstance(data, dict):
        k = data.get("api_key") or data.get("key") or ""
        if k:
            save_api_key(k)
    data["_http_status"] = r.status_code
    return data


def _headers() -> Dict[str, str]:
    key = get_api_key()
    h = {"Content-Type": "application/json"}
    if key:
        h["X-API-Key"] = key
    return h


def _post(path: str, body: dict, timeout: float = 20.0) -> Dict[str, Any]:
    import requests
    if not get_api_key():
        return {
            "ok": False,
            "error": "no_api_key",
            "message": "SAJU_API_KEY 없음. 홈 화면에서 키를 저장하세요.",
        }
    url = f"{get_api_base()}{path}"
    try:
        r = requests.post(url, headers=_headers(), json=body, timeout=timeout)
    except Exception as ex:
        return {"ok": False, "error": "network", "message": str(ex)}
    try:
        data = r.json()
    except Exception:
        return {
            "ok": False,
            "error": "bad_json",
            "status_code": r.status_code,
            "raw": (r.text or "")[:500],
        }
    if not r.ok:
        return {
            "ok": False,
            "error": data.get("error") if isinstance(data, dict) else "http_error",
            "status_code": r.status_code,
            "body": data,
        }
    if isinstance(data, dict):
        data["ok"] = True
        return data
    return {"ok": True, "data": data}


def _get(path: str, params: Optional[dict] = None, timeout: float = 15.0) -> Dict[str, Any]:
    import requests
    if not get_api_key():
        return {
            "ok": False,
            "error": "no_api_key",
            "message": "SAJU_API_KEY 없음. 홈 화면에서 키를 저장하세요.",
        }
    url = f"{get_api_base()}{path}"
    try:
        r = requests.get(url, headers=_headers(), params=params or {}, timeout=timeout)
    except Exception as ex:
        return {"ok": False, "error": "network", "message": str(ex)}
    try:
        data = r.json()
    except Exception:
        return {
            "ok": False,
            "error": "bad_json",
            "status_code": r.status_code,
            "raw": (r.text or "")[:500],
        }
    if not r.ok:
        return {
            "ok": False,
            "error": data.get("error") if isinstance(data, dict) else "http_error",
            "status_code": r.status_code,
            "body": data,
        }
    if isinstance(data, dict):
        data["ok"] = True
        return data
    return {"ok": True, "data": data}


def _gender_api(g: str) -> str:
    g = (g or "").strip()
    if g.startswith("여") or g.lower().startswith("f"):
        return "F"
    return "M"


def _birth_body(
    year: int, month: int, day: int, hour: int = 12, minute: int = 0,
    gender: str = "남", lang: str = "ko",
) -> dict:
    body = {
        "year": int(year),
        "month": int(month),
        "day": int(day),
        "hour": int(hour) if hour is not None else -1,
        "gender": _gender_api(gender),
        "lang": lang or "ko",
    }
    if minute:
        body["minute"] = int(minute)
    return body


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def calculate(
    year: int, month: int, day: int, hour: int = 12, minute: int = 0,
    gender: str = "남", lang: str = "ko",
) -> Dict[str, Any]:
    """사주팔자·오행·일간·띠 JSON."""
    return _post("/api/v1/calculate", _birth_body(year, month, day, hour, minute, gender, lang))


def interpret(
    year: int, month: int, day: int, hour: int = 12, minute: int = 0,
    gender: str = "남", lang: str = "ko",
) -> Dict[str, Any]:
    """십신·지장간·용신·대운·해석 요약 JSON."""
    return _post("/api/v1/interpret", _birth_body(year, month, day, hour, minute, gender, lang))


def compatibility(
    a: dict, b: dict, lang: str = "ko",
) -> Dict[str, Any]:
    """
    두 사람 궁합 0–100.
    a/b 각각: year, month, day, hour(optional), gender(optional)
    """
    body = {
        "a": {
            "year": int(a["year"]),
            "month": int(a["month"]),
            "day": int(a["day"]),
            "hour": int(a.get("hour", 12)),
            "gender": _gender_api(a.get("gender", "남")),
        },
        "b": {
            "year": int(b["year"]),
            "month": int(b["month"]),
            "day": int(b["day"]),
            "hour": int(b.get("hour", 12)),
            "gender": _gender_api(b.get("gender", "남")),
        },
        "lang": lang or "ko",
    }
    return _post("/api/v1/compatibility", body)


def daily(
    day_master: str, date: str, lang: str = "ko",
) -> Dict[str, Any]:
    """
    일일 운세 스냅샷.
    day_master: 한자 일간 (예: '甲') 또는 API가 받는 형식
    date: YYYY-MM-DD
    """
    return _get(
        "/api/v1/daily",
        params={"day_master": day_master, "date": date, "lang": lang or "ko"},
    )


def usage() -> Dict[str, Any]:
    """현재 키 잔여 쿼터."""
    return _get("/api/v1/usage")


def _stem_branch_from_pillar(node: Any) -> tuple:
    if not isinstance(node, dict):
        return "?", "?"
    sh = node.get("stem_hanja") or node.get("stem") or ""
    bh = node.get("branch_hanja") or node.get("branch") or ""
    stem_map = {
        "갑": "甲", "을": "乙", "병": "丙", "정": "丁", "무": "戊",
        "기": "己", "경": "庚", "신": "辛", "임": "壬", "계": "癸",
        "甲": "甲", "乙": "乙", "丙": "丙", "丁": "丁", "戊": "戊",
        "己": "己", "庚": "庚", "辛": "辛", "壬": "壬", "癸": "癸",
    }
    branch_map = {
        "자": "子", "축": "丑", "인": "寅", "묘": "卯", "진": "辰", "사": "巳",
        "오": "午", "미": "未", "신": "申", "유": "酉", "술": "戌", "해": "亥",
        "子": "子", "丑": "丑", "寅": "寅", "卯": "卯", "辰": "辰", "巳": "巳",
        "午": "午", "未": "未", "申": "申", "酉": "酉", "戌": "戌", "亥": "亥",
    }
    s = stem_map.get(str(sh)[:1], str(sh)[:1] if sh else "?")
    b = branch_map.get(str(bh)[:1], str(bh)[:1] if bh else "?")
    if len(str(sh)) >= 1 and str(sh)[0] in stem_map.values():
        s = str(sh)[0]
    if len(str(bh)) >= 1 and str(bh)[0] in branch_map.values():
        b = str(bh)[0]
    return s or "?", b or "?"


def to_chart_dict(api_json: dict, gender: str = "남", birth_year: int = 0) -> Optional[Dict[str, Any]]:
    """API calculate/interpret JSON → chart_calculator 호환 dict."""
    if not api_json or not api_json.get("ok"):
        return None
    pillars = api_json.get("pillars") or {}
    if not pillars and isinstance(api_json.get("chart"), dict):
        pillars = api_json["chart"].get("pillars") or api_json["chart"]
    ys, yb = _stem_branch_from_pillar(pillars.get("year") or pillars.get("year_pillar") or {})
    ms, mb = _stem_branch_from_pillar(pillars.get("month") or pillars.get("month_pillar") or {})
    ds, db = _stem_branch_from_pillar(pillars.get("day") or pillars.get("day_pillar") or {})
    hs, hb = _stem_branch_from_pillar(pillars.get("hour") or pillars.get("hour_pillar") or {})
    if ds == "?" and db == "?":
        return None

    dayun = []
    raw_du = (
        api_json.get("daeun")
        or api_json.get("daewoon")
        or api_json.get("luck_pillars")
        or (api_json.get("luck") or {}).get("daeun")
        or []
    )
    if isinstance(raw_du, dict):
        raw_du = raw_du.get("pillars") or raw_du.get("entries") or []
    for i, e in enumerate(raw_du if isinstance(raw_du, list) else []):
        if not isinstance(e, dict):
            continue
        gz = e.get("ganzhi") or e.get("pillar") or ""
        if not gz:
            st, br = _stem_branch_from_pillar(e)
            gz = (st or "") + (br or "")
        age0 = e.get("start_age") or e.get("age") or (i * 10)
        try:
            age0 = int(age0)
        except Exception:
            age0 = i * 10
        by = birth_year or 0
        dayun.append({
            "ganzhi": gz,
            "start_age": age0,
            "end_age": age0 + 9,
            "start_year": by + age0 if by else 0,
            "end_year": by + age0 + 9 if by else 0,
        })

    return {
        "year_stem": ys, "year_branch": yb,
        "month_stem": ms, "month_branch": mb,
        "day_stem": ds, "day_branch": db,
        "hour_stem": hs if hs != "?" else "甲",
        "hour_branch": hb if hb != "?" else "子",
        "dayun": dayun,
        "sewoon": [],
        "engine": "saju-api",
        "api_raw": api_json,
        "elements": api_json.get("elements"),
        "day_master": api_json.get("day_master"),
        "yongsin": api_json.get("yongshin") or api_json.get("yongsin"),
        "summary": api_json.get("summary") or api_json.get("interpretation"),
    }


def fetch_chart_and_interpret(
    year: int, month: int, day: int, hour: int, minute: int,
    gender: str = "남", lang: str = "ko",
) -> Dict[str, Any]:
    """calculate + interpret 묶음. 키 없으면 ok=False. chart_calculator 엔진 -1 진입점."""
    if not get_api_key():
        return {"ok": False, "error": "no_api_key"}
    calc = calculate(year, month, day, hour, minute, gender, lang)
    if not calc.get("ok"):
        return calc
    inter = interpret(year, month, day, hour, minute, gender, lang)
    out = dict(calc)
    if inter.get("ok"):
        for k, v in inter.items():
            if k in ("ok",):
                continue
            if k not in out or out.get(k) in (None, {}, []):
                out[k] = v
        if inter.get("pillars"):
            out["pillars"] = inter["pillars"]
        out["interpret_ok"] = True
        out["interpret"] = inter
    else:
        out["interpret_ok"] = False
        out["interpret_error"] = inter
    out["ok"] = True
    chart = to_chart_dict(out, gender=gender, birth_year=year)
    if chart:
        out["chart_dict"] = chart
    global LAST_PAYLOAD
    LAST_PAYLOAD = dict(out)
    return out
