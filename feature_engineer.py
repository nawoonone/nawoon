"""
사주 6~8글자에서 머신러닝 특성을 추출.
HF 데이터는 시주가 없으므로 6글자만 사용.
"""
from collections import Counter
from typing import Dict, Optional

STEM_ELEMENT = {
    "甲": "목", "乙": "목", "丙": "화", "丁": "화",
    "戊": "토", "己": "토", "庚": "금", "辛": "금",
    "壬": "수", "癸": "수"
}
BRANCH_ELEMENT = {
    "子": "수", "丑": "토", "寅": "목", "卯": "목",
    "辰": "토", "巳": "화", "午": "화", "未": "토",
    "申": "금", "酉": "금", "戌": "토", "亥": "수"
}
STEM_YINYANG = {
    "甲": "양", "乙": "음", "丙": "양", "丁": "음",
    "戊": "양", "己": "음", "庚": "양", "辛": "음",
    "壬": "양", "癸": "음"
}
SAENG = {"목": "화", "화": "토", "토": "금", "금": "수", "수": "목"}
GEUK = {"목": "토", "토": "수", "수": "화", "화": "금", "금": "목"}

CHUNG_PAIRS = [("子","午"),("丑","未"),("寅","申"),("卯","酉"),("辰","戌"),("巳","亥")]
HAP_PAIRS = [("子","丑"),("寅","亥"),("卯","戌"),("辰","酉"),("巳","申"),("午","未")]
HYEONG_PAIRS = [("寅","巳"),("巳","申"),("申","寅"),
                ("丑","戌"),("戌","未"),("未","丑"),
                ("子","卯")]

SHISHEN_LIST = ["비견","겁재","식신","상관","편재","정재","편관","정관","편인","정인"]


def get_shishen(day_stem: str, target_stem: str) -> str:
    order = ["甲","乙","丙","丁","戊","己","庚","辛","壬","癸"]
    try:
        d, t = order.index(day_stem), order.index(target_stem)
    except ValueError:
        return "기타"
    diff = (t - d) % 10
    return SHISHEN_LIST[diff] if diff < 10 else "기타"


def get_season(branch: str) -> str:
    if branch in ["寅","卯","辰"]: return "봄"
    if branch in ["巳","午","未"]: return "여름"
    if branch in ["申","酉","戌"]: return "가을"
    if branch in ["亥","子","丑"]: return "겨울"
    return "?"


def calc_strength(elements: Counter, day_elem: str, month_branch: str) -> str:
    """월령·생조 비율로 일간 강약 판단 (데이터 학습용 표준화된 계산)"""
    season_to_elem = {"봄": "목", "여름": "화", "가을": "금", "겨울": "수"}
    season_elem = season_to_elem.get(get_season(month_branch))

    support = elements.get(day_elem, 0)
    for e, c in elements.items():
        if SAENG.get(e) == day_elem:
            support += c * 0.8  # 인성은 생조 0.8 가중

    # 월령 가산
    if season_elem == day_elem:
        support += 1.5
    elif SAENG.get(season_elem) == day_elem:
        support += 0.7
    elif GEUK.get(season_elem) == day_elem:
        support -= 1.0

    total = sum(elements.values())
    if total == 0:
        return "중화"
    ratio = support / total
    if ratio >= 0.50: return "신강"
    if ratio <= 0.33: return "신약"
    return "중화"


def count_relations(branches: list) -> Dict[str, int]:
    """지지 간 충·합·형 개수"""
    n = len(branches)
    chung = hap = hyeong = 0
    for i in range(n):
        for j in range(i + 1, n):
            pair = {branches[i], branches[j]}
            if tuple(sorted(pair)) in [tuple(sorted(p)) for p in CHUNG_PAIRS] or pair in [set(p) for p in CHUNG_PAIRS]:
                chung += 1
            if pair in [set(p) for p in HAP_PAIRS]:
                hap += 1
            if pair in [set(p) for p in HYEONG_PAIRS]:
                hyeong += 1
    return {"충": chung, "합": hap, "형": hyeong}


def extract_features(row: dict, include_hour: bool = False) -> Dict:
    """
    HF 데이터 한 행 → 특성 벡터.
    row는 컬럼: year_stem, year_branch, month_stem, month_branch,
                  day_stem, day_branch, [hour_stem, hour_branch]
    """
    chars = [
        row["year_stem"], row["year_branch"],
        row["month_stem"], row["month_branch"],
        row["day_stem"], row["day_branch"],
    ]
    if include_hour and row.get("hour_stem"):
        chars.extend([row["hour_stem"], row["hour_branch"]])

    day_stem = row["day_stem"]
    day_elem = STEM_ELEMENT[day_stem]
    month_branch = row["month_branch"]

    # 오행 카운트
    elements = Counter()
    for c in chars:
        e = STEM_ELEMENT.get(c) or BRANCH_ELEMENT.get(c)
        if e:
            elements[e] += 1

    # 십신 카운트 (천간만: 년간·월간·[시간])
    shishen = Counter()
    for i in range(0, len(chars), 2):
        c = chars[i]
        if c == day_stem:
            continue
        shishen[get_shishen(day_stem, c)] += 1

    # 강약
    strength = calc_strength(elements, day_elem, month_branch)

    # 지지 관계
    branches = [row["year_branch"], row["month_branch"], row["day_branch"]]
    if include_hour and row.get("hour_branch"):
        branches.append(row["hour_branch"])
    relations = count_relations(branches)

    # 음양 비율
    yang_count = sum(1 for i in range(0, len(chars), 2)
                     if STEM_YINYANG.get(chars[i]) == "양")

    features = {
        "일간": day_stem,
        "일간_오행": day_elem,
        "강약": strength,
        "계절": get_season(month_branch),
        "월지": month_branch,
        **{e: elements[e] for e in ["목", "화", "토", "금", "수"]},
        **{s: shishen.get(s, 0) for s in SHISHEN_LIST},
        "양간수": yang_count,
        **relations,
        "글자수": len(chars),
    }
    return features
