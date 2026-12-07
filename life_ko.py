# -*- coding: utf-8 -*-
"""생애 이벤트 중·영문 → 한글 요약 (표시 전용)"""
from __future__ import annotations
import re
from typing import Dict, List

_PATTERNS = [
    (r"结婚|成婚|婚礼|married|wedding", "결혼함"),
    (r"离婚|divorce", "이혼함"),
    (r"再婚", "재혼함"),
    (r"恋爱|相识|开始恋爱", "연애를 시작함"),
    (r"儿子|生子|son was born|birth of.*son", "아들이 태어남"),
    (r"女儿|生女|daughter", "딸이 태어남"),
    (r"出生|诞生|was born", "가족이 태어남"),
    (r"发行|发布|单曲|专辑|album|single", "작품·음반을 발표함"),
    (r"成名|爆红|成功|chart", "크게 알려지며 성공함"),
    (r"创立|成立|创办|founded|established", "사업·단체를 세움"),
    (r"融资|债券|bond", "대규모 자금·금융 이슈"),
    (r"资产|财富|收入|年薪|salary", "수입·자산이 늘어난 시기"),
    (r"获奖|得奖|award", "상을 받음"),
    (r"就读|学位|留学|university|degree", "학업·학위 과정"),
    (r"从政|政治|political", "정치·사회 활동이 두드러짐"),
    (r"律师|lawyer", "법률 일로 활동"),
    (r"中毒|住院|手术|hospital|surgery", "큰 건강 위기·치료를 겪음"),
    (r"疾病|健康|illness", "건강 문제로 어려움을 겪음"),
    (r"戒断|药物|drug", "약물 관련 이슈 후 회복 시도"),
    (r"死亡|去世|died", "별세"),
    (r"签约|合同|contract", "중요한 계약을 맺음"),
    (r"演出|巡演|tour", "공연·투어 활동"),
]


def extract_year(text: str) -> str:
    """항상 네 자리 연도만. findall 캡처그룹 버그 금지."""
    t = text or ""
    m = re.search(r"(?:19|20)\d{2}", t)
    return m.group(0) if m else ""


def to_ko_event(text: str, category: str = "") -> str:
    t = (text or "").strip()
    if not t:
        return ""
    # 이미 한글 문장
    if re.search(r"[가-힣]{4,}", t) and not re.search(r"[\u4e00-\u9fff]{3,}", t):
        return t[:180]
    y = extract_year(t)
    tags = []
    for pat, ko in _PATTERNS:
        if re.search(pat, t, re.I):
            tags.append(ko)
    tags = list(dict.fromkeys(tags))
    if not tags:
        fallback = {
            "사업·직업": "일·사업에서 큰 변화가 있었음",
            "감정·결혼": "인연·가정에 변화가 있었음",
            "재물·자산": "돈·자산 흐름에 변화가 있었음",
            "건강": "건강 관련 이슈가 있었음",
            "육친·가족": "가족 일에 변화가 있었음",
        }
        tags = [fallback.get(category, "중요한 전환점이 있었음")]
    head = f"{y}년쯤 " if y else "어느 시기 "
    return head + "·".join(tags[:2])


def life_dict_to_ko(life: Dict[str, List[str]], max_per_cat: int = 3) -> Dict[str, List[str]]:
    out: Dict[str, List[str]] = {}
    for cat, items in (life or {}).items():
        ko_items = []
        seen = set()
        for e in items or []:
            s = to_ko_event(str(e), cat)
            if s and s not in seen:
                seen.add(s)
                ko_items.append(s)
            if len(ko_items) >= max_per_cat:
                break
        if ko_items:
            out[cat] = ko_items
    return out


def format_life_markdown(life: dict, name: str = "", similarity: float = 0, max_cats: int = 4) -> str:
    ko = life_dict_to_ko(life or {})
    if not ko:
        return ""
    if re.search(r"[A-Za-z]{3,}", name or ""):
        title = f"명식이 닮은 해외 공개 사례 (유사도 {similarity:.0%})"
    else:
        title = f"{name or '사례'} (유사도 {similarity:.0%})"
    lines = [f"**{title}**"]
    n = 0
    for cat in ["사업·직업", "감정·결혼", "재물·자산", "건강", "육친·가족"]:
        if cat not in ko:
            continue
        for e in ko[cat][:2]:
            lines.append(f"- [{cat}] {e}")
        n += 1
        if n >= max_cats:
            break
    return "\n".join(lines)
