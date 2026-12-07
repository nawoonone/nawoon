# -*- coding: utf-8 -*-
"""
자평명리 종합 분석 엔진
- 억부 / 조후 / 통관
- 십신 / 격국
- 대운·세운·월운
- 고전 관점: 적천수·궁통보감·삼명통회 (실무 요약 규칙)
기존 case 유사도·ML 규칙과 병행.
"""
from __future__ import annotations
from saju_ml.life_ko import format_life_markdown, to_ko_event

from datetime import date
from typing import Any, Dict, List, Optional, Tuple
from saju_ml.stem_he import analyze_stem_he
from saju_ml.mulsang import (
    build_mulsang_lead, answer_by_topic_mulsang, topic_of,
)

STEMS = list("甲乙丙丁戊己庚辛壬癸")
BRANCHES = list("子丑寅卯辰巳午未申酉戌亥")

STEM_EL = {
    "甲": "목", "乙": "목", "丙": "화", "丁": "화", "戊": "토",
    "己": "토", "庚": "금", "辛": "금", "壬": "수", "癸": "수",
}
BRANCH_EL = {
    "子": "수", "丑": "토", "寅": "목", "卯": "목", "辰": "토", "巳": "화",
    "午": "화", "未": "토", "申": "금", "酉": "금", "戌": "토", "亥": "수",
}
# 지지 장간 (주력)
BRANCH_HIDDEN = {
    "子": ["癸"], "丑": ["己", "癸", "辛"], "寅": ["甲", "丙", "戊"],
    "卯": ["乙"], "辰": ["戊", "乙", "癸"], "巳": ["丙", "庚", "戊"],
    "午": ["丁", "己"], "未": ["己", "丁", "乙"], "申": ["庚", "壬", "戊"],
    "酉": ["辛"], "戌": ["戊", "辛", "丁"], "亥": ["壬", "甲"],
}
YANG_STEM = set("甲丙戊庚壬")

# 생극
SHENG = {"목": "화", "화": "토", "토": "금", "금": "수", "수": "목"}
KE = {"목": "토", "토": "수", "수": "화", "화": "금", "금": "목"}
SHENG_ME = {v: k for k, v in SHENG.items()}
KE_ME = {v: k for k, v in KE.items()}

# 월령 왕상휴수사 (간단: 월지 오행 기준)
MONTH_WANG = {
    "寅": "목", "卯": "목", "辰": "토",
    "巳": "화", "午": "화", "未": "토",
    "申": "금", "酉": "금", "戌": "토",
    "亥": "수", "子": "수", "丑": "토",
}

# 조후: 일간별 한난조습 선호 (궁통보감 취지 요약)
# cold=한, hot=난, dry=조, wet=습  — 부족하면 조후 용신 후보
TIAOHU = {
    "甲": {"need": ["화", "토"], "avoid_excess": ["수"], "note": "목은 한습을 꺼리고 풍화를 기뻐함(궁통보감 취지)."},
    "乙": {"need": ["화", "토"], "avoid_excess": ["수"], "note": "을목은 화로 온난하고 토로 재기를 봄."},
    "丙": {"need": ["수", "금"], "avoid_excess": ["화"], "note": "병화는 염상에 수가 필요하고 금수가 조후에 중요."},
    "丁": {"need": ["수", "갑"], "avoid_excess": ["화", "토"], "note": "정화는 갑목·수가 등화가 됨(적천수·궁통 취지)."},
    "戊": {"need": ["갑", "병", "수"], "avoid_excess": ["토"], "note": "무토는 갑병으로 소토하고 수가 있으면 통관."},
    "己": {"need": ["갑", "병"], "avoid_excess": ["수"], "note": "기토는 병화 온난·갑목 소토가 핵심."},
    "庚": {"need": ["병", "정", "갑"], "avoid_excess": ["금", "수"], "note": "경금은 화로 단련하고 목이 있으면 용기가 드러남."},
    "辛": {"need": ["임", "병", "임수"], "avoid_excess": ["화"], "note": "신금은 임수 함련·병화 제련 논점이 큼."},
    "壬": {"need": ["병", "무"], "avoid_excess": ["수"], "note": "임수는 병화가 조후·무토가 제간이 됨."},
    "癸": {"need": ["병", "갑"], "avoid_excess": ["금"], "note": "계수는 병화 조후·갑목이 설수가 됨."},
}

# 십신 이름 (일간 기준 천간)
def stem_shishen(day: str, other: str) -> str:
    if day not in STEM_EL or other not in STEM_EL:
        return "-"
    de, oe = STEM_EL[day], STEM_EL[other]
    same = (day in YANG_STEM) == (other in YANG_STEM)
    if oe == de:
        return "비견" if same else "겁재"
    if oe == SHENG[de]:
        return "식신" if same else "상관"
    if oe == KE[de]:
        return "편재" if same else "정재"
    if oe == KE_ME[de]:
        return "편관" if same else "정관"
    if oe == SHENG_ME[de]:
        return "편인" if same else "정인"
    return "-"


def _row_chars(row: dict) -> List[Tuple[str, str]]:
    return [
        ("년", row.get("year_stem") or "?", row.get("year_branch") or "?"),
        ("월", row.get("month_stem") or "?", row.get("month_branch") or "?"),
        ("일", row.get("day_stem") or "?", row.get("day_branch") or "?"),
        ("시", row.get("hour_stem") or "?", row.get("hour_branch") or "?"),
    ]


def analyze_elements(row: dict, feats: dict) -> Dict[str, Any]:
    counts = {e: 0.0 for e in ["목", "화", "토", "금", "수"]}
    # 천간 1.0, 지지 1.0, 장간 0.3
    for _, s, b in _row_chars(row):
        if s in STEM_EL:
            counts[STEM_EL[s]] += 1.0
        if b in BRANCH_EL:
            counts[BRANCH_EL[b]] += 1.0
        for h in BRANCH_HIDDEN.get(b, []):
            counts[STEM_EL[h]] += 0.3
    # feats 보정
    for e in counts:
        if feats.get(e) is not None:
            counts[e] = max(counts[e], float(feats.get(e) or 0))
    total = sum(counts.values()) or 1.0
    ratios = {e: counts[e] / total for e in counts}
    return {"counts": counts, "ratios": ratios}


def analyze_strength(day: str, month_br: str, counts: Dict[str, float], feats: dict) -> Dict[str, Any]:
    day_el = STEM_EL.get(day, "토")
    wang = MONTH_WANG.get(month_br, "토")
    # 득령
    deungryeong = day_el == wang
    # 득지: 일지 본기
    day_br = None  # filled by caller via feats
    # 득세: 비겁+인성 합
    help_score = counts.get(day_el, 0) + counts.get(SHENG_ME.get(day_el, ""), 0)
    hurt_score = counts.get(KE_ME.get(day_el, ""), 0) + counts.get(SHENG.get(day_el, ""), 0) * 0.5
    score = help_score - hurt_score + (1.2 if deungryeong else 0)
    if feats.get("강약") in ("신강", "신약", "중화"):
        label = feats.get("강약")
    else:
        label = "신강" if score >= 1.5 else ("신약" if score <= 0.2 else "중화")
    return {
        "day_el": day_el,
        "month_wang": wang,
        "deungryeong": deungryeong,
        "help_score": round(help_score, 2),
        "hurt_score": round(hurt_score, 2),
        "score": round(score, 2),
        "label": label,
    }


def analyze_yongsin_eokbu(day: str, strength: str, counts: Dict[str, float]) -> Dict[str, Any]:
    de = STEM_EL.get(day, "토")
    if strength == "신약":
        yong = [SHENG_ME[de], de]  # 인, 비
        xi = [SHENG_ME[de]]
        ji = [KE_ME[de], KE[de]]  # 관, 재
        method = "억부(扶抑) — 신약이므로 억부용신은 인성·비겁으로 일주를 돕는 쪽"
    elif strength == "신강":
        yong = [SHENG[de], KE[de]]  # 식상, 재
        xi = [KE_ME[de]]  # 관
        ji = [de, SHENG_ME[de]]
        method = "억부(扶抑) — 신강이므로 식상·재·관으로 기세를 설기·제신"
    else:
        yong = [SHENG[de], SHENG_ME[de]]
        xi = [KE[de]]
        ji = [KE_ME[de]]
        method = "억부(扶抑) — 중화는 중화를 유지하는 오행을 우선"
    # 결핍 오행 가산
    weak = [e for e, v in counts.items() if v < 0.8]
    return {"용신": yong, "희신": xi, "기신": ji, "결핍": weak, "method": method}


def analyze_tiaohou(day: str, month_br: str, counts: Dict[str, float]) -> Dict[str, Any]:
    """조후용신 — 궁통보감 취지 요약."""
    season_el = MONTH_WANG.get(month_br, "토")
    tip = TIAOHU.get(day, {"need": [], "avoid_excess": [], "note": ""})
    need = list(tip.get("need", []))
    # 겨울(수령) 목화일간 → 화 필요, 여름(화령) 수금 → 수 필요
    cold_months = {"亥", "子", "丑"}
    hot_months = {"巳", "午", "未"}
    extra = []
    if month_br in cold_months and STEM_EL.get(day) in ("목", "수", "금"):
        extra.append("화(난) — 한랭월 조후")
    if month_br in hot_months and STEM_EL.get(day) in ("화", "토"):
        extra.append("수(한) — 염상월 조후")
    return {
        "월령": season_el,
        "need": need,
        "extra": extra,
        "avoid": tip.get("avoid_excess", []),
        "note": tip.get("note", ""),
        "source": "궁통보감·조후용신 취지",
    }


def analyze_tongguan(day: str, counts: Dict[str, float]) -> Dict[str, Any]:
    """통관 — 극이 강할 때 매개시킴."""
    de = STEM_EL.get(day, "토")
    enemy = KE_ME[de]  # 나를 극하는 오행 (관살)
    wealth = KE[de]
    # 관살이 강하고 비겁이 약하면 인성 통관, 재가 강하면 식상 통관 등
    msgs = []
    if counts.get(enemy, 0) >= 2 and counts.get(de, 0) < 1.5:
        med = SHENG_ME[de]  # 인성이 관을 화시
        msgs.append(f"관살({enemy})이 우세 → 인성({med})으로 호관(護)하거나 통관.")
    if counts.get(wealth, 0) >= 2 and counts.get(de, 0) < 1.5:
        med = SHENG[de]
        msgs.append(f"재성({wealth})이 우세 → 식상({med})으로 생재·통관 흐름을 봄.")
    if counts.get(de, 0) >= 2.5 and counts.get(SHENG[de], 0) < 0.8:
        msgs.append(f"비겁 과다·식상 부족 → 식상({SHENG[de]})이 통관의 열쇠.")
    if not msgs:
        msgs.append("극이 한쪽으로 치우치지 않아 통관 긴급도는 낮음. 억부·조후를 우선.")
    return {"messages": msgs, "source": "자평 통관 법"}


def analyze_geju(day: str, month_stem: str, month_br: str, row: dict) -> Dict[str, Any]:
    """월령 격국 추정 (자평 외격 개요)."""
    # 월지 본기 십신으로 정격 추정
    main_hidden = (BRANCH_HIDDEN.get(month_br) or ["戊"])[0]
    # 월간이 있으면 월간 우선
    focus = month_stem if month_stem in STEM_EL else main_hidden
    ss = stem_shishen(day, focus)
    geju_map = {
        "정관": "정관격 기세 — 명예·조직·책임이 주제. 재가 생관하면 관성이 실해짐.",
        "편관": "칠살격 기세 — 압박·전문·무·기술. 식이 제살하거나 인이 호살하면 성립.",
        "정재": "정재격 기세 — 안정 재물·성실 운영. 관이 있으면 재관쌍미.",
        "편재": "편재격 기세 — 기회·이동·사업 확장. 비겁 탈재 주의.",
        "식신": "식신격 기세 — 수예·의식·표현. 식신이 생재하면 풍요.",
        "상관": "상관격 기세 — 재능·반골·기술. 상관견관 주의, 재로 통관.",
        "정인": "정인격 기세 — 학문·문서·귀인. 재가 파인하면 인격이 깨짐.",
        "편인": "편인격 기세 — 특수 지식·기예. 식신을 꺼리는 면이 있음.",
        "비견": "건록·비겁 기세 — 독립·자아. 재가 약하면 경쟁 소모.",
        "겁재": "겁재 기세 — 쟁재·돌파. 관이 있으면 제겁.",
    }
    desc = geju_map.get(ss, f"월지·월간 중심 십신 {ss} — 외격 세부 확정은 투간· 확인 필요.")
    # 삼명통회/적천수 한 줄
    classic = (
        f"적천수 취지: 일간과 월령의 억부·한난이 우선이며, 격은 그 다음입니다. "
        f"삼명통회 취지: 월령 용신이 근이 되고 세·운이 그 근을 돕는지 봅니다."
    )
    return {"월지본기": main_hidden, "격국십신": ss, "설명": desc, "고전": classic}


def analyze_shishen_detail(day: str, row: dict) -> List[str]:
    lines = []
    for label, s, b in _row_chars(row):
        ss = stem_shishen(day, s) if label != "일" else "일주"
        bs = stem_shishen(day, (BRANCH_HIDDEN.get(b) or ["?"])[0])
        lines.append(f"{label}주 {s}{b}: 천간 {ss}, 지지본기 {bs}")
    return lines


def analyze_luck(meta: dict, yong: List[str], day: str) -> Dict[str, Any]:
    dayun = meta.get("dayun") or []
    sewoon = meta.get("sewoon") or []
    wol = meta.get("wolwoon") or ""
    cur = None
    by = meta.get("birth_year")
    try:
        age = date.today().year - int(by)
        for d in dayun:
            if int(d.get("start_age", 0)) <= age <= int(d.get("end_age", 999)):
                cur = d
                break
    except Exception:
        cur = dayun[0] if dayun else None

    def gz_els(gz: str) -> List[str]:
        if not gz or len(gz) < 2:
            return []
        return [STEM_EL.get(gz[0], ""), BRANCH_EL.get(gz[1], "")]

    fav = []
    caut = []
    if cur:
        els = gz_els(cur.get("ganzhi", ""))
        if any(e in yong for e in els):
            fav.append(f"현재 대운 {cur.get('ganzhi')} 이 용신 오행과 닿음 → 확장·결정에 유리한 구간.")
        else:
            caut.append(f"현재 대운 {cur.get('ganzhi')} 은 용신과 거리 있음 → 현상 유지·내실.")
    for s in sewoon:
        if not s.get("current") and not (s.get("year") and abs(int(s["year"]) - date.today().year) <= 1):
            continue
        els = gz_els(s.get("ganzhi", ""))
        if any(e in yong for e in els):
            fav.append(f"세운 {s.get('year')} {s.get('ganzhi')} → 용신 동행, 계약·공개·혼인 창으로 검토.")
    if wol:
        els = gz_els(wol)
        if any(e in yong for e in els):
            fav.append(f"월운 {wol} 이 용신 계열 → 이달 실행력 높음.")
    return {
        "current_dayun": cur,
        "favorable": fav or ["용신과 직접 겹치는 당해 대운·세운이 뚜렷하지 않음. 희신 세운을 차선으로."],
        "caution": caut,
        "wolwoon": wol,
        "ilwoon": meta.get("ilwoon") or "",
    }


def _case_block(cases: List[dict]) -> List[str]:
    lines = []
    life_cases = [c for c in (cases or []) if c.get("life")]
    if not life_cases:
        lines.append("생애 기록이 있는 유사 사례가 부족합니다. 대운·세운 중심으로 보시면 됩니다.")
        return lines
    lines.append(
        "아래는 **명식 구조가 비슷한 공개 사례**입니다. "
        "그 사람의 연도를 그대로 따르라는 뜻이 아니라, "
        "같은 십신·대운 패턴에서 어떤 일이 열렸는지 참고용입니다."
    )
    for i, c in enumerate(life_cases[:3], 1):
        block = format_life_markdown(
            c.get("life") or {},
            name=c.get("name") or f"사례{i}",
            similarity=float(c.get("similarity") or 0),
        )
        if block:
            lines.append(block)
    lines.append(
        "→ 회원님 달력에는 **용신·희신이 사는 세운·월운**을 먼저 올려 보세요."
    )
    return lines


def build_classical_consultation(
    feats: dict,
    row: dict,
    meta: dict,
    cases: Optional[List[dict]] = None,
    question: str = "",
) -> Dict[str, Any]:
    day = feats.get("일간") or row.get("day_stem") or "甲"
    month_br = feats.get("월지") or row.get("month_branch") or "子"
    month_stem = row.get("month_stem") or "?"
    el = analyze_elements(row, feats)
    strength = analyze_strength(day, month_br, el["counts"], feats)
    eokbu = analyze_yongsin_eokbu(day, strength["label"], el["counts"])
    tiaohou = analyze_tiaohou(day, month_br, el["counts"])
    tongguan = analyze_tongguan(day, el["counts"])
    geju = analyze_geju(day, month_stem, month_br, row)
    sh_lines = analyze_shishen_detail(day, row)
    luck = analyze_luck(meta, eokbu["용신"], day)

    sections: List[Dict[str, str]] = []
    topic = topic_of(question or "")

    # 0 물상론 베이스
    mlead = build_mulsang_lead(row, feats, question or "")
    mtopic = answer_by_topic_mulsang(
        topic, day, feats, row, eokbu["용신"], meta.get("gender") or row.get("gender") or ""
    )
    sections.append({
        "title": "0. 물상론 베이스",
        "body": chr(10).join(mlead + [""] + mtopic),
    })

    sections.append({
        "title": "0-2. 천간합 통변",
        "body": chr(10).join(analyze_stem_he(row)),
    })

    # 1 명식·십신
    sections.append({
        "title": "1. 명식·십신 (자평)",
        "body": "\n".join([
            f"일간 **{day}({strength['day_el']})** · 월지 **{month_br}** · 월령왕 **{strength['month_wang']}**",
            f"강약 **{strength['label']}** (득령 {'예' if strength['deungryeong'] else '아니오'} · "
            f"도움 {strength['help_score']} / 설기 {strength['hurt_score']})",
            f"오행 목{el['counts']['목']:.1f} 화{el['counts']['화']:.1f} 토{el['counts']['토']:.1f} "
            f"금{el['counts']['금']:.1f} 수{el['counts']['수']:.1f}",
            *sh_lines,
        ]),
    })

    # 2 격국
    sections.append({
        "title": "2. 격국",
        "body": "\n".join([
            f"월지 본기 **{geju['월지본기']}** → 격국 십신 **{geju['격국십신']}**",
            geju["설명"],
            geju["고전"],
        ]),
    })

    # 3 억부 용신
    sections.append({
        "title": "3. 억부 용신",
        "body": "\n".join([
            eokbu["method"],
            f"**용신** {', '.join(eokbu['용신'])}",
            f"**희신** {', '.join(eokbu['희신'])}",
            f"**기신** {', '.join(eokbu['기신'])}",
            f"결핍 오행: {', '.join(eokbu['결핍']) if eokbu['결핍'] else '뚜렷한 결핍 없음'}",
        ]),
    })

    # 4 조후
    sections.append({
        "title": "4. 조후용신 (궁통보감 취지)",
        "body": "\n".join([
            tiaohou["note"],
            f"월령 오행 {tiaohou['월령']}",
            f"조후 수요: {', '.join(str(x) for x in tiaohou['need']) or '-'}",
            f"계절 보정: {', '.join(tiaohou['extra']) or '없음'}",
            f"과다 주의: {', '.join(str(x) for x in tiaohou['avoid']) or '-'}",
            f"출처 메모: {tiaohou['source']}",
        ]),
    })

    # 5 통관
    sections.append({
        "title": "5. 통관",
        "body": "\n".join(tongguan["messages"] + [f"({tongguan['source']})"]),
    })

    # 6 대운 세운 월운
    cur = luck["current_dayun"]
    luck_lines = []
    if cur:
        luck_lines.append(
            f"**현재 대운** {cur.get('ganzhi')} "
            f"({cur.get('start_age')}~{cur.get('end_age')}세, "
            f"{cur.get('start_year')}~{cur.get('end_year')})"
        )
    luck_lines.append(f"월운 {luck['wolwoon'] or '-'} · 일운 {luck['ilwoon'] or '-'}")
    luck_lines.append("**유리**")
    luck_lines += [f"- {x}" for x in luck["favorable"]]
    if luck["caution"]:
        luck_lines.append("**주의**")
        luck_lines += [f"- {x}" for x in luck["caution"]]
    luck_lines.append(
        "적천수 취지: 운이 용신을 돕는가가 길흉의 칼날. "
        "삼명통회 취지: 세운은 대운의 문을 열고 닫음."
    )
    sections.append({"title": "6. 대운·세운·월운", "body": "\n".join(luck_lines)})

    # 7 질문별 실전 결론
    q = question or "종합"
    concl = [
        f"질문 초점: **{q}**",
        f"억부 용신({', '.join(eokbu['용신'])}) + 조후({', '.join(str(x) for x in tiaohou['need'][:2])}) "
        "가 겹치는 세운·월운에 계약·혼인·이직·수술을 배치하세요.",
        f"기신({', '.join(eokbu['기신'])}) 세력 해에는 보증·과확장을 멈추는 것이 자평의 실전입니다.",
    ]
    if any(k in q for k in ["결혼", "연애", "배우자"]):
        concl.append("연애·결혼: 여명 관, 남명 재가 용신·희신 세운에 들어올 때 공식화.")
    if any(k in q for k in ["재물", "돈", "투자", "사업"]):
        concl.append("재물: 식상생재·재성이 용신인 해에 매출 창을 열고, 비겁 탈재 해에는 지분 문서를 고정.")
    if any(k in q for k in ["이직", "직장", "승진", "직업"]):
        concl.append("직업: 관살·인성 또는 식상 트리거 해에 이력·사업자·직함 변경.")
    if any(k in q for k in ["건강"]):
        concl.append("건강: 조후 반대 오행 과다·충형 세운에 검진·과로 관리.")
    sections.append({"title": "7. 실전 결론", "body": "\n".join(concl)})

    # 8 사례
    sections.append({
        "title": "8. 유사 사례 교차검증",
        "body": "\n".join(_case_block(cases or [])),
    })

    return {
        "sections": sections,
        "strength": strength,
        "eokbu": eokbu,
        "tiaohou": tiaohou,
        "geju": geju,
        "luck": luck,
    }
