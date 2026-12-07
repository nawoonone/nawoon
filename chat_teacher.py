# -*- coding: utf-8 -*-
"""
질문별 상담 — 주제 완전 분리 + 연·월·일 + (선택) 웹 보강
"""
from __future__ import annotations

import re
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from saju_ml.life_ko import format_life_markdown
from saju_ml import practical_guide as PG
from saju_ml.consult_depth import build_depth_section

STEMS = list("甲乙丙丁戊己庚辛壬癸")
BRANCHES = list("子丑寅卯辰巳午未申酉戌亥")
EL = {
    "甲": "목", "乙": "목", "丙": "화", "丁": "화", "戊": "토", "己": "토",
    "庚": "금", "辛": "금", "壬": "수", "癸": "수",
    "子": "수", "丑": "토", "寅": "목", "卯": "목", "辰": "토", "巳": "화",
    "午": "화", "未": "토", "申": "금", "酉": "금", "戌": "토", "亥": "수",
}
_HANGUL_STEM = {"갑":"甲","을":"乙","병":"丙","정":"丁","무":"戊","기":"己","경":"庚","신":"辛","임":"壬","계":"癸"}
STEM_KO = {
    "甲": "갑목", "乙": "을목", "丙": "병화", "丁": "정화", "戊": "무토",
    "己": "기토", "庚": "경금", "辛": "신금", "壬": "임수", "癸": "계수",
}
BRANCH_KO = {
    "子": "자", "丑": "축", "寅": "인", "卯": "묘", "辰": "진", "巳": "사",
    "午": "오", "未": "미", "申": "신", "酉": "유", "戌": "술", "亥": "해",
}
SHENG_ME = {"목": "수", "화": "목", "토": "화", "금": "토", "수": "금"}
SHENG = {"목": "화", "화": "토", "토": "금", "금": "수", "수": "목"}
KE = {"목": "토", "화": "금", "토": "수", "금": "목", "수": "화"}
KE_ME = {"목": "금", "화": "수", "토": "목", "금": "화", "수": "토"}
_YEAR_STEM_TO_IN_BASE = {0: 2, 5: 2, 1: 4, 6: 4, 2: 6, 7: 6, 3: 8, 8: 8, 4: 0, 9: 0}

# 배우자 오행 → 이미지 (일반 명리 통변, 특정 사이트 복제 아님)
PARTNER_IMAGE = {
    "목": "성장·기획·교육·콘텐츠. 방향을 잡아 주고 말과 아이디어가 분명한 타입.",
    "화": "표현·영업·예술·서비스처럼 밖으로 드러나는 일. 감정 표현이 밝고 적극적인 타입.",
    "토": "실무·중재·부동산·관리. 약속을 지키고 생활을 안정시키는 타입.",
    "금": "전문직·기술·법·회계·의료 등 규칙이 있는 일. 결단이 빠르고 선을 지키는 타입.",
    "수": "기획·연구·유통·상담. 속을 깊게 보고 유연하게 움직이는 타입.",
}


def detect_topic(q: str) -> str:
    q = (q or "").strip()
    if re.search(r"어떤\s*사람|배우자\s*상|누구를\s*만나|이상형|짝\s*상|배필", q):
        return "partner"
    if re.search(r"부동산|매매|임대|전세|월세|분양|잔금|층수|아파트|오피스텔|상가|토지|재건축|재개발", q):
        return "estate"
    if re.search(r"이사|이주|입주|집\s*옮|거처", q):
        return "move"
    if re.search(r"결혼|연애|배우자|이혼|재혼|인연|여인|남자\s*연", q):
        return "marriage"
    if re.search(r"재물|돈|투자|자산|수입|부자|월급|프레임", q):
        return "wealth"
    if re.search(r"이직|승진|직업|직장|취업|사업|회사|커리어", q):
        return "career"
    if re.search(r"건강|병|병원|수술|몸|수면|피로", q):
        return "health"
    if re.search(r"자녀|자식|아이|임신", q):
        return "children"
    return "general"


def _year_gz(year: int) -> str:
    i = (year - 1984) % 60
    return STEMS[i % 10] + BRANCHES[i % 12]


def _month_gz(year: int, month: int) -> str:
    yi = (year - 1984) % 60
    base = _YEAR_STEM_TO_IN_BASE[yi % 10]
    mi = 11 if month == 1 else month - 2
    return STEMS[(base + mi) % 10] + BRANCHES[(2 + mi) % 12]


def _day_gz(d: date) -> str:
    delta = (d - date(1900, 1, 1)).days
    di = (delta + 10) % 60
    return STEMS[di % 10] + BRANCHES[di % 12]


def _yong_xi_ji(day_stem: str, strength: str = "") -> Tuple[List[str], List[str], List[str]]:
    de = EL.get(day_stem, "토")
    weak = "신강" not in (strength or "")
    if weak:
        return [SHENG_ME[de], de], [SHENG_ME[de]], [KE_ME[de], SHENG[de]]
    return [SHENG[de], KE[de]], [KE[de]], [SHENG_ME[de], de]


def _gz_els(gz: str) -> List[str]:
    return [EL[ch] for ch in (gz or "") if ch in EL]


def _score_gz(gz: str, yong, xi, ji, topic: str) -> int:
    score = 0
    for e in _gz_els(gz):
        if e in yong:
            score += 3
        elif e in xi:
            score += 2
        elif e in ji:
            score -= 2
    # 주제 가중
    if topic == "move":
        # 이동·변경: 식상·비겁 동행 가점, 인성 과다 감점
        for e in _gz_els(gz):
            if e in yong:
                score += 1
    elif topic in ("marriage", "partner"):
        for e in _gz_els(gz):
            if e in yong or e in xi:
                score += 1
    elif topic == "wealth":
        for e in _gz_els(gz):
            if e in yong:
                score += 1
    elif topic == "health":
        for e in _gz_els(gz):
            if e in ji:
                score -= 1
    return score


def _label(score: int) -> str:
    if score >= 3:
        return "유리"
    if score <= -2:
        return "주의"
    return "보통"


def _ensure_sewoon(meta: dict) -> List[dict]:
    today = date.today().year
    by_y = {
        int(s["year"]): s
        for s in (meta.get("sewoon") or [])
        if isinstance(s, dict) and s.get("year")
    }
    out = []
    for y in range(today - 1, today + 7):
        if y in by_y:
            s = dict(by_y[y])
            s["ganzhi"] = s.get("ganzhi") or _year_gz(y)
            s["current"] = y == today
            out.append(s)
        else:
            out.append({"year": y, "ganzhi": _year_gz(y), "current": y == today})
    return out


def _rank_years(sewoon, yong, xi, ji, topic) -> List[dict]:
    ranked = []
    for s in sewoon:
        gz = s.get("ganzhi") or _year_gz(int(s["year"]))
        sc = _score_gz(gz, yong, xi, ji, topic)
        ranked.append({
            "year": int(s["year"]), "ganzhi": gz, "score": sc,
            "label": _label(sc), "current": bool(s.get("current")),
        })
    ranked.sort(key=lambda x: (-x["score"], x["year"]))
    return ranked


def _rank_months(year: int, yong, xi, ji, topic) -> List[dict]:
    out = []
    for m in range(1, 13):
        gz = _month_gz(year, m)
        sc = _score_gz(gz, yong, xi, ji, topic)
        out.append({"year": year, "month": m, "ganzhi": gz, "score": sc, "label": _label(sc)})
    out.sort(key=lambda x: (-x["score"], x["month"]))
    return out


def _rank_days(year: int, month: int, yong, xi, ji, topic, top_k: int = 5) -> List[dict]:
    from calendar import monthrange
    last = monthrange(year, month)[1]
    today = date.today()
    scored = []
    for day in range(1, last + 1):
        d = date(year, month, day)
        if d < today:
            continue
        gz = _day_gz(d)
        sc = _score_gz(gz, yong, xi, ji, topic)
        scored.append({"date": d, "ganzhi": gz, "score": sc, "label": _label(sc)})
    scored.sort(key=lambda x: (-x["score"], x["date"]))
    return scored[:top_k]


def _timing_block(topic: str, ranked, yong, xi, ji, today: date, action_word: str) -> List[str]:
    """공통 연·월·일 블록 — action_word 로 문장만 바꿈."""
    lines: List[str] = []
    good = [r for r in ranked if r["label"] == "유리"]
    bad = [r for r in ranked if r["label"] == "주의"]
    lines.append("### 시기 (연)")
    if good:
        years = ", ".join(f"{r['year']}({r['ganzhi']})" for r in sorted(good, key=lambda x: x["year"]))
        lines.append(f"**{action_word}에 유리한 해: {years}**")
        lines.append(f"우선 순위 1위: **{good[0]['year']}년 ({good[0]['ganzhi']})**")
    else:
        lines.append(
            f"강한 유리 세운이 드물어, 상대 점수가 높은 "
            f"**{ranked[0]['year']}({ranked[0]['ganzhi']})** 를 실무 해로 씁니다."
        )
    if bad:
        by = ", ".join(f"{r['year']}({r['ganzhi']})" for r in sorted(bad, key=lambda x: x["year"]))
        lines.append(f"**미룰 해: {by}**")

    lines.append("")
    lines.append(f"용신 **{', '.join(yong)}** / 희신 **{', '.join(xi)}** / 기신 **{', '.join(ji)}**")
    for r in sorted(ranked, key=lambda x: x["year"]):
        mark = " ← 올해" if r["current"] else ""
        lines.append(f"- **{r['year']} {r['ganzhi']}** · {r['label']} (점수 {r['score']}){mark}")

    # 월
    lines.append("")
    lines.append("### 시기 (월)")
    focus_years = sorted({r["year"] for r in ranked if today.year <= r["year"] <= today.year + 2})[:3]
    slots = []
    for y in focus_years:
        months = _rank_months(y, yong, xi, ji, topic)
        future = [m for m in months if y > today.year or m["month"] >= today.month]
        top_m = [m for m in future if m["label"] == "유리"][:3] or future[:2]
        if not top_m:
            continue
        lines.append(
            f"**{y}년** 우선 월: " + ", ".join(
                f"{m['month']}월({m['ganzhi']})" for m in top_m
            )
        )
        slots.extend(top_m[:2])

    # 일
    lines.append("")
    lines.append("### 추천 날짜")
    concrete = []
    seen = set()
    for m in sorted(slots, key=lambda x: -x["score"])[:4]:
        key = (m["year"], m["month"])
        if key in seen:
            continue
        seen.add(key)
        days = _rank_days(m["year"], m["month"], yong, xi, ji, topic, 5)
        if not days:
            continue
        lines.append(f"**{m['year']}년 {m['month']}월**")
        for d in days[:4]:
            ds = d["date"].strftime("%Y-%m-%d")
            lines.append(f"- **{ds}** · 일진 {d['ganzhi']} · {d['label']} (점수 {d['score']})")
            if d["score"] >= 2 and len(concrete) < 8:
                concrete.append(ds)
    if concrete:
        lines.append("")
        lines.append(f"**실행 후보 날짜:** {', '.join(concrete)}")
    return lines


def _partner_profile(day_stem: str, yong: List[str], gender: str, pillars: str) -> List[str]:
    """어떤 사람을 만나야 하는가 — 배우자 오행·일간 합 후보."""
    de = EL.get(day_stem, "토")
    # 여명: 관성, 남명: 재성 (전통 자평 통변)
    g = (gender or "").strip()
    if g.startswith("여") or g.lower().startswith("f"):
        # 관 = 극아
        want_el = KE_ME[de]
        role = "관성(배우자로 보는 자리)"
    elif g.startswith("남") or g.lower().startswith("m"):
        want_el = KE[de]
        role = "재성(배우자로 보는 자리)"
    else:
        # 성별 미상: 용신 우선 + 관·재 병기
        want_el = yong[0] if yong else KE_ME[de]
        role = "용신·관재 병기"

    # 일간과 합하는 천간 (갑기, 을경, 병신, 정임, 무계)
    he_map = {"甲": "己", "己": "甲", "乙": "庚", "庚": "乙", "丙": "辛", "辛": "丙",
              "丁": "壬", "壬": "丁", "戊": "癸", "癸": "戊"}
    he = he_map.get(day_stem)

    stems_want = [s for s in STEMS if EL[s] == want_el]
    # 용신 오행 천간
    stems_yong = [s for s in STEMS if EL[s] in yong]

    lines = [
        "### 이 사주가 맞는 사람 (배우자상)",
        f"일간 **{STEM_KO.get(day_stem, day_stem)}** 기준으로 {role}을 봅니다.",
        f"**우선 오행: {want_el}** — {PARTNER_IMAGE.get(want_el, '')}",
    ]
    if want_el not in yong and yong:
        lines.append(
            f"동시에 원국 용신 **{', '.join(yong)}** 기운을 가진 사람이면 "
            f"관계도 일이 같이 굴러가기 쉽습니다. ({PARTNER_IMAGE.get(yong[0], '')})"
        )
    lines.append("")
    lines.append("**천간으로 보면**")
    lines.append(
        f"- 배우자 자리 오행에 해당하는 일간: "
        + ", ".join(STEM_KO[s] for s in stems_want)
    )
    if he:
        lines.append(
            f"- 일간과 합이 되는 천간 **{STEM_KO.get(he, he)}** 일간이면 "
            f"만남 후 관계가 묶이기 쉬운 합 구조입니다."
        )
    if stems_yong:
        lines.append(
            "- 용신 오행 일간: " + ", ".join(STEM_KO[s] for s in stems_yong[:4])
        )
    lines.append("")
    lines.append("**피하기 쉬운 타입**")
    ji_el = KE_ME[de] if want_el != KE_ME[de] else SHENG[de]
    # 기신 쪽
    lines.append(
        f"- 기신·과다 충돌 오행이 일·생활의 전부인 사람 "
        f"(이 명식 기신 쪽 기운만 강한 경우)은 끌려도 소모가 큽니다."
    )
    lines.append(
        "- ‘고쳐 주겠다’고 들어가는 관계보다, "
        f"**{want_el}·{yong[0] if yong else want_el}** 기운으로 이미 자기 생활이 있는 사람이 맞습니다."
    )
    lines.append("")
    lines.append("**만남 경로**")
    if want_el in ("목", "화"):
        lines.append("- 소개·모임·교육·행사처럼 말이 오가는 자리에서 인연이 붙기 쉽습니다.")
    elif want_el in ("금", "토"):
        lines.append("- 직장·전문 모임·가족 소개 등 신뢰가 먼저인 경로가 맞습니다.")
    else:
        lines.append("- 온라인보다 반복해서 마주치는 생활 반경(동네·취미·일)에서 붙는 경우가 많습니다.")
    return lines


def _find_section(sections: List[dict], *keys: str) -> str:
    for sec in sections or []:
        if any(k in (sec.get("title") or "") for k in keys):
            return (sec.get("body") or "").strip()
    return ""


def _pick_lines(body: str, keys: List[str], n: int = 4) -> str:
    if not body:
        return ""
    lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
    hit = [ln for ln in lines if any(k in ln for k in keys)]
    return "\n".join((hit or lines)[:n])


def format_cases_ko(cases: List[dict], topic: str, max_n: int = 2) -> str:
    # 주제별 카테고리
    prefer = {
        "marriage": ["감정·결혼"],
        "partner": ["감정·결혼"],
        "wealth": ["재물·자산", "사업·직업"],
        "career": ["사업·직업"],
        "move": ["사업·직업", "재물·자산"],
        "health": ["건강"],
    }.get(topic, ["감정·결혼", "사업·직업"])
    if not cases:
        return ""
    lines = ["### 실전 사례 참고 (같은 패턴만)"]
    n = 0
    for c in cases:
        if n >= max_n:
            break
        life = c.get("life") or {}
        # 주제 관련 카테고리만
        filtered = {k: life[k] for k in prefer if life.get(k)}
        if not filtered and topic not in ("partner",):
            continue
        use = filtered or life
        block = format_life_markdown(
            use, name=c.get("name") or "", similarity=float(c.get("similarity") or 0),
        )
        if block:
            lines.append(block)
            n += 1
    return "\n".join(lines) if n else ""


def _public_theory(
    topic: str,
    day_stem: str,
    yong: List[str],
    xi: List[str],
    ji: List[str],
    ranked: Optional[List[dict]] = None,
    pillars: str = "",
    gender: str = "",
) -> List[str]:
    """이 명식·용신·세운 점수에 묶인 공개 명리 통변 (템플릿 복붙 금지)."""
    ds = day_stem or ""
    y0 = (yong[0] if yong else "") or "-"
    x0 = (xi[0] if xi else "") or "-"
    j0 = (ji[0] if ji else "") or "-"
    ranked = ranked or []
    good = [r for r in ranked if r.get("label") == "유리"]
    mid = [r for r in ranked if r.get("label") == "보통"]
    bad = [r for r in ranked if r.get("label") == "주의"]
    good_s = ", ".join(f"{r['year']}({r.get('ganzhi','')})" for r in good[:5]) or "해당 구간 없음"
    bad_s = ", ".join(f"{r['year']}({r.get('ganzhi','')})" for r in bad[:4]) or "해당 구간 없음"
    mid_s = ", ".join(f"{r['year']}({r.get('ganzhi','')})" for r in mid[:3]) or "-"
    g = gender or ""
    role = "재성(배우자·돈의 별)" if g.startswith("남") else ("관성(배우자·직장의 별)" if g.startswith("여") else "재성·관성")

    head = [
        f"명식 `{pillars or '-'}` · 일간 **{STEM_KO.get(ds, ds)}** · 용신 **{y0}** · 희신 **{x0}** · 기신 **{j0}** 기준으로 공개 자평·세운 통변을 이 사주에 맞게 적용합니다.",
        f"이 사주에서 점수상 **유리 해:** {good_s} / **주의 해:** {bad_s} / 보통: {mid_s}.",
    ]


    if topic == "estate":
        body = [
            f"부동산은 재성·토 기운과 용신 방위가 겹치는 세에 계약·잔금을 모읍니다. 이 사주 유리 해 {good_s}, 주의 해 {bad_s} 를 캘린더에 고정하세요.",
            f"공개 자평·풍수 통변에서는 건물 유형·층수·산/수·개발 단계·매수/임대를 용신 {y0} 기준으로 갈라 봅니다. (출처 개인 블로그 화자는 표기하지 않습니다.)",
            f"계약 시간대·입지 물상은 추천 일진 오전~낮에 맞추고, 기신 {j0} 과 충돌하는 침수·공해·과소음 입지는 시세가 낮아도 후순위입니다.",
            f"실거주와 임대업을 섞을 때는 관리 가능한 규모만. 주의 해 {bad_s} 에는 추가 레버리지 매수를 열지 않습니다.",
        ]
    elif topic == "wealth":
        body = [
            f"재물은 식상이 생재하고 재성이 용신·희신({y0}·{x0}) 쪽에 붙을 때 수입 창이 열립니다. 위 유리 해에 계약·이체·투자 집행을 모으고, 주의 해({bad_s})에는 신규 부채·보증을 열지 않습니다.",
            f"일간 {STEM_KO.get(ds, ds)} 원국에서 기신 {j0} 이 세운 천간에 뜨면 지출·회수 지연이 커지므로, 그해는 확정 매출 정리와 현금 비중이 우선입니다.",
            "공개 상담에서도 ‘재성 글자 하나’만 보고 부자를 단정하지 않습니다. 일간 강약·비겁 탈재·관이 재를 다투는지를 위 점수표와 같이 봅니다.",
        ]
    elif topic == "marriage":
        body = [
            f"연애·혼인 진도는 {role}이 용신·희신으로 오거나 합이 성립하는 세를 후보로 잡습니다. 이 사주는 유리 해 {good_s} 에서 만남·교제 진도 확률이 올라갑니다.",
            f"서류·예식은 만남 해와 다를 수 있습니다. 유리 해에 인연이 열리면 그 다음 해·월 중 용신 {y0} 이 월운에 재등장하는 달에 혼인·동거 결정을 묶는 식이 실전에서 많이 씁니다.",
            f"주의 해 {bad_s} 에는 이별·지연·서류 오류 이슈를 먼저 점검하고, 기신 {j0} 이 강한 달에는 파국적 대화·충동 결혼을 피합니다.",
        ]
    elif topic == "partner":
        body = [
            f"배우자상은 일간 {STEM_KO.get(ds, ds)} 과 합·생하는 오행, 그리고 용신 {y0} 기운을 생활 속에 이미 가진 사람을 우선합니다.",
            f"희신 {x0} 기질(일·생활 리듬이 안정된 쪽)이 장기 혼인에 유리하고, 기신 {j0} 일색 상대는 초반 끌림과 별개로 마찰이 큽니다.",
            "십성만 맞지 않고 생활 시간표·돈 감각·가족 거리가 맞는지까지 보는 것이 공개 상담의 실무 기준입니다.",
        ]
    elif topic == "move":
        body = [
            f"이사·입주·잔금은 용신 {y0} 세운·월운에 모읍니다. 유리 해 {good_s} 의 추천 월·일진을 계약 도장일로 쓰세요.",
            f"주의 해 {bad_s} 에는 계약만 미루거나, 불가피하면 월운·일진에서 용신이 살아있는 날만 고릅니다.",
            f"주거 환경은 희신 {x0} 이 상하는 조건(채광·습기·소음)을 피하고, 기신 {j0} 이 강한 방위·업종 밀집 지역은 장기 거주 점수를 낮게 봅니다.",
        ]
    elif topic == "career":
        body = [
            f"이직·승진·사업 공개는 관성·인성·식상이 용신 {y0} 을 돕는 세운에 모읍니다. 유리 해 {good_s} 가 1차 후보입니다.",
            f"인성 세는 자격·문서·상위 결재, 식상 세는 작품·매출·개인 브랜드, 관성 세는 직함·소속 변화가 두드러집니다.",
            f"주의 해 {bad_s} (기신 {j0} 위주)에는 대형 이직보다 포트폴리오·내실 정리가 안전합니다.",
        ]
    elif topic == "health":
        body = [
            f"건강은 기신 {j0} 세운·월운에 과로·시술·무리한 다이어트를 넣지 않는 것이 우선입니다. 주의 해 {bad_s} 를 캘린더에 표시하세요.",
            f"회복·검진은 용신 {y0} · 희신 {x0} 달에 배치합니다. 목→간·근골, 화→심장·혈압, 토→소화, 금→호흡·피부, 수→신장·순환을 점검합니다.",
            "공개 조후론에서도 한난조습이 한쪽으로 치우친 해에 만성 이슈가 도진다고 보므로, 위 주의 해에는 수면·식사 루틴을 먼저 고정합니다.",
        ]
    else:
        body = [
            f"전체 흐름은 용신 {y0} 이 오는 해에 확장, 기신 {j0} 이 오는 해에 정리·수비입니다. 유리 {good_s} / 주의 {bad_s}.",
            "한 해의 길흉은 연주만이 아니라 월운·일진이 용신을 반복해 도와주는지로 세부 일정을 정합니다.",
            "질문을 재물·연애·이사·직업·건강 중 하나로 좁히면 같은 엔진이 연·월·일·상을 다시 갈라 계산합니다.",
        ]
    # 전문 보강 문단 (화자·특정 사이트명 블라인드)
    body.append(
        f"통변 순서는 ‘용신 확정 → 세운 점수 → 월운·일진 → 방위·물상’입니다. "
        f"일간 {STEM_KO.get(ds, ds)} 원국에서 기신 {j0} 이 세운 천간에 뜨는 해에는 신규 확장을 줄이고 정리·수비로 전환합니다."
    )
    body.append(
        "공개된 자평·궁통 조후·삼합육합 일반론을 이 명식 점수에 맞춰 재진술한 것이며, "
        "개인 상담 채널·유료 강의 화자명은 표기하지 않습니다."
    )
    return head + body


def _web_snippets(topic: str, pillars: str, day_stem: str) -> List[str]:
    """검색 보강 — 광고·동문서답 제거, 문장 완결된 것만. 실패 시 빈 목록."""
    try:
        import requests
    except ImportError:
        return []
    qmap = {
        "partner": f"사주 일간 {day_stem} 배우자 오행 특징 성격",
        "marriage": f"사주 연애 결혼 세운 시기 용신 재성 관성",
        "wealth": f"사주 재물운 용신 세운 투자 시기 식상생재",
        "move": f"사주 이사택일 세운 방위 용신",
        "estate": f"사주 부동산 매매 세운 방위 풍수",
        "career": f"사주 이직 승진 세운 관성 인성",
        "health": f"사주 건강 조후 유의 세운 기신",
    }
    q = qmap.get(topic, f"사주 {day_stem}일간 세운 해석 용신")
    try:
        r = requests.get(
            "https://duckduckgo.com/html/",
            params={"q": q},
            timeout=3.0,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) SajuML/1.3"},
        )
        if r.status_code != 200:
            return []
        texts = re.findall(r'class="result__snippet"[^>]*>(.*?)</', r.text, re.S)
        out = []
        ban = [
            "무료", "카톡", "클릭", "이벤트", "할인", "상담받기", "텔레그램", "단톡",
            "만세력을 펼쳐", "http", "로그인", "회원가입", "오늘만",
        ]
        for t in texts[:12]:
            t = re.sub(r"<[^>]+>", "", t)
            t = re.sub(r"\s+", " ", t).strip()
            # 문장 완결·최소 길이
            if len(t) < 40:
                continue
            if any(b in t for b in ban):
                continue
            # 동문서답 조각 제거
            if t.count(" ") < 5:
                continue
            if not t.endswith(("다", "요", "음", "임", ".", "다.", "요.")):
                # 중간 잘린 스니펫은 마침표 있는 앞문장만
                if "。" in t:
                    t = t.split("。")[0] + "。"
                elif ". " in t:
                    t = t.split(". ")[0] + "."
                else:
                    continue
            out.append(t[:220])
            if len(out) >= 4:
                break
        return out
    except Exception:
        return []


def build_teacher_reply(
    question: str,
    sections: List[dict],
    cases: List[dict],
    meta: dict,
    pillars: str,
) -> str:
    topic = detect_topic(question)
    today = date.today()

    day = ""
    parts = (pillars or "").split()
    if len(parts) >= 3 and len(parts[2]) >= 1:
        day = parts[2][0]
    day = day or meta.get("day_stem") or "甲"
    if day in _HANGUL_STEM:
        day = _HANGUL_STEM[day]
    elif len(day) >= 1 and day[0] in _HANGUL_STEM:
        day = _HANGUL_STEM[day[0]]

    strength = ""
    api_yong, api_xi, api_ji = [], [], []
    for sec in sections or []:
        b = sec.get("body") or ""
        title = sec.get("title") or ""
        if "신강" in b:
            strength = "신강"
        elif "신약" in b and not strength:
            strength = "신약"
        # premium_reader / API: **용신 수 · 희신 금 · 기신 목**
        m = re.search(r"용신\s*([목화토금수])\s*·\s*희신\s*([목화토금수])\s*·\s*기신\s*([목화토금수])", b)
        if m:
            api_yong, api_xi, api_ji = [m.group(1)], [m.group(2)], [m.group(3)]
        m2 = re.search(r"\*\*용신\*\*\s*([목화토금수])", b)
        m3 = re.search(r"\*\*희신\*\*\s*([목화토금수])", b)
        m4 = re.search(r"\*\*기신[^\*]*\*\*\s*([목화토금수])", b)
        if m2:
            api_yong = [m2.group(1)]
        if m3:
            api_xi = [m3.group(1)]
        if m4:
            api_ji = [m4.group(1)]
    yong, xi, ji = _yong_xi_ji(day, strength)
    if api_yong:
        yong = api_yong
    if api_xi:
        xi = api_xi
    if api_ji:
        ji = api_ji
    ranked = _rank_years(_ensure_sewoon(meta), yong, xi, ji, topic)
    gender = str(meta.get("gender") or "")

    titles = {
        "partner": "배우자상·만날 사람",
        "marriage": "연애·결혼 시기",
        "wealth": "재물·투자 시기",
        "move": "이사·이주 시기",
        "estate": "부동산 매매·임대",
        "career": "이직·사업 시기",
        "health": "건강 관리 시기",
        "children": "자녀 운",
        "general": "전체 흐름",
    }
    y0 = yong[0] if yong else "토"
    x0 = xi[0] if xi else y0
    j0 = ji[0] if ji else ""

    out: List[str] = []
    out.append(f"**{titles.get(topic, topic)}** · 사주 `{pillars or '-'}` · 일간 **{STEM_KO.get(day, day)}**")
    out.append(f"질문: “{question}”")
    out.append("")
    out.append(
        f"결론부터 말씀드립니다. 이 사주의 실행 기준은 용신 **{y0}** · 희신 **{x0}** · 기신 **{j0 or '-'}** 입니다. "
        "아래 연·월·일과 방위·환경 지시는 이 기준에서 벗어나지 마세요."
    )
    out.append("")

    # ========== 주제별 본문 ==========
    if topic == "partner":
        out.append("시기가 아니라 **어떤 사람과 맞는가**로 단정합니다. (시기는 ‘연애·결혼 시기’로 따로 물으면 날짜가 나옵니다.)")
        out.append("")
        out.extend(_partner_profile(day, yong, gender, pillars))
        out.append("")
        out.extend(PG.partner_guide(y0))
        out.append("")
        out.extend(PG.mulsang_topic_note("partner", y0))
        good = [r for r in ranked if r["label"] == "유리"]
        if good:
            out.append("")
            out.append("### 만남이 붙기 쉬운 해")
            out.append(
                ", ".join(f"{r['year']}({r['ganzhi']})" for r in sorted(good, key=lambda x: x["year"])[:5])
            )

    elif topic == "estate":
        out.append(
            "부동산은 ‘무조건 사라/팔아라’가 아닙니다. "
            "**계약 시기·방위·층수·유형·산/수·개발 단계·매수/임대·대출·명의**를 조건부로 정리합니다. "
            "실제 결정은 등기·계약·세무·시장이 우선입니다."
        )
        out.append("")
        out.extend(_timing_block("wealth", ranked, yong, xi, ji, today, "계약·잔금·이전등기"))
        out.append("")
        out.extend(PG.estate_guide(y0, x0, j0))
        out.append("")
        out.extend(PG.mulsang_topic_note("estate", y0))

    elif topic == "move":
        out.append(
            "이사·입주는 **언제 옮길지**와 **어느 방향·어떤 집으로 옮길지**를 같이 정해야 합니다. "
            "날짜만 좋고 방향이 틀리면 효과가 반감됩니다."
        )
        out.append("")
        out.extend(_timing_block("move", ranked, yong, xi, ji, today, "이사·입주·잔금"))
        out.append("")
        out.extend(PG.move_guide(y0, x0, j0))
        out.append("")
        out.extend(PG.mulsang_topic_note("move", y0))

    elif topic == "wealth":
        out.append(
            "재물은 **들어오는 창을 여는 해**와 **지키만 하는 해**를 나눕니다. "
            "대박을 예언하지 않습니다. 수입 창구와 집행 시점을 지정합니다."
        )
        out.append("")
        out.extend(_timing_block("wealth", ranked, yong, xi, ji, today, "매출·투자 집행"))
        out.append("")
        out.extend(PG.wealth_guide(y0, x0, j0))
        out.append("")
        out.extend(PG.mulsang_topic_note("wealth", y0))
        ms = _pick_lines(_find_section(sections, "물상"), ["재물", "돈", "사업"], 5)
        if ms:
            out.append("")
            out.append("### 이 사주의 돈 버는 방식")
            out.append(ms)

    elif topic == "marriage":
        out.append(
            "연애·결혼은 **만남이 붙는 해**와 **서류·예식으로 묶는 해**를 나눕니다. "
            "한 해에 다 끝내려 하지 마세요."
        )
        out.append("")
        out.extend(_timing_block("marriage", ranked, yong, xi, ji, today, "연애·혼인 진도"))
        out.append("")
        out.extend(PG.marriage_guide(y0, gender))
        out.append("")
        out.extend(PG.mulsang_topic_note("marriage", y0))
        ms = _pick_lines(_find_section(sections, "물상"), ["관계", "배우자", "연애", "가정"], 5)
        if ms:
            out.append("")
            out.append("### 관계 물상")
            out.append(ms)

    elif topic == "career":
        out.append(
            "이직·승진·사업 공개는 **관성·인성·식상이 용신을 돕는 세운**에 모읍니다. "
            "감으로 사표를 쓰지 마세요."
        )
        out.append("")
        out.extend(_timing_block("career", ranked, yong, xi, ji, today, "이직·계약·공개"))
        out.append("")
        out.extend(PG.career_guide(y0))
        out.append("")
        out.extend(PG.mulsang_topic_note("career", y0))

    elif topic == "health":
        out.append(
            "건강은 **의학적 진단이 아닙니다.** 오행·강약·조후·세운을 생활 리듬 점검 상징으로만 봅니다. "
            "증상이 있으면 사주와 무관하게 **병원 진료가 우선**입니다. "
            "주의 해·월에는 큰 시술·과로를 넣지 마세요."
        )
        out.append("")
        out.extend(_timing_block("health", ranked, yong, xi, ji, today, "회복·검진"))
        out.append("")
        out.extend(PG.health_guide(y0, j0))
        out.append("")
        out.extend(PG.mulsang_topic_note("health", y0))
        johu = _find_section(sections, "조후")
        if johu:
            out.append("")
            out.append("### 조후")
            out.append("\n".join(johu.splitlines()))

    elif topic == "children":
        out.append("자녀·임신 이슈는 용신과 식상·인성 흐름이 받는 해에 계획을 모읍니다.")
        out.append("")
        out.extend(_timing_block("general", ranked, yong, xi, ji, today, "계획·검진"))
        out.append("")
        out.extend(PG.general_guide(y0))

    else:
        out.append(
            "질문이 넓어 **전체 흐름**으로 정리합니다. "
            "재물·연애·이사·직업·건강 중 하나로 다시 주시면 날짜와 방위까지 더 쪼갭니다."
        )
        out.append("")
        out.extend(_timing_block("general", ranked, yong, xi, ji, today, "중요 결정"))
        out.append("")
        out.extend(PG.general_guide(y0))

    # 심화 Q&A (연애·결혼·직장·취업·금전 상담자가 묻는 세부 문항)
    good_months = []
    try:
        focus_years = sorted({r["year"] for r in ranked if date.today().year <= r["year"] <= date.today().year + 2})[:3]
        for y in focus_years:
            for m in _rank_months(y, yong, xi, ji, topic):
                if m.get("label") == "유리":
                    good_months.append(m["month"])
        good_months = sorted(set(good_months))[:6]
    except Exception:
        good_months = []
    byear = None
    try:
        byear = int(meta.get("birth_year") or 0) or None
    except Exception:
        byear = None
    depth = build_depth_section(
        topic, question, y0, x0, j0, gender, day, ranked, byear, good_months,
        dayun=meta.get("dayun") if isinstance(meta, dict) else None,
    )
    if depth:
        out.append("")
        out.extend(depth)

    # 사례 (주제 필터)

    case_txt = format_cases_ko(cases, topic, max_n=5)
    if case_txt:
        out.append("")
        out.append(case_txt)

    # 이 명식에 묶인 공개 명리 통변 + (선택) 검색 보강 — 길이 제한 없음
    theory = _public_theory(topic, day, yong, xi, ji, ranked=ranked, pillars=pillars, gender=gender)
    snippets = _web_snippets(topic, pillars, day)
    out.append("")
    out.append("### 공개 명리 참고 (이 사주 적용)")
    out.append("아래 문장은 **이 명식의 용신·세운 점수**에 맞춰 쓴 공개 자평 통변입니다. 위쪽 **추천 연·월·일 표**가 실행 기준이고, 여기는 해석 근거입니다.")
    for t in theory:
        out.append(f"- {t}")
    if snippets:
        out.append("")
        out.append("**공개 자료 보강 (검색)**")
        for s in snippets:
            out.append(f"- {s}")

    out.append("")
    out.append(
        f"— 이번 답 유형 **{titles.get(topic)}** 전용입니다. "
        "다른 주제는 질문을 바꿔 주시면 연·월·일·상을 다시 계산합니다."
    )
    return "\n".join(out)
