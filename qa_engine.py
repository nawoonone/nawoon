# -*- coding: utf-8 -*-
"""
상담 QA 데이터셋 연동 — 질문 분류 · 템플릿 답변 · 채팅 연계
data/consultation_qa_ko.json
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
QA_PATH = ROOT / "data" / "consultation_qa_ko.json"

_CACHE: Optional[dict] = None


def load_qa_pack() -> dict:
    global _CACHE
    if _CACHE is not None:
        return _CACHE
    if not QA_PATH.is_file():
        _CACHE = {"qa": [], "global_rules": {}}
        return _CACHE
    try:
        _CACHE = json.loads(QA_PATH.read_text(encoding="utf-8"))
    except Exception:
        _CACHE = {"qa": [], "global_rules": {}}
    return _CACHE


def list_categories() -> List[str]:
    pack = load_qa_pack()
    cats = sorted({(q.get("category") or "기타").strip() for q in pack.get("qa") or []})
    return cats


def list_questions(category: Optional[str] = None) -> List[dict]:
    pack = load_qa_pack()
    out = []
    for q in pack.get("qa") or []:
        if category and (q.get("category") or "") != category:
            continue
        out.append(q)
    return out


def _score_item(text: str, item: dict) -> float:
    t = (text or "").strip().lower()
    if not t:
        return 0.0
    score = 0.0
    main = (item.get("question") or "").lower()
    if main and main in t:
        score += 5.0
    for v in item.get("question_variants") or []:
        vv = (v or "").lower()
        if vv and vv in t:
            score += 3.5
        # token overlap
        for tok in re.findall(r"[가-힣]{2,}", vv):
            if tok in t:
                score += 0.4
    for tok in re.findall(r"[가-힣]{2,}", main):
        if tok in t:
            score += 0.5
    cat = (item.get("category") or "").lower()
    if cat and cat in t:
        score += 1.0
    return score


def match_question(user_text: str, top_k: int = 5) -> List[Tuple[float, dict]]:
    pack = load_qa_pack()
    scored = []
    for item in pack.get("qa") or []:
        s = _score_item(user_text, item)
        if s > 0:
            scored.append((s, item))
    scored.sort(key=lambda x: -x[0])
    return scored[:top_k]


def _level_from_saju(meta: dict, topic_hint: str) -> str:
    """세운 점수 기반 대략적 가능성 — 비단정."""
    sewoon = meta.get("sewoon") or []
    good = sum(1 for s in sewoon if isinstance(s, dict) and s.get("label") == "유리")
    bad = sum(1 for s in sewoon if isinstance(s, dict) and s.get("label") == "주의")
    if good >= 3 and bad <= 1:
        return "중간~높음"
    if bad >= 3 and good <= 1:
        return "낮음~중간"
    return "중간"



def render_sample_with_saju(
    item: dict,
    pillars: str = "",
    meta: Optional[dict] = None,
    slot_answers: Optional[Dict[str, str]] = None,
) -> str:
    """샘플 답변 + 사주 맥락 + (선택) 슬롯 입력 반영."""
    meta = meta or {}
    slot_answers = {k: (v or "").strip() for k, v in (slot_answers or {}).items() if (v or "").strip()}
    rules = load_qa_pack().get("global_rules") or {}
    sample = (item.get("sample_answer") or "").strip()
    level = _level_from_saju(meta, item.get("category") or "")
    # 슬롯 입력에 따라 가능성 미세 조정 (휴리스틱, 비단정)
    adj_note = []
    if slot_answers:
        level, adj_note = _adjust_level_with_slots(level, item, slot_answers)

    lines = [
        f"**질문 유형:** {item.get('category') or '-'} · `{item.get('id') or ''}`",
        f"**표준 질문:** {item.get('question') or ''}",
        "",
        "### 상담 답변",
        sample,
        "",
        "### 사주 맥락 (참고)",
        f"- 등록 명식: `{pillars or '미등록'}`",
        f"- 현재 세운 흐름 가능성 감각: **{level}** (단정 아님, 조건에 따라 달라짐)",
        f"- 의도: {item.get('intent') or '-'}",
    ]

    if slot_answers:
        lines.append("")
        lines.append("### 회원님이 알려주신 내용")
        for k, v in slot_answers.items():
            lines.append(f"- **{k}:** {v}")
        lines.append("")
        lines.append("### 입력 반영 해석")
        lines.extend(_interpret_slots(item, slot_answers, level, adj_note))

    slots = item.get("required_slots") or []
    missing = [s for s in slots if s not in slot_answers]
    if missing:
        lines.append("")
        lines.append("### 더 정확한 답을 위해 알려주시면 좋은 것")
        for s in missing:
            lines.append(f"- {s}")
        lines.append("")
        lines.append("→ 아래 **추가 정보 입력**란에 적어 주시면, 같은 질문에 대해 입력을 반영한 답변을 다시 드립니다.")

    fu = item.get("follow_up_questions") or []
    if fu:
        lines.append("")
        lines.append("### 이어서 물어볼 수 있는 질문")
        for s in fu[:5]:
            lines.append(f"- {s}")

    forbid = item.get("forbidden_claims") or []
    if forbid:
        lines.append("")
        lines.append("### 이 답변에서 하지 않는 것")
        for s in forbid:
            lines.append(f"- {s}")

    formula = rules.get("answer_formula") or []
    if formula:
        lines.append("")
        lines.append("### 답변 구성 (원칙)")
        for i, f in enumerate(formula, 1):
            lines.append(f"{i}. {f}")

    risk = (item.get("risk_level") or "").lower()
    rh = (rules.get("risk_handling") or {})
    cat = item.get("category") or ""
    if risk in ("high", "medium") or any(k in cat for k in ("건강", "소송", "계약", "금전", "투자", "자녀", "임신")):
        lines.append("")
        lines.append("### 안전 안내")
        if "건강" in cat:
            lines.append(f"- {rh.get('health', '증상이 있으면 의료기관 상담을 우선하세요.')}")
        if any(k in cat for k in ("소송", "계약")):
            lines.append(f"- {rh.get('legal', '법률 전문가 상담을 우선하세요.')}")
        if any(k in cat for k in ("금전", "투자", "부채", "사업", "재물")):
            lines.append(f"- {rh.get('finance', '투자 권유·수익 보장이 아닙니다.')}")
        if any(k in cat for k in ("임신", "자녀")):
            lines.append(f"- {rh.get('pregnancy', '임신·성별은 의료 검사를 우선하세요.')}")
        lines.append("- 본 답변은 참고용이며 전문 상담·의료·법률·재무 조언을 대체하지 않습니다.")
    return "\n".join(lines)


def _adjust_level_with_slots(level: str, item: dict, slots: Dict[str, str]) -> Tuple[str, List[str]]:
    notes: List[str] = []
    text_all = " ".join(slots.values())
    up = down = 0
    # 긍정/준비 신호
    for kw in ("안정", "저축", "있다", "있음", "준비", "합의", "자주", "먼저 연락", "긍정적", "여유"):
        if kw in text_all:
            up += 1
    for kw in ("없다", "없음", "부채", "채무", "차단", "읽씹", "미루", "갈등", "파산", "연체", "거절"):
        if kw in text_all:
            down += 1
    if up >= 2 and down == 0:
        level = "중간~높음"
        notes.append("알려주신 내용에 준비·긍정 신호가 있어 가능성 감각을 한 단계 올려 보았습니다. 단정은 아닙니다.")
    elif down >= 2 and up == 0:
        level = "낮음~중간"
        notes.append("부담·제약 신호가 있어 가능성 감각을 보수적으로 두었습니다. 조건이 바뀌면 달라질 수 있습니다.")
    else:
        notes.append("입력하신 조건을 반영했으며, 가능성은 여전히 조건부입니다.")
    return level, notes


def _interpret_slots(item: dict, slots: Dict[str, str], level: str, adj_note: List[str]) -> List[str]:
    lines: List[str] = []
    for n in adj_note:
        lines.append(f"- {n}")
    lines.append(f"- 종합 가능성 감각: **{level}** (보장이 아닙니다.)")
    # 카테고리별 행동
    cat = item.get("category") or ""
    actions = []
    if any(k in cat for k in ("연애", "재회", "고백", "연락", "짝사랑", "궁합", "이별", "결혼")):
        actions = [
            "상대 반응을 2주 단위로만 확인하고, 반복 연락은 줄이세요.",
            "약속·답장·대안 제시 여부를 ‘좋아하는 신호’ 체크리스트로 기록해 보세요.",
        ]
    elif any(k in cat for k in ("취업", "승진", "사업", "시험")):
        actions = [
            "지원·면접·제출 일정을 한곳에 모아 이번 주 할 일 1~2개만 실행하세요.",
            "피드백이 있으면 수정 포인트를 한 줄로 정리한 뒤 다음 전형에 반영하세요.",
        ]
    elif any(k in cat for k in ("금전", "재물", "부채", "투자")) or "소득" in " ".join(slots.keys()):
        actions = [
            "수입·고정지출·부채 이자를 숫자로 한 장에 적고, 저축 비율 목표를 정하세요.",
            "투자 중이라면 종목 추천 없이 ‘비중·손절 규칙’만 점검하세요. 원금 손실 가능성이 있습니다.",
        ]
    elif "건강" in cat:
        actions = [
            "증상이 있으면 사주와 무관하게 의료기관을 우선하세요.",
            "수면·식사·과로 중 하나만 이번 주에 고정해 보세요.",
        ]
    else:
        actions = [
            "지금 통제 가능한 행동 1가지를 이번 주에 실행하세요.",
            "2주 뒤 같은 기준으로 변화를 점검하세요.",
        ]
    lines.append("- **다음 행동:**")
    for a in actions:
        lines.append(f"  - {a}")
    # 슬롯별 한 줄 코멘트
    for k, v in slots.items():
        low = v.lower()
        if any(x in v for x in ("부채", "빚", "연체")):
            lines.append(f"- **{k}** 기준으로는 확장보다 상환·고정비 정리가 우선입니다.")
        elif any(x in v for x in ("저축", "여유", "안정")):
            lines.append(f"- **{k}** 은(는) 준비 자산으로 볼 수 있어, 큰 결정은 ‘여유분 한도’ 안에서만 하세요.")
        elif any(x in v for x in ("없다", "없음", "차단")):
            lines.append(f"- **{k}** 조건이 비어 있거나 불리하면 성급히 밀지 않는 편이 안전합니다.")
        else:
            lines.append(f"- **{k}:** `{v}` — 이 조건을 전제로 위 행동을 적용하세요.")
    lines.append("- 조건이 바뀌면 답이 달라질 수 있으니, 변화가 있으면 다시 알려 주세요.")
    return lines


def parse_slot_blob(blob: str, slots: List[str]) -> Dict[str, str]:
    """자유 서술 또는 '항목: 값' 줄을 슬롯 dict로."""
    blob = (blob or "").strip()
    out: Dict[str, str] = {}
    if not blob:
        return out
    # line based key: value
    for line in blob.splitlines():
        line = line.strip()
        if not line:
            continue
        if ":" in line or "：" in line:
            sep = ":" if ":" in line else "："
            k, v = line.split(sep, 1)
            k, v = k.strip(), v.strip()
            if k and v:
                out[k] = v
                continue
        # match known slot names contained in line
        for s in slots:
            if s in line:
                rest = line.replace(s, "").strip(" :-")
                if rest:
                    out[s] = rest
    # if still empty, put whole blob under first slot / 종합
    if not out:
        if slots:
            out[slots[0]] = blob
        else:
            out["추가 정보"] = blob
    return out


def answer_user_question(
    user_text: str,
    pillars: str = "",
    meta: Optional[dict] = None,
    slot_answers: Optional[Dict[str, str]] = None,
) -> str:
    """채팅 연계: 매칭 최상위 QA + 사주 맥락 + 슬롯 반영."""
    hits = match_question(user_text, top_k=3)
    if not hits or hits[0][0] < 1.0:
        return ""
    score, item = hits[0]
    body = render_sample_with_saju(
        item, pillars=pillars, meta=meta or {}, slot_answers=slot_answers,
    )
    if len(hits) > 1:
        body += "\n\n### 비슷한 질문\n"
        for s, it in hits[1:]:
            body += f"- [{it.get('category')}] {it.get('question')} (관련도 {s:.1f})\n"
    return body


def get_matched_item(user_text: str) -> Optional[dict]:
    hits = match_question(user_text, top_k=1)
    if hits and hits[0][0] >= 1.0:
        return hits[0][1]
    return None
