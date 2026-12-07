import datetime
import hashlib
from typing import Dict, Any
from .chart_calculator import (
    CHEONGAN_LIST, JIJI_LIST, ELEMENT_KEYS, GENERATES, GENERATED_BY,
    CONTROLS, CONTROLLED_BY, calc_ten_god, gan_ji_from_index, compute_legacy_pillars,
)


def analyze_full_saju(birth_date: datetime.date, hour: int, minute: int, gender: str = "남성", city: str = "서울") -> Dict[str, Any]:
    time_p, day_p, month_p, year_p, engine_label = compute_legacy_pillars(birth_date, hour, minute, gender=gender, city=city)
    pillars = [("시주(時柱)", time_p), ("일주(日柱)", day_p), ("월주(月柱)", month_p), ("연주(年柱)", year_p)]
    counts = {k: 0 for k in ELEMENT_KEYS}
    ten_god_counts: Dict[str, int] = {}
    ilgan_el, ilgan_yy = day_p["gan_el"], day_p["gan_yy"]
    for label, p in pillars:
        counts[p["gan_el"]] += 1
        counts[p["ji_el"]] += 1
        if label != "일주(日柱)":
            tg_g = calc_ten_god(ilgan_el, ilgan_yy, p["gan_el"], p["gan_yy"])
            ten_god_counts[tg_g] = ten_god_counts.get(tg_g, 0) + 1
        tg_j = calc_ten_god(ilgan_el, ilgan_yy, p["ji_el"], p["ji_yy"])
        ten_god_counts[tg_j] = ten_god_counts.get(tg_j, 0) + 1
    is_strong = (counts[ilgan_el] + counts[GENERATED_BY[ilgan_el]]) >= (
        counts[GENERATES[ilgan_el]] + counts[CONTROLS[ilgan_el]] + counts[CONTROLLED_BY[ilgan_el]]
    )
    if is_strong:
        yongsin_el = CONTROLS[ilgan_el] if counts[CONTROLS[ilgan_el]] <= counts[GENERATES[ilgan_el]] else GENERATES[ilgan_el]
        gisin_el = GENERATED_BY[ilgan_el]
    else:
        yongsin_el = GENERATED_BY[ilgan_el] if counts[GENERATED_BY[ilgan_el]] >= counts[ilgan_el] else ilgan_el
        gisin_el = CONTROLS[ilgan_el]
    dominant_god = max(ten_god_counts.items(), key=lambda x: x[1])[0] if ten_god_counts else "정인"
    geokguk_map = {
        "정관": "정관격(正官格) — 질서·책임·제도권 리더십",
        "편관": "편관격(偏官格) — 돌파력·결단·현장 지휘력",
        "정재": "정재격(正財格) — 성실 축적·안정 재무 관리",
        "편재": "편재격(偏財格) — 사업성·확장·순환 감각",
        "식신": "식신격(食神格) — 전문성·꾸준한 생산·실력 발휘",
        "상관": "상관격(傷官格) — 기획·변혁·독창적 돌파구",
        "정인": "정인격(正印格) — 학문·문서·보호·정통 기반",
        "편인": "편인격(偏印格) — 직관·특수기술·심리 통찰",
        "비견": "건록/비견격 — 자립심·주도성·경쟁 돌파",
        "겁재": "양인/겁재격 — 승부근성·추진력·판 전환",
    }
    geokguk = geokguk_map.get(dominant_god, f"{dominant_god}격 — 실전 균형형")
    age_now = max(1, 2026 - birth_date.year + 1)
    direction = 1 if ((ilgan_yy == "양" and gender == "남성") or (ilgan_yy == "음" and gender == "여성")) else -1
    daeun_start = max(2, min(9, (abs(birth_date.day - 15) % 8) + 2))
    m_ji_i = next((i for i, j in enumerate(JIJI_LIST) if j["hanja"] == month_p["ji_hanja"]), 0)
    daeun_list = []
    for step in range(6):
        s_a, e_a = daeun_start + step * 10, daeun_start + step * 10 + 9
        dp = gan_ji_from_index((m_ji_i + direction * (step + 1)) % 60)
        daeun_list.append({
            "range": f"{s_a}~{e_a}세",
            "pillar": dp["pillar"],
            "ten_god": calc_ten_god(ilgan_el, ilgan_yy, dp["gan_el"], dp["gan_yy"]),
            "element": dp["gan_el"],
            "active": s_a <= age_now <= e_a,
        })
    active_daeun = next((d for d in daeun_list if d["active"]), daeun_list[0])
    strength_text = "신강(身強) — 일간 자생·주체성 강함" if is_strong else "신약(身弱) — 환경·인수·조율 활용 중시"
    return {
        "engine_label": engine_label,
        "pillars": pillars,
        "time_p": time_p,
        "day_p": day_p,
        "month_p": month_p,
        "year_p": year_p,
        "elements": counts,
        "is_strong": is_strong,
        "strength_text": strength_text,
        "yongsin": yongsin_el,
        "gisin": gisin_el,
        "geokguk": geokguk,
        "daeun_list": daeun_list,
        "active_daeun": active_daeun,
        "classical_note": f"《적천수·자평진전》 관점에서 일간 {day_p['gan_ko']}({day_p['gan_hanja']})는 {strength_text} 흐름이며 용신은 {yongsin_el}, 기신은 {gisin_el}입니다.",
        "nawoon_note": f"나운명리 29년 실전 해석: {day_p['ko_pillar']}({day_p['pillar']}) 일주는 {geokguk} 성향이며 현재 {active_daeun['range']} {active_daeun['pillar']}({active_daeun['ten_god']}) 대운 구간입니다.",
    }


def analyze_deep_fortune(saju_info: Dict[str, Any], target_dt: datetime.datetime, question: str = "") -> Dict[str, Any]:
    t_date = target_dt.date()
    _, ilun_p, seun_p, _, _ = compute_legacy_pillars(t_date, target_dt.hour, target_dt.minute)
    ji_idx = (((target_dt.hour * 60 + target_dt.minute) + 60) // 120) % 12
    d_idx = ((t_date - datetime.date(1900, 1, 1)).days + 10) % 60
    gan_idx = ((d_idx % 10) * 2 + ji_idx) % 10
    siun_p = {
        "pillar": CHEONGAN_LIST[gan_idx]["hanja"] + JIJI_LIST[ji_idx]["hanja"],
        "gan_el": CHEONGAN_LIST[gan_idx]["element"],
        "gan_yy": CHEONGAN_LIST[gan_idx]["yy"],
        "ji_el": JIJI_LIST[ji_idx]["element"],
        "ji_yy": JIJI_LIST[ji_idx]["yy"],
        "sijin": JIJI_LIST[ji_idx]["sijin"],
    }
    ilgan_el, ilgan_yy, yongsin_el = saju_info["day_p"]["gan_el"], saju_info["day_p"]["gan_yy"], saju_info["yongsin"]
    ilun_tg = calc_ten_god(ilgan_el, ilgan_yy, ilun_p["gan_el"], ilun_p["gan_yy"])
    siun_tg = calc_ten_god(ilgan_el, ilgan_yy, siun_p["gan_el"], siun_p["gan_yy"])
    seun_tg = calc_ten_god(ilgan_el, ilgan_yy, seun_p["gan_el"], seun_p["gan_yy"])
    score = 54 + (hashlib.sha256(f"{saju_info['day_p']['pillar']}|{t_date.isoformat()}|{question}".encode()).digest()[0] % 41)
    if ilun_p["gan_el"] == yongsin_el or siun_p["ji_el"] == yongsin_el:
        score = min(96, score + 6)
    return {
        "timestamp_str": f"{target_dt.strftime('%Y-%m-%d %H:%M')} · 일운 {ilun_p['pillar']} · 시운 {siun_p['pillar']} · 세운 {seun_p['pillar']}",
        "headline": f"오늘은 「{ilun_tg} · 흐름 조율」 의 날",
        "summary": f"일간 {saju_info['day_p']['gan_ko']}({ilgan_el})에게 오늘 일운 {ilun_p['pillar']}은 {ilun_tg} 기운이며, 현재 {siun_p['sijin']}({siun_p['pillar']})은 {siun_tg} 흐름입니다.",
        "meta_line_1": f"일간 {saju_info['day_p']['gan_hanja']}({saju_info['day_p']['gan_ko']}) × 일운 {ilun_p['pillar']} → {ilun_tg} · 시운 {siun_p['pillar']}({siun_tg})",
        "meta_line_2": f"세운 {seun_p['pillar']}({seun_tg}) · 용신 {yongsin_el}",
        "score": score,
        "ilun_tg": ilun_tg,
        "siun_tg": siun_tg,
        "seun_tg": seun_tg,
        "consult_guide": f"• 직업/사업: {seun_p['pillar']}({seun_tg}) 세운과 {ilun_tg} 일운 조율\n• 재물/계약: 용신({yongsin_el}) 기준 실익 점검\n• 대인/심리: {siun_tg} 시운 페이스로 차분한 기록 유지",
    }


def answer_deep_consultation(saju_info: Dict[str, Any], question: str, tier: str = "FREE") -> str:
    f = analyze_deep_fortune(saju_info, datetime.datetime.now(), question)
    return (
        f"[나운명리 심층 상담 · {saju_info['day_p']['ko_pillar']}({saju_info['day_p']['pillar']}) 일주]\n\n"
        f"질문: {question.strip()}\n"
        f"격국: {saju_info['geokguk']}\n"
        f"용신/기신: {saju_info['yongsin']} / {saju_info['gisin']}\n\n"
        f"{f['consult_guide']}"
    )
