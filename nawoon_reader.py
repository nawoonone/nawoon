# -*- coding: utf-8 -*-
"""
나운명리 스타일 실전 상담 엔진 (구조화 풀이)
- 명식 진단 → 신강약 → 격국/용희 → 대운·세운 결론 → 주제별 실전 지시
- celebrity/contest 유사 사례 생애 기록을 근거로 교차 검증
"""
from __future__ import annotations
from saju_ml.life_ko import format_life_markdown

from datetime import date
from typing import Any, Dict, List, Optional


ELEMENT = {
    "甲": "목", "乙": "목", "丙": "화", "丁": "화", "戊": "토", "己": "토",
    "庚": "금", "辛": "금", "壬": "수", "癸": "수",
    "子": "수", "丑": "토", "寅": "목", "卯": "목", "辰": "토", "巳": "화",
    "午": "화", "未": "토", "申": "금", "酉": "금", "戌": "토", "亥": "수",
}
# 생극
SHENG = {"목": "화", "화": "토", "토": "금", "금": "수", "수": "목"}  # 내가 생하는 것
KE = {"목": "토", "토": "수", "수": "화", "화": "금", "금": "목"}  # 내가 극하는 것
SHENG_ME = {v: k for k, v in SHENG.items()}  # 나를 생하는 것
KE_ME = {v: k for k, v in KE.items()}  # 나를 극하는 것

TOPIC_KEYS = {
    "marriage": ["결혼", "연애", "배우자", "이혼", "재혼", "이성"],
    "wealth": ["재물", "돈", "투자", "자산", "수입", "사업"],
    "career": ["직장", "이직", "승진", "직업", "진로", "취업", "커리어"],
    "health": ["건강", "병", "수술", "당뇨", "병원"],
    "children": ["자녀", "자식", "아이", "임신"],
}


def _topic(q: str) -> str:
    q = q or ""
    for k, words in TOPIC_KEYS.items():
        if any(w in q for w in words):
            return k
    return "general"


def _el_counts(feats: dict) -> Dict[str, int]:
    return {e: int(feats.get(e, 0) or 0) for e in ["목", "화", "토", "금", "수"]}


def _active_shishen(feats: dict) -> List[str]:
    out = []
    for k in ["비견", "겁재", "식신", "상관", "편재", "정재", "편관", "정관", "편인", "정인"]:
        if int(feats.get(k, 0) or 0) >= 1:
            out.append(k)
    return out


def _yongsin_hint(day_el: str, strength: str, counts: Dict[str, int]) -> Dict[str, List[str]]:
    """간단 용희기한 (신강/신약 기준 실무 규칙)."""
    if strength == "신약":
        yong = [SHENG_ME.get(day_el, "토"), day_el]  # 인성, 비겁
        xi = [SHENG.get(day_el, "화")]  # 식상은 조심, 희신은 인비 위주
        ji = [KE_ME.get(day_el, "금"), KE.get(day_el, "토")]  # 관살·재성 과다 주의
    else:
        yong = [SHENG.get(day_el, "화"), KE.get(day_el, "토")]  # 식상·재
        xi = [KE_ME.get(day_el, "금")]  # 관으로 조절
        ji = [day_el, SHENG_ME.get(day_el, "토")]  # 비겁·인 과다
    # 부족 오행 보정
    weak = [e for e, n in counts.items() if n == 0]
    for e in weak:
        if e not in yong and e not in xi:
            xi.append(e)
    return {
        "용신": yong[:2],
        "희신": xi[:2],
        "기신": ji[:2],
    }


def _geuk_text(day: str, month_br: str, sh: List[str], strength: str) -> str:
    """격국·기질 서술 (단정형)."""
    parts = []
    if "정관" in sh or "편관" in sh:
        parts.append("관살이 보여 평가·책임·조직 논점이 인생 주제의 축이 됩니다")
    if "정재" in sh or "편재" in sh:
        parts.append("재성이 있어 현금흐름·기회 포착이 의사결정의 중심이 됩니다")
    if "식신" in sh or "상관" in sh:
        parts.append("식상이 있어 기술·표현·실행으로 판이 갈립니다")
    if "정인" in sh or "편인" in sh:
        parts.append("인성이 있어 자격·문서·뒷받침이 힘을 만듭니다")
    if "비견" in sh or "겁재" in sh:
        parts.append("비겁이 있어 독립·경쟁·지분 문제가 반복됩니다")
    if not parts:
        parts.append("특정 십신이 치우치지 않아 대운 변화가 국면 전환의 열쇠입니다")
    head = f"일간 {day}, 월지 {month_br}, {strength} 판정."
    return head + " " + " ".join(parts) + "."


def _current_dayun(dayun: List[dict], birth_year: Any) -> Optional[dict]:
    if not dayun:
        return None
    try:
        age = date.today().year - int(birth_year)
    except Exception:
        return dayun[0]
    for d in dayun:
        try:
            if int(d.get("start_age", 0)) <= age <= int(d.get("end_age", 999)):
                return d
        except Exception:
            continue
    return dayun[0]


def _case_life_block(cases: List[dict], topic: str) -> List[str]:
    life_cases = [c for c in cases if c.get("life")]
    if not life_cases:
        return [
            "생애 기록이 붙은 유사 사례가 아직 부족합니다. "
            "대운·세운 이야기로만 정리합니다."
        ]
    lines = [
        "명식이 비슷한 분들에게서 보였던 **한글 요약** 사건입니다. "
        "연도를 그대로 옮기지 말고, 패턴만 참고하세요."
    ]
    for i, c in enumerate(life_cases[:3], 1):
        block = format_life_markdown(
            c.get("life") or {},
            name=c.get("name") or f"사례{i}",
            similarity=float(c.get("similarity") or 0),
        )
        if block:
            lines.append(block)
    return lines



def _action_for_topic(topic: str, gender: str, yong: Dict[str, List[str]], cur: Optional[dict], strength: str) -> List[str]:
    g = gender or ""
    cur_gz = (cur or {}).get("ganzhi", "현재대운")
    lines = []
    if topic == "marriage":
        key = "관성" if g == "여" else "재성"
        lines += [
            f"**주제: 연애·결혼** — 여명은 관, 남명은 재가 혼인 창의 핵심입니다. (요청 성별: {g or '미상'})",
            f"지금 대운 {cur_gz} 에서는 용신 {','.join(yong['용신'])} 이 살아나는 **세운**에 교제 공식화·혼인 논의를 모으세요.",
            "실전: 소개·교제는 하되, 주소·재산·가족 합의 문서는 충·형 해를 피해 서명하세요.",
            "재혼·복합가족 이슈가 있으면 지분·양육 합의를 혼인 전 문서로 고정하는 것이 이 명식 타입의 리스크 관리입니다.",
        ]
    elif topic == "wealth":
        lines += [
            "**주제: 재물·사업** — 재성·식상이 동시에 움직이는 해가 매출·자산 이벤트 창입니다.",
            f"용신 {','.join(yong['용신'])} 방향의 업종·자산만 확대하고, 기신 {','.join(yong['기신'])} 방향 레버리지는 축소하세요.",
            "실전: ‘한 방 투자’보다 **수입 창구 추가 → 고정비 하향 → 그 다음 투자** 순서를 지키세요.",
            f"{strength} 명식은 현금 버퍼 없이 확장하면 한 번에 무너지는 패턴이 사례에서 반복됩니다.",
        ]
    elif topic == "career":
        lines += [
            "**주제: 직업·이직·승진** — 관·인 또는 식상 트리거 해에 직함·사업자 변화가 붙습니다.",
            f"현재 대운 {cur_gz}: 조직형(관) vs 전문·실행형(식상) 중 어디에 점수를 줄지 하나만 고르세요.",
            "실전: 이직 서류·사업자 등록·계약 갱신은 세운 트리거 연도에 맞추고, 그 전 해에는 포트폴리오만 쌓으세요.",
        ]
    elif topic == "health":
        lines += [
            "**주제: 건강** — 충·형·기신 과다 해에 과로·수술·대사 이슈가 사례에서 겹칩니다.",
            "실전: 해당 세운에는 검진·수면·혈당/혈압 기록을 분기별로 남기세요.",
            "이동·야근·무리한 운동 스케줄을 먼저 줄이는 것이 약보다 앞선 대응입니다.",
        ]
    elif topic == "children":
        lines += [
            "**주제: 자녀·육친** — 식상·인성 트리거와 배우자 궁 변화가 겹치는 해를 봅니다.",
            "실전: 양육·교육비·거주지 결정은 재물 창과 같은 해에 묶지 말고 한 분기 간격을 두세요.",
        ]
    else:
        lines += [
            "**주제: 종합 운영** — 올해는 ‘모든 것’이 아니라 **직업 한 줄 + 관계 한 줄 + 건강 한 줄**만 바꾸세요.",
            f"용신 {','.join(yong['용신'])} 을 일정에 배치하고, 기신 {','.join(yong['기신'])} 이 강한 달에는 신규 계약을 미루세요.",
        ]
    return lines


def build_consultation(
    feats: dict,
    row: dict,
    meta: dict,
    cases: List[dict],
    question: str,
) -> Dict[str, Any]:
    """상담 결과 섹션 리스트 반환."""
    dm = feats.get("일간") or row.get("day_stem") or "?"
    day_el = feats.get("일간_오행") or ELEMENT.get(dm, "?")
    strength = str(feats.get("강약") or "중화")
    season = str(feats.get("계절") or "?")
    month_br = str(feats.get("월지") or row.get("month_branch") or "?")
    gender = meta.get("gender") or row.get("gender") or ""
    dayun = meta.get("dayun") or []
    counts = _el_counts(feats)
    sh = _active_shishen(feats)
    yong = _yongsin_hint(day_el, strength, counts)
    cur = _current_dayun(dayun, meta.get("birth_year") or row.get("birth_year"))
    topic = _topic(question)

    sections: List[Dict[str, str]] = []

    # 1. 진단
    body = []
    body.append(f"**일간** {dm}({day_el}) · **월지** {month_br} · **계절** {season} · **강약** {strength}")
    body.append(
        f"**오행** 목{counts['목']} 화{counts['화']} 토{counts['토']} 금{counts['금']} 수{counts['수']}"
    )
    body.append(f"**십신** {', '.join(sh) if sh else '특이 편중 약함'}")
    body.append(
        f"**관계** 충{feats.get('충',0)} · 합{feats.get('합',0)} · 형{feats.get('형',0)}"
    )
    body.append(_geuk_text(dm, month_br, sh, strength))
    sections.append({"title": "1. 명식 진단", "body": "\n".join(body)})

    # 2. 용희기한
    body = [
        f"**용신** {', '.join(yong['용신'])} — 이 오행이 살아나는 해·달에 확장·계약을 배치하세요.",
        f"**희신** {', '.join(yong['희신'])} — 용신을 돕는 환경·사람·업종입니다.",
        f"**기신** {', '.join(yong['기신'])} — 이 오행이 강한 해에는 신규 부채·보증·과로를 줄이세요.",
        f"성별 {gender or '미상'} · 대운 방향 {meta.get('dayun_direction') or '-'}.",
    ]
    if cur:
        body.append(
            f"**현재 대운** {cur.get('ganzhi')} "
            f"({cur.get('start_age')}~{cur.get('end_age')}세, "
            f"{cur.get('start_year')}~{cur.get('end_year')}) — "
            "이 구간의 주제로 직장·관계·투자 우선순위를 재정렬하세요."
        )
    sections.append({"title": "2. 용신·희신·기신 / 현재 대운", "body": "\n".join(body)})

    # 3. 주제별 실전 지시
    sections.append({
        "title": "3. 상담 결론 · 실전 지시",
        "body": "\n".join(_action_for_topic(topic, gender, yong, cur, strength)),
    })

    # 4. 사례 교차검증
    sections.append({
        "title": "4. 유사 실전 사례 교차검증",
        "body": "\n".join(_case_life_block(cases, topic)),
    })

    # 5. 질문 에코
    if question:
        sections.append({
            "title": "5. 질문 반영",
            "body": (
                f"질문: **{question}**\n"
                f"위 3·4번을 이 질문의 행동 체크리스트로 사용하세요. "
                f"‘될까 안 될까’가 아니라 **언제 무엇을 할지**로 결정합니다."
            ),
        })

    return {
        "sections": sections,
        "topic": topic,
        "yongsin": yong,
        "current_dayun": cur,
    }
