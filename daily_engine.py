# -*- coding: utf-8 -*-
"""
daily_engine.py — 명식 맞춤 오늘의 운세
- 개인 일간·원국 vs 오늘 일운(日柱)·시운(時柱)
- 바이오리듬(신체·감정·지성)
- 같은 날·같은 사주 = 동일 결과, 사주가 다르면 반드시 다른 메시지/점수
"""
from __future__ import annotations

import hashlib
import math
from datetime import date, datetime
from typing import Any, Dict, List, Optional, Tuple

STEMS = list("甲乙丙丁戊己庚辛壬癸")
BRANCHES = list("子丑寅卯辰巳午未申酉戌亥")
STEM_KR = dict(zip(STEMS, ["갑목", "을목", "병화", "정화", "무토", "기토", "경금", "신금", "임수", "계수"]))
BRANCH_KR = dict(zip(BRANCHES, ["자", "축", "인", "묘", "진", "사", "오", "미", "신", "유", "술", "해"]))
ELEMENT = {
    "甲": "목", "乙": "목", "丙": "화", "丁": "화", "戊": "토", "己": "토",
    "庚": "금", "辛": "금", "壬": "수", "癸": "수",
    "子": "수", "丑": "토", "寅": "목", "卯": "목", "辰": "토", "巳": "화",
    "午": "화", "未": "토", "申": "금", "酉": "금", "戌": "토", "亥": "수",
}
YANG = set("甲丙戊庚壬")

# 십신 (일간 기준 상대 천간)
SHISHEN_STEM = {
    "목": {"목": "비견", "화": "식신", "토": "편재", "금": "편관", "수": "편인"},
    "화": {"화": "비견", "토": "식신", "금": "편재", "수": "편관", "목": "편인"},
    "토": {"토": "비견", "금": "식신", "수": "편재", "목": "편관", "화": "편인"},
    "금": {"금": "비견", "수": "식신", "목": "편재", "화": "편관", "토": "편인"},
    "수": {"수": "비견", "목": "식신", "화": "편재", "토": "편관", "금": "편인"},
}

# 지지 충
CHONG = {"子": "午", "午": "子", "丑": "未", "未": "丑", "寅": "申", "申": "寅",
         "卯": "酉", "酉": "卯", "辰": "戌", "戌": "辰", "巳": "亥", "亥": "巳"}
# 육합
HAP = {"子": "丑", "丑": "子", "寅": "亥", "亥": "寅", "卯": "戌", "戌": "卯",
       "辰": "酉", "酉": "辰", "巳": "申", "申": "巳", "午": "未", "未": "午"}

# 시주 계산용: 일간 → 자시 천간
DAY_STEM_TO_ZI_STEM = {
    "甲": "甲", "己": "甲",
    "乙": "丙", "庚": "丙",
    "丙": "戊", "辛": "戊",
    "丁": "庚", "壬": "庚",
    "戊": "壬", "癸": "壬",
}
# 시간대 → 지지 (대략 2시간 단위, 23-01 자)
HOUR_BRANCH = [
    (23, 1, "子"), (1, 3, "丑"), (3, 5, "寅"), (5, 7, "卯"),
    (7, 9, "辰"), (9, 11, "巳"), (11, 13, "午"), (13, 15, "未"),
    (15, 17, "申"), (17, 19, "酉"), (19, 21, "戌"), (21, 23, "亥"),
]

SHISHEN_FLAVOR = {
    "비견": {"theme": "주체·경쟁", "score": 8, "good": ["내 페이스를 지키세요", "동료와 역할을 나누세요", "독립적 결정을 문서화하세요"],
             "bad": ["쓸데없는 비교", "동업 보증", "감정 싸움"]},
    "겁재": {"theme": "쟁탈·변수", "score": 0, "good": ["지분을 명확히 하세요", "현금 흐름을 점검하세요", "혼자 할 일과 맡길 일을 나누세요"],
             "bad": ["충동 대출", "지인 금전 거래", "과한 승부수"]},
    "식신": {"theme": "표현·생산", "score": 14, "good": ["결과물을 공개하세요", "아이디어를 한 페이지로 정리하세요", "몸을 쓰는 일을 넣으세요"],
             "bad": ["말만 많고 마감 없음", "과로", "약속 남발"]},
    "상관": {"theme": "돌파·반골", "score": 6, "good": ["문제를 지적하되 대안을 붙이세요", "창의 작업을 하세요", "루틴을 일부 깨보세요"],
             "bad": ["상사·권위와 정면 충돌", "거친 말투", "규정 무시"]},
    "편재": {"theme": "기회·확장", "score": 12, "good": ["새로운 수입 창구를 조사하세요", "견적을 받아보세요", "네트워크를 한 명 더 만나세요"],
             "bad": ["검증 없는 투자", "과소비", "한 곳에 올인"]},
    "정재": {"theme": "안정·정산", "score": 11, "good": ["가계·장부를 맞추세요", "미수금을 정리하세요", "저축 비율을 정하세요"],
             "bad": ["충동 구매", "애매한 외상", "투기성 매매"]},
    "편관": {"theme": "압박·도전", "score": 4, "good": ["어려운 업무를 쪼개서 처리하세요", "규칙·마감을 지키세요", "체력을 아껴 두세요"],
             "bad": ["권위와 감정 대립", "무리한 야근", "법·계약 소홀"]},
    "정관": {"theme": "명예·질서", "score": 10, "good": ["공식 채널로 요청하세요", "이력·실적을 정리하세요", "시험·자격 준비를 하세요"],
             "bad": ["비공식 약속", "평판 리스크", "지각·대충"]},
    "편인": {"theme": "아이디어·직관", "score": 9, "good": ["메모·학습 시간을 확보하세요", "정보 조사를 하세요", "혼자 생각하는 시간을 가지세요"],
             "bad": ["근거 없는 소문", "결정 미루기", "수면 부족"]},
    "정인": {"theme": "학습·보호", "score": 13, "good": ["공부·문서 검토를 하세요", "멘토에게 질문하세요", "휴식을 일정에 넣으세요"],
             "bad": ["의존적 결정", "서류 미비", "과보호 요청"]},
}


def _clamp(n: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, n))


def calendar_day_pillar(d: date) -> Tuple[str, str]:
    """양력 날짜 → 일간·일지 (1984-02-02 = 甲子 근사 기준)."""
    base = date(1984, 2, 2)
    delta = (d - base).days
    return STEMS[delta % 10], BRANCHES[delta % 12]


def calendar_year_pillar(year: int) -> str:
    i = (year - 1984) % 60
    return STEMS[i % 10] + BRANCHES[i % 12]


def calendar_month_pillar(year: int, month: int) -> str:
    """절기 무시 근사 월주 (연간 기준)."""
    yi = (year - 1984) % 60
    year_stem_i = yi % 10
    base = {0: 2, 5: 2, 1: 4, 6: 4, 2: 6, 7: 6, 3: 8, 8: 8, 4: 0, 9: 0}[year_stem_i]
    # 인월=1월 근사
    m = month - 1
    return STEMS[(base + m) % 10] + BRANCHES[(2 + m) % 12]


def hour_branch_now(dt: Optional[datetime] = None) -> str:
    dt = dt or datetime.now()
    h = dt.hour
    for a, b, br in HOUR_BRANCH:
        if a > b:  # 자시 23-01
            if h >= a or h < b:
                return br
        elif a <= h < b:
            return br
    return "子"


def hour_stem_for(day_stem: str, hour_br: str) -> str:
    zi = DAY_STEM_TO_ZI_STEM.get(day_stem, "甲")
    zi_i = STEMS.index(zi)
    br_i = BRANCHES.index(hour_br) if hour_br in BRANCHES else 0
    return STEMS[(zi_i + br_i) % 10]


def shishen(day_stem: str, target: str) -> str:
    if target not in ELEMENT or day_stem not in ELEMENT:
        return "비견"
    de, te = ELEMENT[day_stem], ELEMENT[target]
    base = SHISHEN_STEM.get(de, {}).get(te, "비견")
    if base == "비견":
        same = (day_stem in YANG) == (target in YANG)
        return "비견" if same else "겁재"
    same = (day_stem in YANG) == (target in YANG)
    mapping = {
        ("식신", True): "식신", ("식신", False): "상관",
        ("편재", True): "편재", ("편재", False): "정재",
        ("편관", True): "편관", ("편관", False): "정관",
        ("편인", True): "편인", ("편인", False): "정인",
    }
    return mapping.get((base, same), base)


def biorhythm(birth: date, today: date) -> Dict[str, float]:
    """고전 바이오리듬 3사이클 (23/28/33일). -1~1."""
    days = (today - birth).days
    def wave(period: int) -> float:
        return math.sin(2 * math.pi * days / period)
    return {
        "physical": wave(23),
        "emotional": wave(28),
        "intellectual": wave(33),
        "days_alive": days,
    }


def _unique_salt(pillars: str, day_gz: str, hour_gz: str) -> int:
    h = hashlib.md5(f"{pillars}|{day_gz}|{hour_gz}".encode()).hexdigest()
    return int(h[:8], 16)


def _pick(items: List[str], salt: int, n: int = 3) -> List[str]:
    if not items:
        return []
    out = []
    for i in range(min(n, len(items))):
        out.append(items[(salt + i * 7) % len(items)])
    # dedupe preserve order
    seen = set()
    res = []
    for x in out:
        if x not in seen:
            seen.add(x)
            res.append(x)
    return res


def analyze_chart_energy(row: dict) -> Dict[str, Any]:
    """원국 오행·충합 요약."""
    stems = [row.get(k) for k in ("year_stem", "month_stem", "day_stem", "hour_stem")]
    branches = [row.get(k) for k in ("year_branch", "month_branch", "day_branch", "hour_branch")]
    counts = {"목": 0, "화": 0, "토": 0, "금": 0, "수": 0}
    for s in stems:
        if s in ELEMENT:
            counts[ELEMENT[s]] += 1
    for b in branches:
        if b in ELEMENT:
            counts[ELEMENT[b]] += 1
    chong = 0
    hap = 0
    for i, a in enumerate(branches):
        for b in branches[i + 1:]:
            if a and CHONG.get(a) == b:
                chong += 1
            if a and HAP.get(a) == b:
                hap += 1
    dominant = max(counts, key=counts.get)
    weak = min(counts, key=counts.get)
    return {"counts": counts, "chong": chong, "hap": hap, "dominant": dominant, "weak": weak}


def generate_personalized_fortune(
    row: dict,
    pillars: str = "",
    birth_year: Optional[int] = None,
    birth_month: Optional[int] = None,
    birth_day: Optional[int] = None,
    now: Optional[datetime] = None,
) -> dict:
    """
    명식 맞춤 오늘의 운세.
    - 오늘 일운 vs 일간 십신
    - 시운 vs 일간 십신
    - 원국 오행·충
    - 바이오리듬
    - 사주마다 다른 문장/점수
    """
    now = now or datetime.now()
    today = now.date()
    day_stem = row.get("day_stem") or "甲"
    day_branch = row.get("day_branch") or "子"
    month_branch = row.get("month_branch") or ""
    if not pillars:
        pillars = " ".join(
            f"{row.get(s,'')}{row.get(b,'')}"
            for s, b in (
                ("year_stem", "year_branch"),
                ("month_stem", "month_branch"),
                ("day_stem", "day_branch"),
                ("hour_stem", "hour_branch"),
            )
        ).strip()

    # 오늘 일운·시운
    il_stem, il_br = calendar_day_pillar(today)
    il_gz = il_stem + il_br
    h_br = hour_branch_now(now)
    h_stem = hour_stem_for(il_stem, h_br)
    hour_gz = h_stem + h_br
    year_gz = calendar_year_pillar(today.year)
    month_gz = calendar_month_pillar(today.year, today.month)

    # 십신 관계
    day_sh = shishen(day_stem, il_stem)
    hour_sh = shishen(day_stem, h_stem)
    branch_rel = "보통"
    if CHONG.get(day_branch) == il_br:
        branch_rel = "일충"
    elif HAP.get(day_branch) == il_br:
        branch_rel = "일합"
    elif month_branch and CHONG.get(month_branch) == il_br:
        branch_rel = "월지충"
    elif month_branch and HAP.get(month_branch) == il_br:
        branch_rel = "월지합"

    flavor = SHISHEN_FLAVOR.get(day_sh, SHISHEN_FLAVOR["비견"])
    hour_flavor = SHISHEN_FLAVOR.get(hour_sh, SHISHEN_FLAVOR["비견"])

    # 바이오리듬
    bio = {"physical": 0.0, "emotional": 0.0, "intellectual": 0.0, "days_alive": 0}
    if birth_year and birth_month and birth_day:
        try:
            bio = biorhythm(date(int(birth_year), int(birth_month), int(birth_day)), today)
        except Exception:
            try:
                bio = biorhythm(date(int(birth_year), 6, 15), today)
            except Exception:
                pass
    elif birth_year:
        try:
            bio = biorhythm(date(int(birth_year), 6, 15), today)
        except Exception:
            pass

    chart = analyze_chart_energy(row)
    salt = _unique_salt(pillars, il_gz, hour_gz)

    # 점수 합성 (사주·일운·시운·바이오·원국)
    score = 55.0
    score += flavor["score"]
    score += hour_flavor["score"] * 0.35
    if branch_rel == "일합":
        score += 8
    elif branch_rel == "일충":
        score -= 10
    elif branch_rel == "월지합":
        score += 4
    elif branch_rel == "월지충":
        score -= 6
    # 바이오 (신체 가중 조금)
    score += bio["physical"] * 6 + bio["emotional"] * 5 + bio["intellectual"] * 4
    # 원국 치우침: 오늘 일운 오행이 약한 오행이면 보강 운
    il_el = ELEMENT.get(il_stem, "토")
    if chart["weak"] == il_el:
        score += 5
    if chart["dominant"] == il_el and chart["counts"][il_el] >= 4:
        score -= 3
    if chart["chong"] >= 2 and branch_rel == "일충":
        score -= 4
    # 사주 고유 흔들림 ±3
    score += (salt % 7) - 3
    score = int(_clamp(round(score), 28, 96))

    # 테마: 일운 십신 우선, 시운이 극단이면 병기
    theme = flavor["theme"]
    if abs(hour_flavor["score"] - 7) > abs(flavor["score"] - 7) and hour_sh != day_sh:
        theme = f"{flavor['theme']} · 지금은 {hour_flavor['theme']}"

    # 메시지 조합 (사주 고유 픽)
    good = _pick(flavor["good"] + hour_flavor["good"], salt, 3)
    bad = _pick(flavor["bad"] + hour_flavor["bad"], salt + 3, 2)

    # 바이오 조언
    bio_tips = []
    if bio["physical"] < -0.5:
        bio_tips.append("신체 리듬이 낮은 날 — 무리한 운동·밤샘을 피하세요")
        bad = list(bad) + ["과로·격한 운동"]
    elif bio["physical"] > 0.5:
        bio_tips.append("신체 리듬이 높은 날 — 중요한 실행을 오전에 배치하세요")
        good = list(good) + ["몸이 动하는 일을 오전에"]
    if bio["emotional"] < -0.5:
        bio_tips.append("감정 파고가 낮음 — 협상·고백은 미루는 편이 낫습니다")
    elif bio["emotional"] > 0.5:
        bio_tips.append("감정 파고가 높음 — 관계 대화를 하기 좋습니다")
    if bio["intellectual"] > 0.5:
        bio_tips.append("지성 리듬 상승 — 공부·기획·분석에 유리합니다")
    elif bio["intellectual"] < -0.5:
        bio_tips.append("지성 리듬 하강 — 복잡한 결정은 내일로 미루세요")

    # 헤드라인
    dm_kr = STEM_KR.get(day_stem, day_stem)
    headline = f"오늘은 「{theme}」의 날"
    sub = (
        f"일간 {day_stem}({dm_kr}) × 일운 {il_gz} → {day_sh}"
        f"{' · ' + branch_rel if branch_rel != '보통' else ''}"
        f" · 시운 {hour_gz}({hour_sh})"
    )
    message = (
        f"일간 {dm_kr}에게 오늘 일운 {il_gz}은 **{day_sh}** 기운입니다. "
        f"{good[0]} "
        f"시주 {hour_gz} 구간은 {hour_sh} 톤이니 페이스를 맞추세요."
    )
    if branch_rel == "일충":
        message += " 오늘 일지가 당신 일지와 **충**이니 이동·말다툼·기기 고장을 조심하세요."
    elif branch_rel == "일합":
        message += " 오늘 일지가 당신 일지와 **합**이니 사람·계약이 붙기 쉽습니다."

    # 시간대별 한 줄 (현재 시진)
    hour_line = f"지금 시진 {hour_gz} · {hour_sh} — {hour_flavor['theme']}"

    return {
        "date": today.isoformat(),
        "time": now.strftime("%H:%M"),
        "headline": headline,
        "sub": sub,
        "score": score,
        "theme": theme,
        "themes": [theme, day_sh, hour_sh],
        "good": good[:3],
        "bad": bad[:3],
        "message": message,
        "day_element": ELEMENT.get(il_stem, "토"),
        "relation": f"{day_sh} / {branch_rel}",
        "sewoon": year_gz,
        "ilwoon": il_gz,
        "siwoon": hour_gz,
        "day_shishen": day_sh,
        "hour_shishen": hour_sh,
        "branch_rel": branch_rel,
        "biorhythm": {
            "physical": round(bio["physical"], 3),
            "emotional": round(bio["emotional"], 3),
            "intellectual": round(bio["intellectual"], 3),
        },
        "bio_tips": bio_tips,
        "hour_line": hour_line,
        "chart_dominant": chart["dominant"],
        "chart_weak": chart["weak"],
        "pillars": pillars,
        "day_master": day_stem,
    }


def fortune_changed_hint(prev: Optional[dict], cur: dict) -> str:
    if not prev:
        return ""
    if prev.get("siwoon") != cur.get("siwoon"):
        return f"시운이 {prev.get('siwoon')} → {cur.get('siwoon')} 로 바뀌어 톤이 달라졌습니다."
    if prev.get("ilwoon") != cur.get("ilwoon"):
        return "일운이 바뀐 날입니다. 어제와 다른 전략을 쓰세요."
    return ""
