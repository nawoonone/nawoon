#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import datetime
import importlib
from typing import Dict, Any, Optional

CHEONGAN_LIST = [
    {"hanja": "甲", "ko": "갑", "element": "목(木)", "yy": "양"},
    {"hanja": "乙", "ko": "을", "element": "목(木)", "yy": "음"},
    {"hanja": "丙", "ko": "병", "element": "화(火)", "yy": "양"},
    {"hanja": "丁", "ko": "정", "element": "화(火)", "yy": "음"},
    {"hanja": "戊", "ko": "무", "element": "토(土)", "yy": "양"},
    {"hanja": "己", "ko": "기", "element": "토(土)", "yy": "음"},
    {"hanja": "庚", "ko": "경", "element": "금(金)", "yy": "양"},
    {"hanja": "辛", "ko": "신", "element": "금(金)", "yy": "음"},
    {"hanja": "壬", "ko": "임", "element": "수(水)", "yy": "양"},
    {"hanja": "癸", "ko": "계", "element": "수(水)", "yy": "음"},
]

JIJI_LIST = [
    {"hanja": "子", "ko": "자", "element": "수(水)", "yy": "양", "sijin": "자시(子時)"},
    {"hanja": "丑", "ko": "축", "element": "토(土)", "yy": "음", "sijin": "축시(丑時)"},
    {"hanja": "寅", "ko": "인", "element": "목(木)", "yy": "양", "sijin": "인시(寅時)"},
    {"hanja": "卯", "ko": "묘", "element": "목(木)", "yy": "음", "sijin": "묘시(卯時)"},
    {"hanja": "辰", "ko": "진", "element": "토(土)", "yy": "양", "sijin": "진시(辰時)"},
    {"hanja": "巳", "ko": "사", "element": "화(火)", "yy": "음", "sijin": "사시(巳時)"},
    {"hanja": "午", "ko": "오", "element": "화(火)", "yy": "양", "sijin": "오시(午時)"},
    {"hanja": "未", "ko": "미", "element": "토(土)", "yy": "음", "sijin": "미시(未時)"},
    {"hanja": "申", "ko": "신", "element": "금(金)", "yy": "양", "sijin": "신시(申時)"},
    {"hanja": "酉", "ko": "유", "element": "금(金)", "yy": "음", "sijin": "유시(酉時)"},
    {"hanja": "戌", "ko": "술", "element": "토(土)", "yy": "양", "sijin": "술시(戌時)"},
    {"hanja": "亥", "ko": "해", "element": "수(水)", "yy": "음", "sijin": "해시(亥時)"},
]

ELEMENT_KEYS = ["목(木)", "화(火)", "토(土)", "금(金)", "수(水)"]
GENERATES = {"목(木)": "화(火)", "화(火)": "토(土)", "토(土)": "금(金)", "금(金)": "수(水)", "수(水)": "목(木)"}
GENERATED_BY = {v: k for k, v in GENERATES.items()}
CONTROLS = {"목(木)": "토(土)", "화(火)": "금(金)", "토(土)": "수(水)", "금(金)": "목(木)", "수(水)": "화(火)"}
CONTROLLED_BY = {v: k for k, v in CONTROLS.items()}

TEN_GOD_MAP = {
    ("목(木)", "목(木)"): ("비견", "겁재"), ("목(木)", "화(火)"): ("식신", "상관"),
    ("목(木)", "토(土)"): ("편재", "정재"), ("목(木)", "금(金)"): ("편관", "정관"),
    ("목(木)", "수(水)"): ("편인", "정인"),
    ("화(火)", "화(火)"): ("비견", "겁재"), ("화(火)", "토(土)"): ("식신", "상관"),
    ("화(火)", "금(金)"): ("편재", "정재"), ("화(火)", "수(水)"): ("편관", "정관"),
    ("화(火)", "목(木)"): ("편인", "정인"),
    ("토(土)", "토(土)"): ("비견", "겁재"), ("토(土)", "금(金)"): ("식신", "상관"),
    ("토(土)", "수(水)"): ("편재", "정재"), ("토(土)", "목(木)"): ("편관", "정관"),
    ("토(土)", "화(火)"): ("편인", "정인"),
    ("금(金)", "금(金)"): ("비견", "겁재"), ("금(金)", "수(水)"): ("식신", "상관"),
    ("금(金)", "목(木)"): ("편재", "정재"), ("금(金)", "화(火)"): ("편관", "정관"),
    ("금(金)", "토(土)"): ("편인", "정인"),
    ("수(水)", "수(水)"): ("비견", "겁재"), ("수(水)", "목(木)"): ("식신", "상관"),
    ("수(水)", "화(火)"): ("편재", "정재"), ("수(水)", "토(土)"): ("편관", "정관"),
    ("수(水)", "금(金)"): ("편인", "정인"),
}


def calc_ten_god(ilgan_el: str, ilgan_yy: str, target_el: str, target_yy: str) -> str:
    pair = TEN_GOD_MAP.get((ilgan_el, target_el), ("비견", "겁재"))
    return pair[0] if ilgan_yy == target_yy else pair[1]


def gan_ji_from_index(idx60: int) -> Dict[str, Any]:
    c = CHEONGAN_LIST[idx60 % 10]
    j = JIJI_LIST[idx60 % 12]
    return {
        "pillar": c["hanja"] + j["hanja"],
        "ko_pillar": c["ko"] + j["ko"],
        "gan_hanja": c["hanja"],
        "gan_ko": c["ko"],
        "gan_el": c["element"],
        "gan_yy": c["yy"],
        "ji_hanja": j["hanja"],
        "ji_ko": j["ko"],
        "ji_el": j["element"],
        "ji_yy": j["yy"],
        "sijin": j["sijin"],
    }


def _normalize_pillar_token(tok: str) -> Optional[Dict[str, Any]]:
    if not isinstance(tok, str) or len(tok.strip()) < 2:
        return None
    s = tok.strip()
    c_match = next((c for c in CHEONGAN_LIST if c["hanja"] == s[0] or c["ko"] == s[0]), None)
    j_match = next((j for j in JIJI_LIST if j["hanja"] == s[1] or j["ko"] == s[1]), None)
    if not c_match or not j_match:
        return None
    return {
        "pillar": c_match["hanja"] + j_match["hanja"],
        "ko_pillar": c_match["ko"] + j_match["ko"],
        "gan_hanja": c_match["hanja"],
        "gan_ko": c_match["ko"],
        "gan_el": c_match["element"],
        "gan_yy": c_match["yy"],
        "ji_hanja": j_match["hanja"],
        "ji_ko": j_match["ko"],
        "ji_el": j_match["element"],
        "ji_yy": j_match["yy"],
        "sijin": j_match["sijin"],
    }


def _fallback_time_pillar(day_p: Dict[str, Any], hour: int, minute: int) -> Dict[str, Any]:
    total_min = hour * 60 + minute
    ji_idx = ((total_min + 60) // 120) % 12
    day_gan_idx = next((i for i, c in enumerate(CHEONGAN_LIST) if c["hanja"] == day_p["gan_hanja"]), 0)
    rat_start_gan = {0: 0, 5: 0, 1: 2, 6: 2, 2: 4, 7: 4, 3: 6, 8: 6, 4: 8, 9: 8}[day_gan_idx]
    gan_idx = (rat_start_gan + ji_idx) % 10
    return {
        "pillar": CHEONGAN_LIST[gan_idx]["hanja"] + JIJI_LIST[ji_idx]["hanja"],
        "ko_pillar": CHEONGAN_LIST[gan_idx]["ko"] + JIJI_LIST[ji_idx]["ko"],
        "gan_hanja": CHEONGAN_LIST[gan_idx]["hanja"],
        "gan_ko": CHEONGAN_LIST[gan_idx]["ko"],
        "gan_el": CHEONGAN_LIST[gan_idx]["element"],
        "gan_yy": CHEONGAN_LIST[gan_idx]["yy"],
        "ji_hanja": JIJI_LIST[ji_idx]["hanja"],
        "ji_ko": JIJI_LIST[ji_idx]["ko"],
        "ji_el": JIJI_LIST[ji_idx]["element"],
        "ji_yy": JIJI_LIST[ji_idx]["yy"],
        "sijin": JIJI_LIST[ji_idx]["sijin"],
    }


def find_external_chart_calculator():
    for mod_name in [
        "saju_ml_FINAL.saju_ml.chart_calculator",
        "bot_backend.saju_ml.chart_calculator",
        "saju_ml.legacy_chart_calculator",
    ]:
        try:
            mod = importlib.import_module(mod_name)
            for fn_name in ["calculate_chart", "calculate_saju", "get_saju_chart", "build_chart", "compute_saju"]:
                if hasattr(mod, fn_name) and callable(getattr(mod, fn_name)):
                    return mod_name, getattr(mod, fn_name)
        except Exception:
            continue
    return None, None


def compute_legacy_pillars(birth_date: datetime.date, hour: int, minute: int, gender: str = "남성", city: str = "서울"):
    ext_name, ext_fn = find_external_chart_calculator()
    if ext_fn is not None:
        try:
            raw = None
            for a, kw in [
                ((birth_date, hour, minute), {"gender": gender, "city": city}),
                ((birth_date, hour), {}),
                ((birth_date,), {}),
            ]:
                try:
                    raw = ext_fn(*a, **kw)
                    if raw:
                        break
                except TypeError:
                    continue
            if isinstance(raw, dict):
                t_raw = raw.get("time_pillar") or raw.get("hour_pillar") or raw.get("시주")
                d_raw = raw.get("day_pillar") or raw.get("일주")
                m_raw = raw.get("month_pillar") or raw.get("월주")
                y_raw = raw.get("year_pillar") or raw.get("연주")
                for k in ["pillar", "ganzi"]:
                    if isinstance(t_raw, dict) and t_raw.get(k):
                        t_raw = t_raw[k]
                    if isinstance(d_raw, dict) and d_raw.get(k):
                        d_raw = d_raw[k]
                    if isinstance(m_raw, dict) and m_raw.get(k):
                        m_raw = m_raw[k]
                    if isinstance(y_raw, dict) and y_raw.get(k):
                        y_raw = y_raw[k]
                tp = _normalize_pillar_token(str(t_raw)) if t_raw else None
                dp = _normalize_pillar_token(str(d_raw)) if d_raw else None
                mp = _normalize_pillar_token(str(m_raw)) if m_raw else None
                yp = _normalize_pillar_token(str(y_raw)) if y_raw else None
                if dp and mp and yp:
                    return tp or _fallback_time_pillar(dp, hour, minute), dp, mp, yp, f"기존 사주팔자 계산식 ({ext_name})"
        except Exception:
            pass

    solar_term_days = [(2, 4), (3, 6), (4, 5), (5, 5), (6, 6), (7, 7), (8, 7), (9, 8), (10, 8), (11, 7), (12, 7), (1, 6)]
    year_val = birth_date.year - (1 if (birth_date.month, birth_date.day) < (2, 4) else 0)
    year_idx = (year_val - 4) % 60
    term_m, term_d = solar_term_days[(birth_date.month - 1) % 12]
    if birth_date.month == 1:
        month_branch_idx = 11 if (birth_date.month, birth_date.day) < (1, 6) else 12
    elif birth_date.month == 2:
        month_branch_idx = 12 if (birth_date.month, birth_date.day) < (2, 4) else 1
    else:
        base_b = birth_date.month - 1
        month_branch_idx = base_b if (birth_date.month, birth_date.day) >= (term_m, term_d) else (base_b - 1)
    ji_month = (month_branch_idx + 1) % 12
    tiger_start_gan = {0: 2, 5: 2, 1: 4, 6: 4, 2: 6, 7: 6, 3: 8, 8: 8, 4: 0, 9: 0}[year_idx % 10]
    month_gan_idx = (tiger_start_gan + ((ji_month - 2) % 12)) % 10
    month_idx = next((c for c in range(60) if c % 10 == month_gan_idx and c % 12 == ji_month), 0)
    day_idx = ((birth_date - datetime.date(1900, 1, 1)).days + 10) % 60
    year_p, month_p, day_p = gan_ji_from_index(year_idx), gan_ji_from_index(month_idx), gan_ji_from_index(day_idx)
    return _fallback_time_pillar(day_p, hour, minute), day_p, month_p, year_p, "60갑자·절기·오호둔/오자둔 사주팔자 계산식"
