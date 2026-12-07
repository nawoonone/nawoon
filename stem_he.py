# -*- coding: utf-8 -*-
"""
천간합 통변 (전통 자평 일반 규칙)
- 단순 합화 공식만이 아니라 득령·투간·세력으로 성패를 가늠
특정 현대 학파 복제 아님
"""
from __future__ import annotations
from typing import Dict, List, Tuple

STEMS = list("甲乙丙丁戊己庚辛壬癸")
# 오합
HE_PAIRS = {
    frozenset(["甲", "己"]): ("토", "중정지정"),
    frozenset(["乙", "庚"]): ("금", "인의지정"),
    frozenset(["丙", "辛"]): ("수", "위엄지정"),
    frozenset(["丁", "壬"]): ("목", "인염지정"),
    frozenset(["戊", "癸"]): ("화", "무정지합"),
}
MONTH_WANG = {
    "寅": "목", "卯": "목", "辰": "토", "巳": "화", "午": "화", "未": "토",
    "申": "금", "酉": "금", "戌": "토", "亥": "수", "子": "수", "丑": "토",
}
EL = {
    "甲": "목", "乙": "목", "丙": "화", "丁": "화", "戊": "토", "己": "토",
    "庚": "금", "辛": "금", "壬": "수", "癸": "수",
}


def find_he_pairs(stems: List[str]) -> List[Tuple[str, str, str, str]]:
    """(a,b,화오행,이름)"""
    out = []
    seen = set()
    for i, a in enumerate(stems):
        for b in stems[i + 1 :]:
            key = frozenset([a, b])
            if key in HE_PAIRS and key not in seen:
                seen.add(key)
                el, name = HE_PAIRS[key]
                out.append((a, b, el, name))
    return out


def he_success(hua_el: str, month_br: str, all_stems: List[str], all_branches: List[str]) -> Dict:
    """합화 성패 대략: 월령 가합 + 경쟁 세력."""
    wang = MONTH_WANG.get(month_br, "")
    # 화신 오행이 월령이면 가합 기운
    month_help = wang == hua_el
    # 경쟁: 합을 깨는 강한 극
    conflict = 0
    for s in all_stems:
        e = EL.get(s, "")
        # 극하는 관계가 단순 카운트
        if (hua_el, e) in [("목", "금"), ("화", "수"), ("토", "목"), ("금", "화"), ("수", "토")]:
            conflict += 1
    if month_help and conflict <= 1:
        grade = "합의 기운이 살아나기 쉬움"
        tip = "합이 ‘일방 합화’로만 보지 말고, 두 천간이 서로를 끌어 일·관계·거래의 묶음이 생기는 상으로 읽으세요."
    elif month_help:
        grade = "월령은 도우나 경쟁 세력이 있어 합이 불완전"
        tip = "완전히 다른 오행으로 바뀐다고 단정하지 말고, 협력·계약·혼인 등 ‘묶이는 일’의 기운으로 통변하세요."
    else:
        grade = "월령 비협조 — 합화보다 합의 마음·인연 움직임"
        tip = "합이 있어도 화하지 못하면 정·거래·약속만 흔들리고 실체는 약한 경우가 많습니다."
    return {"grade": grade, "tip": tip, "month_wang": wang}


def analyze_stem_he(row: dict) -> List[str]:
    stems = [
        row.get("year_stem"), row.get("month_stem"),
        row.get("day_stem"), row.get("hour_stem"),
    ]
    branches = [
        row.get("year_branch"), row.get("month_branch"),
        row.get("day_branch"), row.get("hour_branch"),
    ]
    stems = [s for s in stems if s]
    pairs = find_he_pairs(stems)
    if not pairs:
        return ["천간 오합이 뚜렷하지 않습니다. 합보다 생극·충형을 우선 보세요."]
    lines = ["**천간합 통변** (합화 공식만이 아니라 성패·현상으로 봄)"]
    mb = row.get("month_branch") or ""
    for a, b, el, name in pairs:
        r = he_success(el, mb, stems, branches)
        lines.append(f"- {a}+{b} → 합의 방향 {el} ({name})")
        lines.append(f"  · {r['grade']} (월령왕 {r['month_wang'] or '-'})")
        lines.append(f"  · {r['tip']}")
    return lines
