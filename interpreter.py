# -*- coding: utf-8 -*-
"""
질문별로 다른 답변 + 실전 사례 유사도 근거
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from saju_ml.knowledge_base import (
    FAQ_LIST,
    active_shishen,
    career_profile,
    health_profile,
    love_profile,
    people_profile,
    timing_profile,
    wealth_profile,
)
from saju_ml.case_store import get_case_store


def _topic(question: str) -> str:
    q = (question or "").strip()
    if not q:
        return "life"
    rules = [
        ("wealth_scale", ["규모", "성격이 궁금", "재산 규모", "얼마나", "부자"]),
        ("wealth_how", ["어떤 일", "무엇으로", "벌 수", "경로", "업종", "아이템"]),
        ("wealth_when", ["언제", "시기", "타이밍", "들어올", "프레임"]),
        ("job_change", ["이직", "남을", "퇴사"]),
        ("business", ["사업", "창업", "자영업"]),
        ("promo", ["승진", "연봉 상승"]),
        ("job_fit", ["직업", "진로", "업종", "취업", "직장", "커리어"]),
        ("love", ["연애", "결혼", "배우자"]),
        ("health", ["건강", "병", "체력"]),
        ("people", ["귀인", "인연", "동업"]),
        ("move", ["이사", "주거", "해외"]),
        ("study", ["학업", "시험", "자격"]),
        ("year_luck", ["올해", "금년", "조심"]),
        ("wealth_scale", ["재물", "돈", "수입", "수익"]),
    ]
    for key, kws in rules:
        if any(k in q for k in kws):
            return key
    return "life"


def _rules_topic(matched: List[dict], topic: str) -> List[dict]:
    if not matched:
        return []
    if topic.startswith("wealth") or topic in ("business", "job_fit", "job_change", "promo"):
        keys = ["직업=", "기업", "연예", "스포츠"]
        hit = [r for r in matched if any(k in " ".join(map(str, r.get("consequents", []))) for k in keys)]
        return hit[:4] or matched[:3]
    return matched[:3]


def _fmt_rules(rules: List[dict]) -> str:
    if not rules:
        return "이 질문과 직접 겹치는 학습 규칙이 적습니다."
    lines = []
    for r in rules:
        ants = " + ".join(r.get("antecedents", []))
        cons = " + ".join(r.get("consequents", []))
        conf = float(r.get("confidence", 0)) * 100
        lift = float(r.get("lift", 0))
        lines.append(f"· {ants} → {cons} (신뢰도 {conf:.0f}% · 리프트 {lift:.2f})")
    return "\n".join(lines)


def _fmt_cases(cases: List[dict]) -> str:
    try:
        from saju_ml.chat_teacher import format_cases_ko
        return format_cases_ko(cases, "general", max_n=3)
    except Exception:
        if not cases:
            return "유사 실전 사례가 아직 부족합니다."
        lines = []
        for c in cases[:3]:
            lines.append(f"- {c.get('name') or c.get('id')} 유사도 {c.get('similarity')}")
        return "\n".join(lines)



def interpret(
    feats: dict,
    matched_rules: Optional[List[dict]] = None,
    question: str = "",
    row: Optional[dict] = None,
    **kwargs,
) -> Dict[str, Any]:
    """row / chart 등 추가 키워드는 무시 가능하게 수용 (버전 호환)."""
    matched_rules = matched_rules or []
    row = row or kwargs.get("row")
    topic = _topic(question)
    try:
        cases = get_case_store().search(feats, row=row, top_k=3)
    except TypeError:
        cases = get_case_store().search(feats, top_k=3)

    topic_rules = _rules_topic(matched_rules, topic)

    sections: List[Dict[str, str]] = []

    # 질문별로 본문만 다르게
    if topic == "wealth_scale":
        w = wealth_profile(feats)
        sections.append({
            "title": "재물 규모",
            "body": f"**{w['band']}** 밴드\n{w['band_txt']}",
        })
        if w["leaks"]:
            sections.append({"title": "새는 구멍", "body": "\n".join(f"· {x}" for x in w["leaks"])})
    elif topic == "wealth_how":
        w = wealth_profile(feats)
        sections.append({
            "title": "돈을 만드는 일",
            "body": "\n".join(f"· {p}" for p in w["paths"])
            + "\n\n업종 힌트: " + ", ".join(w["industries"][:5]),
        })
    elif topic == "wealth_when":
        sections.append({
            "title": "시기 프레임",
            "body": "\n".join(f"· {t}" for t in timing_profile(feats)),
        })
    elif topic == "job_fit":
        c = career_profile(feats)
        sections.append({
            "title": "맞는 일",
            "body": "업종: " + ", ".join(c["industries"][:6]) + f"\n형태: {c['org']}",
        })
    elif topic == "job_change":
        c = career_profile(feats)
        sections.append({"title": "이직 vs 잔류", "body": c["change"]})
    elif topic == "business":
        c = career_profile(feats)
        w = wealth_profile(feats)
        sections.append({
            "title": "사업",
            "body": f"{c['business']}\n재물밴드 {w['band']}: {w['band_txt']}",
        })
    elif topic == "promo":
        sh = active_shishen(feats)
        if "정관" in sh or "정인" in sh:
            body = "평가·자격·조직 승진 스토리와 잘 맞습니다."
        elif "편관" in sh:
            body = "실적·압박형 인정. 직함보다 성과 연봉 쪽이 현실적입니다."
        else:
            body = "직함 승진보다 전문 단가·이직 연봉 협상이 잘 맞는 편입니다."
        sections.append({"title": "승진·연봉", "body": body})
    elif topic == "love":
        sections.append({"title": "연애·결혼", "body": "\n".join(f"· {x}" for x in love_profile(feats))})
    elif topic == "health":
        sections.append({"title": "건강", "body": "\n".join(f"· {x}" for x in health_profile(feats))})
    elif topic == "people":
        sections.append({"title": "귀인·인연", "body": "\n".join(f"· {x}" for x in people_profile(feats))})
    elif topic == "move":
        sections.append({
            "title": "이사·활동지",
            "body": f"일간 {feats.get('일간_오행')} · 월지 {feats.get('월지')} 기준으로 산업·기후가 맞는 곳을 우선.\n충 {feats.get('충',0)} → 이동 해에 변동 큼.",
        })
    elif topic == "study":
        sh = active_shishen(feats)
        body = "정인·편인 → 문서·시험형 유리." if ("정인" in sh or "편인" in sh) else "인성 약함 → 실습·프로젝트형 학습이 효율적."
        sections.append({"title": "학업·자격", "body": body})
    elif topic == "year_luck":
        sections.append({
            "title": "올해 포인트",
            "body": "\n".join(f"· {t}" for t in timing_profile(feats)[:3])
            + "\n· 충·겁재 해에는 보증·이직 서류 재점검.",
        })
    else:
        w = wealth_profile(feats)
        c = career_profile(feats)
        sections.append({
            "title": "한 줄 요약",
            "body": (
                f"{feats.get('강약')} {feats.get('일간')}({feats.get('일간_오행')}) · "
                f"재물 {w['band']} · {c['org']}\n"
                f"업종 힌트: {', '.join(c['industries'][:3])}"
            ),
        })

    # 질문 관련 규칙만
    sections.append({"title": "데이터 규칙 (이 질문)", "body": _fmt_rules(topic_rules)})
    # 실전 사례 유사도
    sections.append({"title": "유사 실전 사례", "body": _fmt_cases(cases)})
    sections.append({
        "title": "참고",
        "body": "사례 유사도·통계·사주 특성 조합입니다. 금액·날짜를 확정하지 않습니다.",
    })

    return {
        "topic": topic,
        "sections": sections,
        "cases": cases,
        "faq": FAQ_LIST,
    }
