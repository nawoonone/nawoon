# -*- coding: utf-8 -*-
"""
판매 수준 사주 상담 엔진
- Saju API interpret(십신·지장간·합충형해·용신·대운·신살·연운·요약) 전량 활용
- 자평·억부·조후·물상 통변 문장으로 재구성
- ‘해보세요’ 금지, 판단·시기·행동 단정형
"""
from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional, Tuple
from saju_ml import practical_guide as PG


EL_KO = {"wood": "목", "fire": "화", "earth": "토", "metal": "금", "water": "수",
         "목": "목", "화": "화", "토": "토", "금": "금", "수": "수"}


def _ko_el(x: Any) -> str:
    if x is None:
        return ""
    s = str(x).strip()
    return EL_KO.get(s, s)


def _pick_api(meta: dict, data: dict) -> dict:
    """meta/row/session 어디에 있든 API payload 회수."""
    for src in (
        meta.get("api_payload"),
        (meta.get("row") or {}).get("_api_payload") if isinstance(meta.get("row"), dict) else None,
        data.get("api_payload") if isinstance(data, dict) else None,
    ):
        if isinstance(src, dict) and src:
            return src
    try:
        from saju_ml.saju_api_client import LAST_PAYLOAD
        if isinstance(LAST_PAYLOAD, dict) and LAST_PAYLOAD:
            return LAST_PAYLOAD
    except Exception:
        pass
    return {}


def _yong_from_api(api: dict) -> Dict[str, Any]:
    y = api.get("yongshin") or api.get("yongsin") or {}
    if not y and isinstance(api.get("interpret"), dict):
        y = api["interpret"].get("yongshin") or api["interpret"].get("yongsin") or {}
    if not isinstance(y, dict):
        return {}
    return {
        "강약": y.get("일간강약") or y.get("strength_label") or "",
        "점수": y.get("강약점수") or {},
        "용신": _ko_el(y.get("용신") or y.get("useful_element_label") or y.get("useful_element")),
        "희신": _ko_el(y.get("희신") or y.get("favored_element_label") or y.get("favored_element")),
        "기신": _ko_el(y.get("기신") or y.get("avoid_element_label") or y.get("avoid_element")),
        "설명": y.get("설명") or y.get("summary") or "",
        "오행관계": y.get("오행관계") or {},
    }


def _pillars_line(api: dict) -> str:
    p = api.get("pillars") or {}
    if isinstance(p, dict) and p.get("summary"):
        return str(p.get("summary"))
    if isinstance(p, dict) and p.get("summary_한자"):
        return str(p.get("summary_한자"))
    # list form
    if isinstance(p, list):
        parts = []
        for it in p:
            if isinstance(it, dict):
                parts.append(str(it.get("ganzhi") or it.get("간지") or ""))
        return " ".join(x for x in parts if x)
    # year/month style from calculate
    if isinstance(p, dict) and "year" in p:
        def gz(k):
            n = p.get(k) or {}
            return f"{n.get('stem_hanja') or n.get('stem') or ''}{n.get('branch_hanja') or n.get('branch') or ''}"
        return f"{gz('year')} {gz('month')} {gz('day')} {gz('hour')}"
    return ""


def _ten_gods_table(api: dict) -> str:
    tg = api.get("ten_gods") or []
    if not tg:
        return ""
    lines = ["| 위치 | 천간 십신 | 지지 십신 |", "|---|---|---|"]
    for it in tg:
        if not isinstance(it, dict):
            continue
        pos = it.get("위치") or it.get("position") or ""
        st = (it.get("천간") or {})
        br = (it.get("지지") or {})
        st_s = f"{st.get('글자','')}({st.get('십신','')})" if isinstance(st, dict) else ""
        br_s = f"{br.get('글자','')}({br.get('십신','')})" if isinstance(br, dict) else ""
        lines.append(f"| {pos} | {st_s} | {br_s} |")
    return "\n".join(lines)


def _life_stages_line(api: dict) -> str:
    ls = api.get("life_stages") or []
    parts = []
    for it in ls:
        if isinstance(it, dict):
            parts.append(f"{it.get('위치','')}:{it.get('운성','')}")
    return " · ".join(parts)


def _interactions_text(api: dict) -> str:
    inter = api.get("interactions") or {}
    if not isinstance(inter, dict):
        return ""
    labels = {
        "천간합": "천간합", "천간충": "천간충",
        "지지육합": "육합", "지지삼합": "삼합/반합", "지지방합": "방합",
        "지지충": "충", "지지형": "형", "지지파": "파", "지지해": "해",
    }
    lines = []
    for k, title in labels.items():
        arr = inter.get(k) or []
        if not arr:
            continue
        bits = []
        for a in arr:
            if isinstance(a, dict):
                bits.append(a.get("description") or str(a.get("pair") or a.get("branches") or a))
            else:
                bits.append(str(a))
        lines.append(f"- **{title}:** {', '.join(bits)}")
    return "\n".join(lines) if lines else "- 뚜렷한 합·충·형·해 기록이 API 상에 약합니다."


def _hidden_text(api: dict) -> str:
    hs = api.get("hidden_stems") or []
    lines = []
    for it in hs:
        if not isinstance(it, dict):
            continue
        pos = it.get("위치") or ""
        br = it.get("지지") or ""
        parts = []
        for g in it.get("지장간") or []:
            if isinstance(g, dict):
                parts.append(f"{g.get('천간')}({g.get('십신')}/{g.get('유형')})")
        if parts:
            lines.append(f"- **{pos} {br}:** " + " · ".join(parts))
    return "\n".join(lines)


def _daeun_list(api: dict) -> List[dict]:
    du = api.get("daeun") or {}
    pillars = []
    if isinstance(du, dict):
        pillars = du.get("pillars") or du.get("entries") or []
        direction = du.get("direction") or ""
        start_age = du.get("startAge") or du.get("start_age")
    elif isinstance(du, list):
        pillars = du
        direction = ""
        start_age = None
    else:
        return []
    out = []
    for e in pillars:
        if not isinstance(e, dict):
            continue
        out.append({
            "ganzhi": e.get("간지") or e.get("ganzhi") or "",
            "hanja": e.get("한자") or "",
            "start_age": e.get("startAge") or e.get("start_age"),
            "end_age": e.get("endAge") or e.get("end_age"),
            "start_year": e.get("startYear") or e.get("start_year"),
            "stem_god": e.get("십신_천간") or "",
            "branch_god": e.get("십신_지지") or "",
            "stage": e.get("운성") or "",
            "direction": direction,
        })
    return out


def _current_daeun(daeun: List[dict], birth_year: Optional[int]) -> Optional[dict]:
    if not daeun:
        return None
    today = date.today()
    age = None
    if birth_year:
        try:
            age = today.year - int(birth_year)
        except Exception:
            age = None
    if age is None:
        return daeun[0]
    for d in daeun:
        try:
            a0 = int(d.get("start_age") or 0)
            a1 = int(d.get("end_age") or a0 + 9)
        except Exception:
            continue
        if a0 <= age <= a1:
            return d
    return daeun[0]


def _year_fortune(api: dict) -> str:
    yf = api.get("year_fortune") or api.get("sewoon") or []
    if isinstance(yf, dict):
        yf = yf.get("years") or yf.get("list") or []
    if not isinstance(yf, list):
        return ""
    lines = []
    for it in yf[:8]:
        if not isinstance(it, dict):
            continue
        y = it.get("year") or it.get("연") or ""
        gz = it.get("ganzhi") or it.get("간지") or ""
        note = it.get("summary") or it.get("설명") or it.get("note") or ""
        score = it.get("score") or it.get("점수")
        extra = f" · {note}" if note else ""
        sc = f" (점수 {score})" if score is not None else ""
        lines.append(f"- {y} {gz}{sc}{extra}")
    return "\n".join(lines)


def _shinsal(api: dict) -> str:
    ss = api.get("shinsal") or api.get("sinsal") or []
    if isinstance(ss, dict):
        parts = [f"{k}:{v}" for k, v in ss.items()]
        return ", ".join(parts)
    if isinstance(ss, list):
        bits = []
        for it in ss:
            if isinstance(it, dict):
                bits.append(str(it.get("name") or it.get("신살") or it))
            else:
                bits.append(str(it))
        return ", ".join(bits)
    return str(ss) if ss else ""


def _topic(q: str) -> str:
    q = q or ""
    rules = [
        ("marriage", ["결혼", "연애", "배우자", "이혼", "재혼", "이성", "남자", "여자", "만남"]),
        ("wealth", ["재물", "돈", "투자", "자산", "수입", "사업", "매출"]),
        ("career", ["직장", "이직", "승진", "직업", "진로", "취업", "커리어"]),
        ("health", ["건강", "병", "수술", "당뇨", "병원"]),
        ("estate", ["부동산", "매매", "임대", "전세", "분양", "잔금", "아파트"]),
        ("move", ["이사", "이주", "입주"]),
        ("children", ["자녀", "자식", "아이", "임신"]),
        ("partner", ["어떤 사람", "배우자상", "만날 사람", "상대"]),
    ]
    for k, ws in rules:
        if any(w in q for w in ws):
            return k
    return "general"


def _action_block(topic: str, yong: dict, cur: Optional[dict], gender: str) -> List[str]:
    y = yong.get("용신") or "토"
    x = yong.get("희신") or y
    j = yong.get("기신") or ""
    cur_gz = (cur or {}).get("ganzhi") or "-"
    cur_god = f"{(cur or {}).get('stem_god','')}/{(cur or {}).get('branch_god','')}"
    lines = [
        f"단정 기준: 용신 **{y}** · 희신 **{x}** · 기신 **{j or '-'}** · 현재 대운 **{cur_gz}**({cur_god}).",
        "",
    ]
    if topic == "wealth":
        lines += [
            f"**판단:** 수입·투자 집행은 용신 {y} · 희신 {x} 이 세운·월운에 붙는 구간에만 모읍니다.",
            f"**금지:** 기신 {j or '-'} 이 강한 해의 신규 부채·보증·몰빵 투자.",
            f"**현재 대운 {cur_gz}:** 식상·재성이 용신을 도우는 달만 계약·이체로 한정합니다.",
        ]
        lines += PG.wealth_guide(y, x, j)
    elif topic in ("marriage", "partner"):
        lines += [
            f"**판단:** 만남·혼인 진도는 용신 {y} 과 이성 관련 십성이 살아있는 세운에서 엽니다.",
            f"**주의:** 기신 {j or '-'} 세에는 이별·지연·서류 오류를 먼저 점검합니다.",
        ]
        if topic == "partner":
            lines += PG.partner_guide(y)
        else:
            lines += PG.marriage_guide(y, gender)
    elif topic == "career":
        lines += [
            f"**판단:** 이직·승진·공개는 관성·인성·식상이 용신 {y} 을 돕는 해에 모읍니다.",
            f"**주의 해:** 기신 {j or '-'} 위주 세운에는 대형 이직 대신 내실.",
        ]
        lines += PG.career_guide(y)
    elif topic == "health":
        lines += [
            f"**판단:** 기신 {j or '-'} 세운·월운에 과로·시술을 넣지 마세요.",
            f"**회복:** 용신 {y} · 희신 {x} 달에 검진·재활.",
        ]
        lines += PG.health_guide(y, j)
    elif topic == "estate":
        lines += [
            f"**판단:** 부동산 계약·잔금은 용신 {y} 세운·월운·추천 일진에 모읍니다.",
        ]
        lines += PG.estate_guide(y, x, j)
        lines += PG.mulsang_topic_note("estate", y)
    elif topic == "move":
        lines += [
            f"**판단:** 잔금·전입·도장은 용신 {y} 세운·월운에 모읍니다.",
        ]
        lines += PG.move_guide(y, x, j)
        lines += PG.mulsang_topic_note("move", y)
    else:
        lines += [
            f"**총평:** 용신 {y} 해에 확장, 기신 {j or '-'} 해에 정리·수비.",
            f"**현재 대운 {cur_gz}:** 이 10년 주제로 직장·관계·투자 우선순위를 재정렬하세요.",
        ]
        lines += PG.general_guide(y)
    lines += [
        "",
        "실행 원칙: **추천 연 → 추천 월 → 추천 일** 순으로만 날짜를 고르고, 같은 결정을 주의 해에 반복하지 마세요.",
    ]
    return lines



def build_premium_consultation(
    feats: dict,
    row: dict,
    meta: dict,
    cases: List[dict],
    question: str,
    api_payload: Optional[dict] = None,
) -> Dict[str, Any]:
    api = api_payload or _pick_api(meta, {})
    # interpret 중첩 펼치기
    if isinstance(api.get("interpret"), dict):
        merged = dict(api)
        for k, v in api["interpret"].items():
            if k not in merged or merged.get(k) in (None, {}, []):
                merged[k] = v
        api = merged

    yong = _yong_from_api(api)
    # local fallback
    if not yong.get("용신"):
        yong = {
            "강약": str(feats.get("강약") or ""),
            "용신": "",
            "희신": "",
            "기신": "",
            "설명": "",
            "점수": {},
            "오행관계": {},
        }

    birth_year = meta.get("birth_year") or row.get("birth_year")
    try:
        birth_year = int(birth_year) if birth_year else None
    except Exception:
        birth_year = None

    daeun = _daeun_list(api)
    if not daeun:
        daeun = list(meta.get("dayun") or [])
    cur = _current_daeun(daeun, birth_year)
    gender = str(meta.get("gender") or row.get("gender") or "")
    topic = _topic(question)
    pillars = _pillars_line(api) or meta.get("pillars") or ""

    sections: List[Dict[str, str]] = []

    # 1. 총평
    body = []
    body.append(f"**명식** `{pillars or '-'}`")
    body.append(
        f"**일간 강약** {yong.get('강약') or feats.get('강약') or '-'} "
        f"{('· 점수 ' + str(yong.get('점수'))) if yong.get('점수') else ''}"
    )
    if yong.get("설명"):
        body.append(yong["설명"])
    body.append(
        f"**용신 {yong.get('용신') or '-'} · 희신 {yong.get('희신') or '-'} · 기신 {yong.get('기신') or '-'}**"
    )
    rel = yong.get("오행관계") or {}
    if rel:
        body.append(
            "십성 오행: " + " · ".join(f"{k}→{_ko_el(v)}" for k, v in rel.items())
        )
    summ = api.get("summary")
    if isinstance(summ, str) and summ.strip():
        body.append("")
        body.append(summ.strip())
    elif isinstance(summ, dict) and summ.get("text"):
        body.append(str(summ.get("text")))
    sections.append({"title": "1. 총평 · 용신 진단", "body": "\n".join(body)})

    # 2. 십신·운성·지장간
    body = []
    tg = _ten_gods_table(api)
    if tg:
        body.append("**십신 배치**")
        body.append(tg)
    ls = _life_stages_line(api)
    if ls:
        body.append("")
        body.append(f"**12운성:** {ls}")
    ht = _hidden_text(api)
    if ht:
        body.append("")
        body.append("**지장간**")
        body.append(ht)
    if not body:
        body.append("API 십신·지장간 상세가 없어 로컬 명식 기준으로 이어갑니다.")
    sections.append({"title": "2. 십신 · 12운성 · 지장간", "body": "\n".join(body)})

    # 3. 합충형해
    sections.append({
        "title": "3. 합·충·형·해 (관계 동세)",
        "body": _interactions_text(api),
    })

    # 4. 대운
    body = []
    if daeun:
        dire = (daeun[0].get("direction") if daeun else "") or meta.get("dayun_direction") or ""
        body.append(f"**대운 방향:** {dire or '-'}")
        if cur:
            body.append(
                f"**현재 대운:** {cur.get('ganzhi')} "
                f"({cur.get('start_age')}~{cur.get('end_age')}세, "
                f"{cur.get('start_year') or '-'}~) · "
                f"십신 {cur.get('stem_god','')}/{cur.get('branch_god','')} · 운성 {cur.get('stage','')}"
            )
        body.append("")
        body.append("| 간지 | 나이 | 시작년 | 천간십신 | 지지십신 | 운성 |")
        body.append("|---|---|---|---|---|---|")
        for d in daeun[:8]:
            body.append(
                f"| {d.get('ganzhi','')} | {d.get('start_age','')}~{d.get('end_age','')} | "
                f"{d.get('start_year') or '-'} | {d.get('stem_god','')} | {d.get('branch_god','')} | {d.get('stage','')} |"
            )
        body.append("")
        body.append(
            "대운은 **10년 주제**입니다. 현재 대운 십신이 재·관·인 중 무엇이 강한지에 따라 "
            "직장·관계·투자 우선순위가 갈립니다."
        )
    else:
        body.append("대운 데이터가 없습니다. 성별·출생시간을 확인해 다시 계산하세요.")
    sections.append({"title": "4. 대운 흐름", "body": "\n".join(body)})

    # 5. 세운·신살
    body = []
    yf = _year_fortune(api)
    if yf:
        body.append("**연운(API)**")
        body.append(yf)
    else:
        sewoon = meta.get("sewoon") or []
        if sewoon:
            body.append("**세운(로컬)**")
            for s in sewoon[:8]:
                if isinstance(s, dict):
                    mark = " ★" if s.get("current") else ""
                    body.append(f"- {s.get('year')} {s.get('ganzhi')}{mark}")
    ss = _shinsal(api)
    if ss:
        body.append("")
        body.append(f"**신살:** {ss}")
    if not body:
        body.append("세운·신살 상세는 로컬 보강 탭의 연·월·일 점수를 참고하세요.")
    sections.append({"title": "5. 세운 · 신살", "body": "\n".join(body)})

    # 6. 실전 결론
    body = _action_block(topic, yong, cur, gender)
    if question:
        body.insert(0, f"**질문:** {question}")
        body.insert(1, "")
    sections.append({"title": "6. 상담 결론 · 실전 지시", "body": "\n".join(body)})

    # 7. 사례
    case_lines = []
    for i, c in enumerate((cases or [])[:3]):
        if not isinstance(c, dict):
            continue
        sim = c.get("similarity")
        sim_s = f"{float(sim):.0%}" if sim is not None else "-"
        case_lines.append(
            f"**사례 {i+1}** 유사도 {sim_s} · `{c.get('pillars_text') or c.get('pillars') or '-'}`"
        )
        life = c.get("life_events") or c.get("events") or c.get("life") or []
        if isinstance(life, list):
            for ev in life[:4]:
                if isinstance(ev, dict):
                    case_lines.append(
                        f"- {ev.get('year') or ''} {ev.get('title') or ev.get('event') or ev}"
                    )
                else:
                    case_lines.append(f"- {ev}")
        elif isinstance(life, str) and life.strip():
            case_lines.append(life.strip()[:300])
    if not case_lines:
        case_lines = ["유사 사례 DB가 비어 있거나 매칭 점수가 낮습니다. 명식·대운 결론을 우선하세요."]
    sections.append({"title": "7. 유사 실전 사례 교차검증", "body": "\n".join(case_lines)})

    return {
        "sections": sections,
        "topic": topic,
        "yongsin": yong,
        "current_dayun": cur,
        "engine": "premium+saju-api" if api else "premium-local",
    }
