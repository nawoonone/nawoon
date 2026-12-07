# -*- coding: utf-8 -*-
"""
사주 ML 상담 — 명식표 + 대운/세운/월운 + 실전사례 크로스체크
  python -m streamlit run app.py
"""
from __future__ import annotations

import sys
import inspect
from pathlib import Path
from datetime import date
from typing import Any, Dict, List, Optional

import streamlit as st
import pandas as pd

BASE = Path(__file__).resolve().parent
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

from saju_ml.feature_engineer import extract_features
from saju_ml.rule_store import RuleStore
from saju_ml.chart_calculator import (
    BirthInput,
    calculate_chart,
    CITY_DB,
    COUNTRY_DEFAULT_CITY,
)
from saju_ml.interpreter import interpret
from saju_ml.knowledge_base import FAQ_LIST
from saju_ml.nawoon_reader import build_consultation
from saju_ml.premium_reader import build_premium_consultation
from saju_ml.classical_reader import build_classical_consultation
from saju_ml.chart_display import hidden_str, nayin_str, sinsal_list
from saju_ml.stem_he import analyze_stem_he
from saju_ml.chat_teacher import build_teacher_reply
from saju_ml.qa_engine import (
    list_categories, list_questions, answer_user_question, render_sample_with_saju,
    match_question, get_matched_item, parse_slot_blob,
)
from saju_ml.life_ko import to_ko_event, format_life_markdown
from saju_ml.saju_api_client import get_api_key, save_api_key, create_free_key, get_api_base, LAST_PAYLOAD

st.set_page_config(
    page_title="사주 ML 상담",
    page_icon="🔮",
    layout="centered",
    initial_sidebar_state="collapsed",
)


st.markdown("""
<style>
  .stApp { background: #0d0d12; color: #e8e6f0; }
  h1,h2,h3,h4 { color: #c4b5fd !important; }
  .block-container { padding-top: 1rem; max-width: 820px; }
  div[data-testid="stChatMessage"] { background: #1a1a24; border-radius: 12px; }
  .saju-card {
    background: linear-gradient(145deg, #1a1a28, #12121a);
    border: 1px solid #3b3b55;
    border-radius: 14px;
    padding: 12px 14px;
    margin: 8px 0 14px;
  }
  .saju-title { text-align:center; font-size:1.15rem; font-weight:700; color:#ddd6fe; margin-bottom:6px; }
  .muted { color:#9ca3af; font-size:0.85rem; }
  table.saju-table { width:100%; border-collapse:collapse; text-align:center;
    background:#14141e; color:#f3f4f6; border:1px solid #333; border-radius:8px; overflow:hidden; }
  table.saju-table th { background:#2a2a3d; color:#c4b5fd; padding:8px; font-size:0.9rem; }
  table.saju-table td { padding:8px 4px; border:1px solid #2a2a3d; }
  .pill { display:inline-block; padding:2px 8px; border-radius:999px; font-size:0.75rem;
    background:#312e81; color:#e0e7ff; margin:2px; }
</style>
""", unsafe_allow_html=True)


STEMS = list("甲乙丙丁戊己庚辛壬癸")
BRANCHES = list("子丑寅卯辰巳午未申酉戌亥")
STEM_KR = dict(zip(STEMS, ["갑목", "을목", "병화", "정화", "무토", "기토", "경금", "신금", "임수", "계수"]))
BRANCH_KR = dict(zip(BRANCHES, ["자", "축", "인", "묘", "진", "사", "오", "미", "신", "유", "술", "해"]))
STEM_COLOR = {
    "甲": "#2e7d32", "乙": "#2e7d32", "丙": "#c62828", "丁": "#c62828",
    "戊": "#f9a825", "己": "#f9a825", "庚": "#546e7a", "辛": "#546e7a",
    "壬": "#1565c0", "癸": "#1565c0",
}
BRANCH_BG = {
    "子": "#263238", "丑": "#f9a825", "寅": "#2e7d32", "卯": "#2e7d32",
    "辰": "#f9a825", "巳": "#c62828", "午": "#c62828", "未": "#f9a825",
    "申": "#eceff1", "酉": "#eceff1", "戌": "#f9a825", "亥": "#263238",
}
BRANCH_FG = {
    "子": "#fff", "丑": "#222", "寅": "#fff", "卯": "#fff",
    "辰": "#222", "巳": "#fff", "午": "#fff", "未": "#222",
    "申": "#222", "酉": "#222", "戌": "#222", "亥": "#fff",
}
COUNTRY_LIST = ["한국", "중국", "일본", "미국", "대만", "홍콩", "싱가포르", "말레이시아", "태국", "영국", "프랑스", "독일"]
CITY_LIST = sorted(CITY_DB.keys())

ELEMENT = {
    "甲": "목", "乙": "목", "丙": "화", "丁": "화", "戊": "토", "己": "토",
    "庚": "금", "辛": "금", "壬": "수", "癸": "수",
    "子": "수", "丑": "토", "寅": "목", "卯": "목", "辰": "토", "巳": "화",
    "午": "화", "未": "토", "申": "금", "酉": "금", "戌": "토", "亥": "수",
}
SHISHEN_STEM = {
    "목": {"목": "비견", "화": "식신", "토": "편재", "금": "편관", "수": "편인"},
    "화": {"화": "비견", "토": "식신", "금": "편재", "수": "편관", "목": "편인"},
    "토": {"토": "비견", "금": "식신", "수": "편재", "목": "편관", "화": "편인"},
    "금": {"금": "비견", "수": "식신", "목": "편재", "화": "편관", "토": "편인"},
    "수": {"수": "비견", "목": "식신", "화": "편재", "토": "편관", "금": "편인"},
}
YANG = set("甲丙戊庚壬子寅辰午申戌")
YUNSEONG_OFFSET = {"목": 2, "화": 5, "토": 5, "금": 8, "수": 11}


def shishen_of(day_stem: str, target: str) -> str:
    de = ELEMENT.get(day_stem, "토")
    te = ELEMENT.get(target, "토")
    base = SHISHEN_STEM.get(de, {}).get(te, "-")
    if base == "비견":
        same = (day_stem in YANG) == (target in YANG)
        return "비견" if same else "겁재"
    same_polarity = (day_stem in YANG) == (target in YANG)
    mapping = {
        ("식신", True): "식신", ("식신", False): "상관",
        ("편재", True): "편재", ("편재", False): "정재",
        ("편관", True): "편관", ("편관", False): "정관",
        ("편인", True): "편인", ("편인", False): "정인",
    }
    return mapping.get((base, same_polarity), base)


def yunseong(day_stem: str, branch: str) -> str:
    e = ELEMENT.get(day_stem, "토")
    bi = BRANCHES.index(branch) if branch in BRANCHES else 0
    off = YUNSEONG_OFFSET.get(e, 0)
    order = ["장생", "목욕", "관대", "건록", "제왕", "쇠", "병", "사", "묘", "절", "태", "양"]
    return order[(bi - off) % 12]


def compute_dayun(year_stem, month_stem, month_branch, gender, birth_year, start_age=5.0, n=10):
    ys_i = STEMS.index(year_stem) if year_stem in STEMS else 0
    ms_i = STEMS.index(month_stem) if month_stem in STEMS else 0
    mb_i = BRANCHES.index(month_branch) if month_branch in BRANCHES else 0
    yang_year = (ys_i % 2 == 0)
    g = (gender or "남").strip()
    is_male = g in ("남", "男", "male", "M", "m")
    forward = (yang_year and is_male) or ((not yang_year) and (not is_male))
    step = 1 if forward else -1
    direction = "순행" if forward else "역행"
    dayun = []
    for i in range(n):
        s = (ms_i + step * (i + 1)) % 10
        b = (mb_i + step * (i + 1)) % 12
        sa = float(start_age) + i * 10
        dayun.append({
            "ganzhi": STEMS[s] + BRANCHES[b],
            "start_age": int(sa),
            "end_age": int(sa) + 9,
            "start_year": int(birth_year) + int(sa),
            "end_year": int(birth_year) + int(sa) + 9,
        })
    return direction, float(start_age), dayun


def compute_sewoon(birth_year=None, span=7):
    today = date.today()
    out = []
    for y in range(today.year - 1, today.year + span + 1):
        i = (y - 1984) % 60
        out.append({"year": y, "ganzhi": STEMS[i % 10] + BRANCHES[i % 12], "current": y == today.year})
    return out


def compute_wolwoon_year(year: int) -> List[dict]:
    yi = (year - 1984) % 60
    year_stem_i = yi % 10
    base = {0: 2, 5: 2, 1: 4, 6: 4, 2: 6, 7: 6, 3: 8, 8: 8, 4: 0, 9: 0}[year_stem_i]
    months = []
    for m in range(12):
        stem = STEMS[(base + m) % 10]
        branch = BRANCHES[(2 + m) % 12]
        months.append({"month": m + 1, "ganzhi": stem + branch})
    return months


def _birthinput_params() -> set:
    try:
        return set(inspect.signature(BirthInput).parameters.keys())
    except Exception:
        return set()


def build_birth_input(**kwargs) -> BirthInput:
    allowed = _birthinput_params()
    if allowed:
        return BirthInput(**{k: v for k, v in kwargs.items() if k in allowed})
    return BirthInput(
        year=kwargs["year"], month=kwargs["month"], day=kwargs["day"],
        hour=kwargs.get("hour", 12), minute=kwargs.get("minute", 0),
    )


def pillars_text_of(chart) -> str:
    v = getattr(chart, "pillars_text", None)
    if callable(v):
        return v()
    if v:
        return str(v)
    return (
        f"{chart.year_stem}{chart.year_branch} "
        f"{chart.month_stem}{chart.month_branch} "
        f"{chart.day_stem}{chart.day_branch} "
        f"{chart.hour_stem}{chart.hour_branch}"
    )


ACTION_ADVICE = {
    "재성": {
        "title": "재물·이성(남)",
        "do": ["수입 경로를 늘릴 부업·사업 아이템을 구체화하세요.", "투자·저축 비중을 숫자로 정하세요.", "남성이면 이성 관계 진전 타이밍으로 쓸 수 있습니다."],
        "dont": ["충동 과소비·레버리지 과다", "이성 문제로 인한 구설"],
    },
    "관성": {
        "title": "직장·명예·이성(여)",
        "do": ["이직·승진·취업 준비를 서류 단위로 진행하세요.", "시험·자격에 도전하기 좋습니다.", "여성이면 연애·결혼 진전 시기로 참고하세요."],
        "dont": ["상사·권위자와의 불필요한 마찰", "과로로 인한 건강 악화"],
    },
    "식상": {
        "title": "표현·창의·실행",
        "do": ["아이디어를 프로토타입·포트폴리오로 공개하세요.", "이력서·제안서를 적극 배포하세요."],
        "dont": ["말실수·과도한 약속", "번아웃"],
    },
    "비겁": {
        "title": "경쟁·동료·독립",
        "do": ["독립·신규 시작에 유리한 구간입니다.", "팀·동업은 역할 분담을 문서로 남기세요."],
        "dont": ["동료와의 금전 거래", "과도한 자기주장으로 인한 갈등"],
    },
    "인성": {
        "title": "학업·문서·휴식",
        "do": ["공부·연구·자격 준비에 집중하세요.", "계약·서류를 재검토하세요.", "건강검진·휴식을 잡으세요."],
        "dont": ["생각만 하고 실행하지 않기", "윗사람 간섭에 과반응"],
    },
}

TEN_CAT = {
    "목": {"비겁": "목", "식상": "화", "재성": "토", "관성": "금", "인성": "수"},
    "화": {"비겁": "화", "식상": "토", "재성": "금", "관성": "수", "인성": "목"},
    "토": {"비겁": "토", "식상": "금", "재성": "수", "관성": "목", "인성": "화"},
    "금": {"비겁": "금", "식상": "수", "재성": "목", "관성": "화", "인성": "토"},
    "수": {"비겁": "수", "식상": "목", "재성": "화", "관성": "토", "인성": "금"},
}


def analyze_timing(day_stem: str, gender: str, meta: dict, question: str, feats: dict) -> str:
    da_yun = meta.get("dayun") or []
    se_yun = meta.get("sewoon") or []
    q = (question or "").lower()
    topic, cat = "종합운", "비겁"
    if any(k in q for k in ["결혼", "연애", "배우자", "이성"]):
        topic, cat = "연애·결혼운", ("관성" if gender == "여" else "재성")
    elif any(k in q for k in ["재물", "돈", "투자", "사업", "수입"]):
        topic, cat = "재물·사업운", "재성"
    elif any(k in q for k in ["직장", "취업", "이직", "승진", "커리어", "진로"]):
        topic, cat = "직업·커리어운", "관성"
    elif any(k in q for k in ["건강", "병원", "아픈"]):
        topic, cat = "건강운", ("식상" if feats.get("충", 0) else "인성")

    my_e = ELEMENT.get(day_stem, "토")
    target_e = TEN_CAT[my_e][cat]
    target_chars = [k for k, v in ELEMENT.items() if v == target_e]
    advice = ACTION_ADVICE[cat]
    triggers = []
    for sy in se_yun:
        if any(c in sy.get("ganzhi", "") for c in target_chars):
            mark = " ★올해" if sy.get("current") else ""
            triggers.append(f"**{sy['year']}년 ({sy['ganzhi']}) 세운**{mark}")
    for dy in da_yun:
        if any(c in dy.get("ganzhi", "") for c in target_chars):
            triggers.append(f"**{dy['start_age']}~{dy['end_age']}세 ({dy['ganzhi']} 대운)**")

    res = f"### 실전 {topic} 시기·행동\n"
    res += f"일간 **{day_stem}** 기준, {topic}을 끄는 핵심은 **{cat}({target_e})** 입니다.\n\n"
    if triggers:
        res += "**주목 시기**\n"
        for t in triggers[:5]:
            res += f"- {t}\n"
        res += "\n"
    else:
        res += "뚜렷한 발동 구간이 약합니다. 아래 지침을 일상 기준으로 적용하세요.\n\n"
    res += f"**[{advice['title']}]**\n"
    for x in advice["do"]:
        res += f"DO: {x}\n"
    for x in advice["dont"]:
        res += f"DON'T: {x}\n"
    if feats.get("충", 0) or feats.get("형", 0):
        res += "\n원국의 충·형 때문에 변동·스트레스가 커질 수 있습니다. 해당 해에는 계약·이동·건강을 한 번 더 점검하세요."
    return res


def master_style_reading(feats: dict, row: dict, meta: dict, cases: List[dict], question: str) -> str:
    """실생애 기록이 있는 유사 사례를 근거로 상담사 톤 종합 풀이"""
    dm = feats.get("일간") or row.get("day_stem") or "?"
    strength = feats.get("강약", "-")
    season = feats.get("계절", "-")
    month_br = feats.get("월지") or row.get("month_branch") or "?"
    gender = meta.get("gender") or row.get("gender") or ""
    dayun = meta.get("dayun") or []

    sh_counts = {
        k: int(feats.get(k, 0) or 0)
        for k in ["비견", "겁재", "식신", "상관", "편재", "정재", "편관", "정관", "편인", "정인"]
        if feats.get(k, 0)
    }
    sh_txt = ", ".join(f"{k}{v}" for k, v in sh_counts.items()) or "특이 십신 약함"

    lines = []
    lines.append("### 한 줄 상담 요약")
    if strength == "신약":
        lines.append(
            f"일간 **{dm}** 은(는) {season} 월({month_br}) 기준 **{strength}** 흐름입니다. "
            "몸(인성·비겁)을 먼저 든든히 하고, 관·재는 쓸 자리가 열릴 때만 취하는 운영이 맞습니다."
        )
    else:
        lines.append(
            f"일간 **{dm}** 은(는) {season} 월({month_br}) 기준 **{strength}** 기미입니다. "
            "식상으로 빼거나 재·관으로 흘려보내는 쪽이 실무에서 성과가 났습니다."
        )
    lines.append(
        f"오행 목{feats.get('목',0)} 화{feats.get('화',0)} 토{feats.get('토',0)} "
        f"금{feats.get('금',0)} 수{feats.get('수',0)} · 십신 {sh_txt}"
    )
    lines.append(
        f"관계 충{feats.get('충',0)} 합{feats.get('합',0)} 형{feats.get('형',0)} · "
        f"성별 {gender or '-'} · 대운 {meta.get('dayun_direction','-')}"
    )

    lines.append("")
    lines.append("### 기질·성격 (명식 기준)")
    tips = []
    if feats.get("상관") or feats.get("식신"):
        tips.append("표현·실행 욕구가 분명합니다. 말과 결과물로 판가름 나는 환경이 맞습니다.")
    if feats.get("편관") or feats.get("정관"):
        tips.append("책임·평가·조직 압력이 동기가 됩니다. 목표가 수치로 보이는 자리가 유리합니다.")
    if feats.get("편재") or feats.get("정재"):
        tips.append("기회 포착·현금 흐름에 민감합니다. 다만 충·형 해에는 과한 확장을 줄이세요.")
    if feats.get("편인") or feats.get("정인"):
        tips.append("학습·문서·자격으로 신뢰를 쌓는 타입입니다. 준비 없는 즉흥 승부수는 비추천입니다.")
    if feats.get("비견") or feats.get("겁재"):
        tips.append("자주성·경쟁심이 강합니다. 동업·보증은 역할과 지분을 문서로 고정하세요.")
    if not tips:
        tips.append("특정 십신이 치우치지 않습니다. 월지·대운 변화를 기준으로 역할 전환을 설계하세요.")
    for x in tips:
        lines.append(f"- {x}")

    life_cases = [c for c in (cases or []) if c.get("life")]
    lines.append("")
    lines.append("### 유사 실전 사례로 본 인생 패턴")
    if not life_cases:
        lines.append(
            "현재 매칭 중 생애 기록(직업·결혼·재물·건강)이 붙은 사례가 부족합니다. "
            "celebrity50 이 로드되면 결혼·직업·건강 연도가 함께 제시됩니다."
        )
    else:
        lines.append(
            "아래는 명식이 닮은 공개 사례의 **한글 요약**입니다. "
            "그 사람의 연·월을 그대로 따르라는 뜻이 아니라, "
            "같은 십신·대운 자리에서 어떤 종류의 일이 열렸는지 보는 참고입니다."
        )
        for i, c in enumerate(life_cases[:3], 1):
            block = format_life_markdown(
                c.get("life") or {},
                name=c.get("name") or f"사례{i}",
                similarity=float(c.get("similarity") or 0),
            )
            if block:
                lines.append("")
                lines.append(block)

    q = question or ""
    lines.append("")
    lines.append("### 이 사주에 대한 상담 결론")
    if any(k in q for k in ["결혼", "연애", "배우자"]):
        lines.append(
            "- 결혼·연애는 관(여)·재(남)이 세운·대운에서 살아나는 해를 창으로 보세요. "
            "유사 사례도 약혼·혼인·자녀 공시가 그런 구간에 몰리는 편입니다."
        )
    elif any(k in q for k in ["재물", "돈", "투자", "사업"]):
        lines.append(
            "- 재물은 재성·식상이 함께 움직이는 해에 매출·자산 이벤트가 겹칩니다. "
            "사례들도 한 방보다 역할 확장 후 수입 창구 증가 순이 많습니다."
        )
    elif any(k in q for k in ["직장", "이직", "승진", "직업", "진로"]):
        lines.append(
            "- 직업 전환은 관·인 또는 식상 트리거 해에 직함·사업자 변화가 붙습니다. "
            "유사 사례의 학력·직위 변동 연도를 내 달력에 옮겨 보세요."
        )
    elif any(k in q for k in ["건강"]):
        lines.append(
            "- 건강은 충·형 해에 과로·수술·사고 기록이 겹치는 사례가 있습니다. "
            "해당 세운에는 검진·수면·이동 일정을 먼저 고정하세요."
        )
    else:
        lines.append(
            "- 종합 흐름입니다. 유사 사례의 직업 전환 / 혼인·자녀 / 자산 이벤트 / 건강 이슈를 "
            "내 대운·세운표에 대응시키면 연도별 할 일이 됩니다."
        )

    if dayun:
        cur = None
        by = meta.get("birth_year")
        try:
            age = date.today().year - int(by)
            for d in dayun:
                if int(d.get("start_age", 0)) <= age <= int(d.get("end_age", 0)):
                    cur = d
                    break
        except Exception:
            cur = dayun[0] if dayun else None
        if cur:
            lines.append(
                f"- **현재 대운 추정:** {cur.get('ganzhi')} "
                f"({cur.get('start_age')}~{cur.get('end_age')}세, "
                f"{cur.get('start_year')}~{cur.get('end_year')}). "
                "이 구간 테마에 직장·관계 의사결정을 맞추세요."
            )

    lines.append("")
    lines.append(
        "※ 근거: 원국 강약·십신 + 대운·세운 트리거 + 유사 명식의 공개 실생애 기록. "
        "금액·질병명 확정이 아니라 시기와 선택의 패턴을 제시합니다."
    )
    return chr(10).join(lines)



@st.cache_resource
def get_store() -> RuleStore:
    return RuleStore()

@st.cache_resource
def get_cases():
    try:
        from saju_ml.case_store import get_case_store
        return get_case_store()
    except Exception:
        return None


def init_state():
    ss = st.session_state
    defaults = {
        "page": "home", "result": None, "chat": [],
        "profile_row": None, "profile_pillars": "", "profile_note": "", "profile_meta": {},
    }
    for k, v in defaults.items():
        ss.setdefault(k, v)


init_state()


def go(page: str):
    st.session_state.page = page
    st.rerun()


META_KEYS = (
    "gender", "dayun", "sewoon", "wolwoon", "ilwoon",
    "dayun_direction", "dayun_start_age", "birth_year", "wolwoon_list",
)


def extract_meta(data: Optional[dict]) -> dict:
    if not data:
        return {}
    return {k: data[k] for k in META_KEYS if data.get(k) is not None}


def run_analysis(row, pillars, note, question, chart_meta=None):
    feats = extract_features(row, include_hour=True)
    matched = get_store().query_by_saju(feats, top_k=8)
    try:
        interp = interpret(feats, matched, question or "인생 전체 흐름", row=row)
    except TypeError:
        interp = interpret(feats, matched, question or "인생 전체 흐름")
    meta = chart_meta or {}
    cases = list(interp.get("cases") or [])
    # 프리미엄 엔진 (Saju API interpret 전량 + 실전 단정형)
    api_payload = None
    if isinstance(chart_meta, dict):
        api_payload = chart_meta.get("api_payload") or chart_meta.get("_api_payload")
    if not api_payload and isinstance(row, dict):
        api_payload = row.get("_api_payload")
    if not api_payload:
        try:
            from saju_ml.saju_api_client import LAST_PAYLOAD
            api_payload = LAST_PAYLOAD
        except Exception:
            api_payload = None
    try:
        consult = build_premium_consultation(feats, row, meta, cases, question, api_payload=api_payload)
        sections = list(consult.get("sections") or [])
    except Exception as e_prem:
        try:
            consult = build_classical_consultation(feats, row, meta, cases, question)
            sections = list(consult.get("sections") or [])
            sections.insert(0, {"title": "알림", "body": f"프리미엄 엔진 보조 전환: {e_prem}"})
        except Exception as e:
            try:
                consult = build_consultation(feats, row, meta, cases, question)
                sections = list(consult.get("sections") or [])
                sections.insert(0, {"title": "알림", "body": f"고전 엔진 보조 전환: {e}"})
            except Exception as e2:
                sections = [{"title": "상담 엔진", "body": f"풀이 오류: {e_prem} / {e} / {e2}"}]
    timing = analyze_timing(
        row.get("day_stem") or feats.get("일간") or "甲",
        meta.get("gender") or row.get("gender") or "남",
        meta, question, feats,
    )
    sections.append({"title": "보강 · 세운/대운 트리거 체크", "body": timing})
    return {
        "feats": feats, "matched": matched, "sections": sections,
        "topic": interp.get("topic", ""), "cases": cases,
        "pillars": pillars, "note": note, "question": question or "", "row": row,
        "gender": meta.get("gender") or row.get("gender") or "",
        "dayun": meta.get("dayun") or [], "sewoon": meta.get("sewoon") or [],
        "wolwoon": meta.get("wolwoon") or "", "ilwoon": meta.get("ilwoon") or "",
        "wolwoon_list": meta.get("wolwoon_list") or [],
        "dayun_direction": meta.get("dayun_direction") or "",
        "dayun_start_age": meta.get("dayun_start_age"),
        "birth_year": meta.get("birth_year") or row.get("birth_year") or "",
        "api_payload": api_payload if isinstance(api_payload, dict) else meta.get("api_payload"),
    }


def nav_bar():
    st.markdown("<h2 style='text-align:center;color:#6B4EFF;margin:0 0 0.6rem'>사주 ML 상담</h2>", unsafe_allow_html=True)
    pages = [("home", "홈"), ("birth", "출생"), ("pillars", "팔자"), ("result", "결과"), ("qlist", "질문"), ("chat", "채팅")]
    cols = st.columns(6)
    for i, (key, lab) in enumerate(pages):
        typ = "primary" if st.session_state.page == key else "secondary"
        if cols[i].button(lab, use_container_width=True, type=typ, key=f"nav_{key}"):
            go(key)
    st.divider()




def render_myeongshik(row, feats):
    """사주매니아형 다크 컬러 명식: 時日月年 + 십신 + 지장간 + 12운성 + 납음 + 신살"""
    order = [
        ("時", row.get("hour_stem"), row.get("hour_branch")),
        ("日", row.get("day_stem"), row.get("day_branch")),
        ("月", row.get("month_stem"), row.get("month_branch")),
        ("年", row.get("year_stem"), row.get("year_branch")),
    ]
    dm = row.get("day_stem") or feats.get("일간") or "甲"
    ybr = row.get("year_branch") or ""

    def cell_stem(stem):
        sc = STEM_COLOR.get(stem, "#444")
        return (
            f"<td style='background:{sc};color:#fff;font-size:1.6rem;font-weight:800;"
            f"padding:12px 6px;text-shadow:0 1px 2px #000'>{stem}</td>"
        )

    def cell_br(br):
        bg = BRANCH_BG.get(br, "#333")
        fg = BRANCH_FG.get(br, "#fff")
        return (
            f"<td style='background:{bg};color:{fg};font-size:1.6rem;font-weight:800;"
            f"padding:12px 6px'>{br}</td>"
        )

    heads = "".join(f"<th>{lab}</th>" for lab, _, _ in order)
    row_sh, row_st, row_br, row_hid, row_yun, row_nay, row_sin = [], [], [], [], [], [], []
    for lab, stem, branch in order:
        stem = stem or "?"
        branch = branch or "?"
        hs = "主" if lab == "日" else (shishen_of(dm, stem) if stem in STEMS else "-")
        # 지지 본기 십신
        hid0 = (hidden_str(branch)[:1] if branch in BRANCHES else "?")
        hb = shishen_of(dm, hid0) if hid0 in STEMS else "-"
        ys = yunseong(dm, branch) if branch in BRANCHES else "-"
        ny = nayin_str(stem, branch)
        ss = "·".join(sinsal_list(ybr, dm, branch)) or "-"
        row_sh.append(f"<td style='color:#a5b4fc;font-size:0.85rem'>{hs}<br/><span style='color:#94a3b8'>{hb}</span></td>")
        row_st.append(cell_stem(stem))
        row_br.append(cell_br(branch))
        row_hid.append(f"<td style='font-size:0.8rem;color:#cbd5e1'>{hidden_str(branch)}</td>")
        row_yun.append(f"<td style='font-size:0.8rem;color:#fde68a'>{ys}</td>")
        row_nay.append(f"<td style='font-size:0.75rem;color:#86efac'>{ny}</td>")
        row_sin.append(f"<td style='font-size:0.75rem;color:#f9a8d4'>{ss}</td>")

    html = (
        "<div class='saju-card'><div class='saju-title'>사주 명식</div>"
        "<table class='saju-table'>"
        f"<tr>{heads}</tr>"
        f"<tr>{''.join(row_sh)}</tr>"
        f"<tr>{''.join(row_st)}</tr>"
        f"<tr>{''.join(row_br)}</tr>"
        f"<tr>{''.join(row_hid)}</tr>"
        f"<tr>{''.join(row_yun)}</tr>"
        f"<tr>{''.join(row_nay)}</tr>"
        f"<tr>{''.join(row_sin)}</tr>"
        "</table>"
        f"<p class='muted' style='text-align:center;margin:8px 0 0'>"
        f"木{feats.get('목',0)} 火{feats.get('화',0)} 土{feats.get('토',0)} "
        f"金{feats.get('금',0)} 水{feats.get('수',0)} · "
        f"충{feats.get('충',0)} 합{feats.get('합',0)} 형{feats.get('형',0)} · "
        f"{feats.get('강약','')} · {feats.get('계절','')}</p></div>"
    )
    st.markdown(html, unsafe_allow_html=True)


def render_dayun_board(dayun: list, current_age: int | None = None):
    """화려한 대운 가로표 (사주매니아 스타일)"""
    if not dayun:
        return
    cells = []
    for d in dayun[:10]:
        gz = d.get("ganzhi") or "??"
        stem, br = (gz[0], gz[1]) if len(gz) >= 2 else ("?", "?")
        sc = STEM_COLOR.get(stem, "#444")
        bg = BRANCH_BG.get(br, "#333")
        fg = BRANCH_FG.get(br, "#fff")
        age0, age1 = d.get("start_age"), d.get("end_age")
        y0, y1 = d.get("start_year"), d.get("end_year")
        mark = ""
        try:
            if current_age is not None and int(age0) <= int(current_age) <= int(age1):
                mark = "outline:2px solid #fbbf24;"
        except Exception:
            pass
        cells.append(
            f"<td style='padding:6px;{mark}'>"
            f"<div style='font-size:0.7rem;color:#a5b4fc'>{age0}-{age1}</div>"
            f"<div style='background:{sc};color:#fff;font-weight:800;padding:6px'>{stem}</div>"
            f"<div style='background:{bg};color:{fg};font-weight:800;padding:6px'>{br}</div>"
            f"<div style='font-size:0.7rem;color:#94a3b8'>{y0}-{y1}</div></td>"
        )
    st.markdown(
        "<div class='saju-card'><div class='saju-title'>대운</div>"
        f"<table class='saju-table'><tr>{''.join(cells)}</tr></table></div>",
        unsafe_allow_html=True,
    )



def page_home():
    nav_bar()

    with st.expander("⚡ Saju API 실시간 연동 (권장)", expanded=not bool(get_api_key())):
        st.caption(
            f"API: `{get_api_base()}` · 무료 100회/일 · "
            "키가 있으면 출생 입력 시 **실시간 calculate+interpret** 결과를 받아 "
            "명식·대운에 반영합니다. 없으면 korean-saju 로컬 엔진을 씁니다."
        )
        cur = get_api_key()
        st.write("현재 키: " + ("설정됨 ✅ (" + cur[:12] + "...)" if cur else "없음 ❌"))
        k_in = st.text_input("API 키 (sajuapi_free_...)", value=cur, type="password", key="saju_key_in")
        c1, c2 = st.columns(2)
        if c1.button("키 저장", use_container_width=True):
            save_api_key(k_in)
            st.success("저장했습니다. 출생 정보로 다시 계산하세요.")
            st.rerun()
        email = st.text_input("무료 키 발급 이메일", key="saju_email_in", placeholder="you@example.com")
        if c2.button("무료 키 발급", use_container_width=True):
            if not email or "@" not in email:
                st.error("이메일을 입력하세요.")
            else:
                with st.spinner("키 발급 중..."):
                    res = create_free_key(email)
                if res.get("api_key") or res.get("key"):
                    st.success("키 발급·저장 완료")
                    st.rerun()
                else:
                    st.warning(f"발급 응답: {res}")
        st.markdown(
            "발급 방법 — **앱에서 이메일 입력 후 [무료 키 발급] 버튼**을 누르는 것이 가장 쉽습니다.\n\n"
            "Windows CMD 한 줄:\n\n"
            "```\n"
            "curl -X POST https://saju-api.pages.dev/api/v1/keys/create -H \"Content-Type: application/json\" -d \"{\\\"email\\\":\\\"you@example.com\\\"}\"\n"
            "```\n\n"
            "PowerShell:\n\n"
            "```\n"
            "Invoke-RestMethod -Method Post -Uri https://saju-api.pages.dev/api/v1/keys/create -ContentType application/json -Body '{\"email\":\"you@example.com\"}'\n"
            "```"
        )

    st.markdown(
        "<div style='text-align:center;padding:0.5rem 0 1rem'>"
        "<h1 style='margin:0.2rem 0'>운명을 데이터로 읽다</h1>"
        "<p class='muted'>명식 · 대운/세운 · 실전사례 크로스체크</p></div>",
        unsafe_allow_html=True,
    )
    with st.container(border=True):
        st.markdown("### 출생 정보로 계산")
        st.caption("성별·생년월일·시간·출생지로 사주와 대운을 계산합니다.")
        if st.button("출생 정보로 시작", type="primary", use_container_width=True):
            go("birth")
    st.write("")
    with st.container(border=True):
        st.markdown("### 팔자 직접 입력")
        st.caption("이미 아는 사주 8자를 넣고 동일 엔진으로 분석합니다.")
        if st.button("직접 입력으로 시작", use_container_width=True):
            go("pillars")


def page_birth():
    nav_bar()
    st.markdown("### 출생 정보")
    with st.container(border=True):
        cal = st.radio("달력", ["양력", "음력"], horizontal=True)
        gender = st.radio("성별", ["남", "여"], horizontal=True, index=0)
        birth = st.date_input("생년월일", date(1978, 3, 22), date(1920, 1, 1), date(2024, 12, 31))
        is_leap = st.checkbox("윤달") if cal == "음력" else False
        h1, h2 = st.columns(2)
        hour = h1.selectbox("출생 시", list(range(24)), index=6)
        minute = h2.selectbox("분", list(range(0, 60, 5)), index=6)
        country = st.selectbox("국가", COUNTRY_LIST, 0)
        dc = COUNTRY_DEFAULT_CITY.get(country, "서울")
        city = st.selectbox("도시", CITY_LIST, CITY_LIST.index(dc) if dc in CITY_LIST else 0)
        use_tst = st.checkbox("진태양시 보정", True)
        question = st.text_input("질문 (선택)", placeholder="예: 재물 규모와 시기, 진로가 궁금해요")

    if st.button("사주 계산 + 분석", type="primary", use_container_width=True):
        try:
            bi = build_birth_input(
                year=birth.year, month=birth.month, day=birth.day,
                hour=int(hour), minute=int(minute),
                calendar="lunar" if cal == "음력" else "solar",
                is_leap_month=is_leap,
                country=country, city=city,
                use_true_solar_time=use_tst,
                gender=gender,
            )
            chart = calculate_chart(bi)
            row = chart.as_feature_row()
            g = getattr(chart, "gender", None) or gender
            by = getattr(chart, "birth_year", None) or birth.year
            dayun = getattr(chart, "dayun", None) or []
            direction = getattr(chart, "dayun_direction", "") or ""
            age0 = getattr(chart, "dayun_start_age", None)
            sewoon = getattr(chart, "sewoon", None) or []
            wol = getattr(chart, "wolwoon", None) or ""
            il = getattr(chart, "ilwoon", None) or ""
            if not dayun:
                direction, age0, dayun = compute_dayun(
                    chart.year_stem, chart.month_stem, chart.month_branch, g, int(by), start_age=5.0, n=10,
                )
            if not sewoon:
                sewoon = compute_sewoon(int(by))
            wol_list = compute_wolwoon_year(date.today().year)
            if not wol and wol_list:
                wol = wol_list[(date.today().month - 1) % 12]["ganzhi"]
            meta = {
                "gender": g, "dayun": dayun, "sewoon": sewoon,
                "wolwoon": wol, "ilwoon": il, "wolwoon_list": wol_list,
                "dayun_direction": direction, "dayun_start_age": age0, "birth_year": int(by),
            }
            if isinstance(row, dict) and row.get("_api_payload"):
                meta["api_payload"] = row.get("_api_payload")
            pt = pillars_text_of(chart)
            data = run_analysis(row, pt, getattr(chart, "note", ""), question, chart_meta=meta)
            if meta.get("api_payload"):
                data["api_payload"] = meta["api_payload"]
            st.session_state.result = data
            st.session_state.profile_row = row
            st.session_state.profile_pillars = pt
            st.session_state.profile_note = getattr(chart, "note", "")
            st.session_state.profile_meta = meta
            go("result")
        except Exception as e:
            st.error(f"오류: {e}")


def page_pillars():
    nav_bar()
    st.markdown("### 팔자 직접 입력")
    with st.container(border=True):
        pairs = [
            ("년주", "ys", "yb", 4, 6),
            ("월주", "ms", "mb", 1, 3),
            ("일주", "ds", "db", 9, 7),
            ("시주", "hs", "hb", 1, 3),
        ]
        vals = {}
        for label, sk, bk, si, bi in pairs:
            st.markdown(f"**{label}**")
            a, b = st.columns(2)
            vals[sk] = a.selectbox(f"{label} 천간", STEMS, index=si, format_func=lambda x: f"{x} ({STEM_KR.get(x, '')})", key=sk)
            vals[bk] = b.selectbox(f"{label} 지지", BRANCHES, index=bi, format_func=lambda x: f"{x} ({BRANCH_KR.get(x, '')})", key=bk)
        preview = f"{vals['ys']}{vals['yb']} {vals['ms']}{vals['mb']} {vals['ds']}{vals['db']} {vals['hs']}{vals['hb']}"
        st.info(f"입력 사주: **{preview}**")
        gender_p = st.radio("성별", ["남", "여"], horizontal=True, key="pgender")
        byear = st.number_input("출생 연도 (대운·세운용)", 1920, 2024, 1978, 1)
        question = st.text_input("질문 (선택)", placeholder="예: 이직·결혼 시기", key="pq")

    if st.button("분석 실행", type="primary", use_container_width=True):
        try:
            row = dict(
                year_stem=vals["ys"], year_branch=vals["yb"],
                month_stem=vals["ms"], month_branch=vals["mb"],
                day_stem=vals["ds"], day_branch=vals["db"],
                hour_stem=vals["hs"], hour_branch=vals["hb"],
                gender=gender_p, birth_year=str(int(byear)),
            )
            direction, age0, dayun = compute_dayun(vals["ys"], vals["ms"], vals["mb"], gender_p, int(byear))
            sewoon = compute_sewoon(int(byear))
            wol_list = compute_wolwoon_year(date.today().year)
            wol = wol_list[(date.today().month - 1) % 12]["ganzhi"]
            il_gz = "-"
            try:
                from saju_ml.chart_calculator import compute_wolwoon_ilwoon
                _, il_gz = compute_wolwoon_ilwoon(vals["ds"])
            except Exception:
                pass
            meta = {
                "gender": gender_p, "dayun": dayun, "sewoon": sewoon,
                "wolwoon": wol, "ilwoon": il_gz, "wolwoon_list": wol_list,
                "dayun_direction": direction, "dayun_start_age": age0, "birth_year": int(byear),
            }
            data = run_analysis(row, preview, "직접 입력", question, chart_meta=meta)
            st.session_state.result = data
            st.session_state.profile_row = row
            st.session_state.profile_pillars = preview
            st.session_state.profile_note = "직접 입력"
            st.session_state.profile_meta = meta
            go("result")
        except Exception as e:
            st.error(f"분석 오류: {e}")



def format_api_yongsin(yong) -> str:
    """Saju API 용신 응답을 한글 카드 문장으로만 표시 (dict dump 금지)."""
    if yong is None:
        return ""
    if isinstance(yong, str):
        s = yong.strip()
        # dict-like string from bad str()
        if s.startswith("{") and "용신" in s:
            try:
                import ast
                yong = ast.literal_eval(s)
            except Exception:
                return s
        else:
            return s
    if not isinstance(yong, dict):
        return str(yong)

    # common keys from saju-api interpret
    strength = yong.get("일간강약") or yong.get("strength_label") or yong.get("strength") or ""
    scores = yong.get("강약점수") or yong.get("strength_score") or {}
    yong_el = yong.get("용신") or yong.get("useful_element_label") or yong.get("useful_element") or ""
    xi = yong.get("희신") or yong.get("favored_element_label") or yong.get("favored_element") or ""
    ji = yong.get("기신") or yong.get("avoid_element_label") or yong.get("avoid_element") or ""
    desc = yong.get("설명") or yong.get("summary") or yong.get("description") or ""
    rel = yong.get("오행관계") or {}

    lines = []
    if strength or scores:
        sc = ""
        if isinstance(scores, dict) and scores:
            sc = " · ".join(f"{k} {v}" for k, v in scores.items())
            sc = f" ({sc})" if sc else ""
        lines.append(f"**일간 강약:** {strength or '-'}{sc}")
    if yong_el:
        lines.append(f"**용신:** {yong_el}")
    if xi:
        lines.append(f"**희신:** {xi}")
    if ji:
        lines.append(f"**기신(주의):** {ji}")
    if isinstance(rel, dict) and rel:
        order = ["비겁", "식상", "재성", "관성", "인성"]
        parts = [f"{k}→{rel[k]}" for k in order if k in rel]
        parts += [f"{k}→{v}" for k, v in rel.items() if k not in order]
        if parts:
            lines.append("**십성 오행:** " + " · ".join(parts))
    if desc:
        lines.append("")
        lines.append(str(desc).strip())
    return "\n".join(lines) if lines else ""


def page_result():
    nav_bar()
    data = st.session_state.result
    if not data:
        st.warning("분석 결과가 없습니다.")
        if st.button("출생정보로"):
            go("birth")
        return

    feats = data["feats"]
    row = data.get("row") or {}
    gender = data.get("gender") or ""
    st.markdown(
        f"<div class='banner'><div class='pillars'>{data.get('pillars','')}</div>"
        f"<div class='muted'>성별 {gender or '-'} · {data.get('note','')}</div></div>",
        unsafe_allow_html=True,
    )
    st.markdown("#### 사주 명식")
    render_myeongshik(row, feats)

    dayun = data.get("dayun") or []
    direction = data.get("dayun_direction") or ""
    age0 = data.get("dayun_start_age")
    st.markdown(f"#### 대운 ({direction or '-'} · 시작 약 {age0 if age0 is not None else '-'}세)")
    cur_age = None
    try:
        by = data.get("birth_year") or (data.get("row") or {}).get("birth_year")
        if by:
            cur_age = date.today().year - int(by)
    except Exception:
        cur_age = None
    if dayun:
        render_dayun_board(dayun, cur_age)
    else:
        st.caption("대운 없음 — 성별·출생연도를 넣고 다시 계산하세요.")

    sewoon = data.get("sewoon") or []
    if sewoon:
        st.markdown("#### 세운 (연운)")
        st.markdown("".join(
            f"<span class='chip'>{s['year']} {s['ganzhi']}{'★' if s.get('current') else ''}</span>"
            for s in sewoon
        ), unsafe_allow_html=True)

    wol_list = data.get("wolwoon_list") or []
    if wol_list:
        st.markdown(f"#### {date.today().year}년 월운")
        st.dataframe(
            pd.DataFrame([{"월": f"{w['month']}월", "간지": w["ganzhi"]} for w in wol_list]).T,
            use_container_width=True, hide_index=True,
        )

    m1, m2, m3 = st.columns(3)
    m1.metric("월운", data.get("wolwoon") or "-")
    m2.metric("일운", data.get("ilwoon") or "-")
    m3.metric("일간", f"{feats.get('일간')} ({feats.get('일간_오행')})")

    
    api_payload = None
    if isinstance(data.get("api_payload"), dict):
        api_payload = data["api_payload"]
    elif isinstance((st.session_state.profile_meta or {}), dict) and st.session_state.profile_meta.get("api_payload"):
        api_payload = st.session_state.profile_meta.get("api_payload")
    elif isinstance((data.get("row") or {}), dict) and data["row"].get("_api_payload"):
        api_payload = data["row"]["_api_payload"]
    else:
        try:
            from saju_ml.saju_api_client import LAST_PAYLOAD
            if LAST_PAYLOAD:
                api_payload = LAST_PAYLOAD
        except Exception:
            pass
    # chart note may carry engine
    if api_payload:
        with st.expander("🌐 Saju API 실시간 해석", expanded=True):
            st.caption("Saju API interpret 응답 (키 연동 시)")
            # 1) 용신 카드만 상단 노출 (dict dump 금지)
            yong = api_payload.get("yongsin") or api_payload.get("yongshin")
            # interpret 중첩에도 용신이 있을 수 있음
            inter = api_payload.get("interpret") or {}
            if not yong and isinstance(inter, dict):
                yong = inter.get("yongsin") or inter.get("yongshin") or inter.get("yongshin")
            yong_txt = format_api_yongsin(yong)
            if yong_txt:
                st.markdown("#### 용신 · 강약 (Saju API)")
                st.markdown(yong_txt)
            # 2) 짧은 해석 문장만 (있으면)
            summ = api_payload.get("summary") or api_payload.get("interpretation")
            if isinstance(summ, str) and summ.strip() and len(summ.strip()) < 800:
                st.markdown(summ.strip())
            elif isinstance(inter, dict):
                s2 = inter.get("summary") or inter.get("overview")
                if isinstance(s2, str) and s2.strip() and len(s2.strip()) < 800:
                    st.markdown(s2.strip())
            # 3) 원문 JSON 은 접은 상태
            with st.expander("API JSON 원문 (접기)", expanded=False):
                st.json({k: v for k, v in api_payload.items() if k not in ("chart_dict", "_api_payload")})

    tab1, tab2, tab3 = st.tabs(["선생 풀이", "실전 사례", "학습 규칙"])
    with tab1:
        if data.get("question"):
            st.markdown(f"**질문:** {data['question']}")
        for sec in data.get("sections") or []:
            with st.container(border=True):
                st.markdown(f"**{sec['title']}**\n\n{sec['body']}")
    with tab2:
        cases = data.get("cases") or []
        my_pillars = data.get("pillars") or ""
        my_dm = feats.get("일간") or row.get("day_stem") or ""
        my_dir = data.get("dayun_direction") or ""
        my_dayun = data.get("dayun") or []
        if not cases:
            st.info("유사 실전 사례가 없습니다. data/cases 대회 JSON이 있으면 자동 매칭됩니다.")
        else:
            st.caption(f"공개 실전·대회 차트 {len(cases)}건 매칭 (유사도 순) · 내 사주와 나란히 비교")
            # 내 사주 요약 카드
            with st.container(border=True):
                st.markdown("**내 사주 (기준)**")
                st.markdown(f"명식 `{my_pillars}` · 일간 **{my_dm}** · 대운 {my_dir or '-'}")
                if my_dayun:
                    chips = " · ".join(
                        f"{d.get('start_age')}~{d.get('end_age')}세 {d.get('ganzhi')}"
                        for d in my_dayun[:4]
                    )
                    st.caption(f"대운 앞구간: {chips}")

            for i, c in enumerate(cases):
                sim = c.get("similarity", 0)
                c_pillars = c.get("pillars_text") or ""
                c_dm = c.get("day_master") or ""
                c_gender = c.get("gender") or "-"
                c_when = c.get("datetime") or "-"
                c_src = f"{c.get('contest', '')} / {c.get('source_file', '')}"
                title = f"사례 {i+1} · 유사도 {sim:.0%} · {c_pillars}"
                with st.expander(title, expanded=(i == 0)):
                    # 비교 표
                    left, right = st.columns(2)
                    with left:
                        st.markdown("**내 사주**")
                        st.markdown(f"`{my_pillars}`")
                        st.caption(f"일간 {my_dm} · 대운 {my_dir or '-'}")
                    with right:
                        st.markdown("**유사 사례**")
                        st.markdown(f"`{c_pillars}`")
                        st.caption(f"일간 {c_dm} · 성별 {c_gender}")

                    st.markdown(
                        f"출처: `{c_src}`  ·  출생/기록: `{c_when}`  ·  ID: `{c.get('id', '')}`"
                    )

                    # 대운 포맷 (JSON 원문 금지)
                    c_dayun = c.get("dayun") or []
                    if c_dayun:
                        st.markdown("**사례 대운 (앞구간)**")
                        rows = []
                        for d in c_dayun[:5]:
                            if not isinstance(d, dict):
                                continue
                            gz = d.get("ganzhi") or d.get("gz") or "?"
                            sa = d.get("start_age", d.get("age_start", "?"))
                            ea = d.get("end_age", d.get("age_end", "?"))
                            sy = d.get("start_year", d.get("year_start", ""))
                            ey = d.get("end_year", d.get("year_end", ""))
                            year_txt = f"{sy}-{ey}" if sy != "" else "-"
                            rows.append({"간지": gz, "나이": f"{sa}-{ea}", "연도": year_txt})
                        if rows:
                            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
                        # 내 대운과 한 줄 비교
                        if my_dayun:
                            mine = ", ".join(f"{d.get('ganzhi')}" for d in my_dayun[:3])
                            theirs = ", ".join(
                                str((d.get("ganzhi") or d.get("gz") or "?"))
                                for d in c_dayun[:3] if isinstance(d, dict)
                            )
                            st.caption(f"대운 비교 · 나: {mine}  /  사례: {theirs}")

                    life = c.get("life") or {}
                    if life:
                        st.markdown("**이 사례의 실생애 기록 (한글 요약·비교용)**")
                        st.markdown(format_life_markdown(
                            life,
                            name=c.get("name") or "",
                            similarity=float(c.get("similarity") or 0),
                        ))
                        st.info(
                            "공개 사례 요약입니다. 연도를 그대로 따르지 말고, "
                            "내 대운·세운에서 같은 문이 열리는지 비교하세요."
                        )
                    else:
                        st.warning(
                            "대회 명식만 있고 직업·결혼·재물·건강 결과 기록은 없습니다. "
                            "생애 기록이 있는 유명인 사례를 함께 보세요."
                        )
                    st.success(
                        f"유사도 {sim:.0%} — 명식 구조 유사. "
                        "생애 기록이 있으면 결혼·직업·재물·건강 시점을 직접 대조하세요."
                    )
    with tab3:
        matched = data.get("matched") or []
        if not matched:
            st.caption("매칭 규칙 없음 — 파이프라인 학습 후 채워집니다.")
        else:
            st.dataframe(
                pd.DataFrame([
                    {"전건": " + ".join(r.get("antecedents", [])), "후건": " + ".join(r.get("consequents", [])),
                     "신뢰도": round(float(r.get("confidence", 0)), 3), "리프트": round(float(r.get("lift", 0)), 3)}
                    for r in matched
                ]),
                use_container_width=True, hide_index=True,
            )

    st.divider()
    st.markdown("##### 이어서 질문")
    cols = st.columns(2)
    for i, (_, q) in enumerate(FAQ_LIST[:6]):
        if cols[i % 2].button(q, key=f"rq_{i}", use_container_width=True):
            row2 = data.get("row") or st.session_state.profile_row
            if row2:
                meta = extract_meta(data) or st.session_state.profile_meta or {}
                st.session_state.result = run_analysis(row2, data["pillars"], data.get("note", ""), q, chart_meta=meta)
                st.rerun()
    if st.button("채팅으로 더 물어보기", type="primary", use_container_width=True):
        go("chat")




def page_qlist():
    """상담 질문 리스트 탭 — QA 데이터셋 + 슬롯 입력 + 채팅 연계."""
    nav_bar()
    st.markdown("### 상담 질문 리스트")
    st.caption(
        "질문을 고른 뒤 **추가 정보를 입력**하면 그 내용이 반영된 답변을 받을 수 있습니다. "
        "「채팅으로 보내기」를 누르면 사주 풀이와 함께 이어서 상담합니다."
    )
    cats = ["전체"] + list_categories()
    c1, c2 = st.columns([1, 3])
    with c1:
        cat = st.selectbox("카테고리", cats, index=0)
        kw = st.text_input("검색", placeholder="예: 재회, 이직, 대출")
    items = list_questions(None if cat == "전체" else cat)
    if kw.strip():
        k = kw.strip()
        items = [
            it for it in items
            if k in (it.get("question") or "")
            or k in (it.get("category") or "")
            or any(k in (v or "") for v in (it.get("question_variants") or []))
        ]
    st.write(f"총 **{len(items)}**개 질문")
    pillars = st.session_state.profile_pillars or (st.session_state.result or {}).get("pillars", "")
    meta = st.session_state.profile_meta or {}
    if st.session_state.result:
        meta = {
            **meta,
            "sewoon": (st.session_state.result or {}).get("sewoon") or meta.get("sewoon"),
            "dayun": (st.session_state.result or {}).get("dayun") or meta.get("dayun"),
        }

    for it in items:
        qid = it.get("id") or it.get("question")
        title = f"[{it.get('category','')}] {it.get('question','')}"
        with st.expander(title, expanded=False):
            st.markdown(f"**의도:** {it.get('intent') or '-'}")
            variants = it.get("question_variants") or []
            if variants:
                st.caption("비슷한 질문: " + " · ".join(variants[:4]))
            slots = it.get("required_slots") or []
            slot_answers = {}
            if slots:
                st.markdown("**추가 정보 입력** (알수록 답이 구체해집니다)")
                for i, s in enumerate(slots):
                    slot_answers[s] = st.text_input(s, key=f"ql_slot_{qid}_{i}", placeholder=f"{s}을(를) 적어 주세요")
            blob = st.text_area(
                "한 번에 적기 (선택)",
                key=f"ql_blob_{qid}",
                placeholder="예: 현재 소득 구조: 직장 월급\n저축/부채: 저축 있음, 부채 없음",
                height=80,
            )
            if blob.strip():
                slot_answers.update(parse_slot_blob(blob, slots))
            # drop empty
            slot_answers = {k: v for k, v in slot_answers.items() if (v or "").strip()}
            body = render_sample_with_saju(it, pillars=pillars, meta=meta, slot_answers=slot_answers or None)
            st.markdown(body)
            b1, b2, b3 = st.columns(3)
            if b1.button("입력 반영 답변 새로고침", key=f"ref_{qid}", use_container_width=True):
                st.session_state[f"ql_show_{qid}"] = body
                st.rerun()
            if b2.button("채팅으로 이 질문 보내기", key=f"send_{qid}", use_container_width=True):
                st.session_state["_chat_q"] = it.get("question") or title
                st.session_state["_chat_slots"] = slot_answers
                st.session_state["_chat_qa_id"] = qid
                go("chat")
            if b3.button("답변 보관", key=f"keep_{qid}", use_container_width=True):
                st.session_state.setdefault("qa_saved", [])
                st.session_state.qa_saved.append({"q": it.get("question"), "a": body, "slots": slot_answers})
                st.success("보관했습니다.")
    if st.session_state.get("qa_saved"):
        st.divider()
        st.markdown("#### 보관한 답변")
        for row in st.session_state.qa_saved[-5:]:
            st.markdown(f"**{row.get('q')}**")
            st.markdown(row.get("a") or "")



def page_chat():
    nav_bar()
    st.markdown("### 사주 ML 봇")
    if not st.session_state.profile_pillars and not st.session_state.result:
        st.info("먼저 출생정보 또는 팔자입력에서 사주를 등록하세요.")
        if st.button("홈으로", use_container_width=True):
            go("home")
        return
    pillars = st.session_state.profile_pillars or (st.session_state.result or {}).get("pillars", "")
    st.caption(f"등록 사주: {pillars}")
    if not st.session_state.chat:
        st.session_state.chat = [{
            "role": "assistant",
            "text": (
                f"사주 **{pillars}** 기준으로 상담을 시작합니다.\n\n"
                "한 번에 한 가지씩 구체적으로 물어봐 주세요. "
                "추가 정보(소득·관계 기간 등)를 알려 주시면 그 내용까지 반영해 답합니다."
            ),
        }]
    for msg in st.session_state.chat:
        with st.chat_message(msg["role"]):
            st.markdown(msg["text"])

    # --- 슬롯 추가 입력 패널 (직전 QA 매칭이 있을 때) ---
    pending = st.session_state.get("qa_pending")
    if pending:
        st.markdown("---")
        st.markdown("#### 추가 정보 입력 → 답변 다시 받기")
        st.caption(f"연결된 질문: {pending.get('question') or ''}")
        slots = pending.get("slots") or []
        filled = {}
        cols = st.columns(2)
        for i, s in enumerate(slots):
            filled[s] = cols[i % 2].text_input(s, key=f"chat_slot_{pending.get('id')}_{i}")
        blob = st.text_area(
            "한 번에 적기",
            key=f"chat_blob_{pending.get('id')}",
            placeholder="예: 저축/부채: 저축 월 50만, 부채 없음\n투자 경험: 적음",
            height=90,
        )
        if st.button("입력 반영해 답변 다시 받기", type="primary", use_container_width=True):
            if blob.strip():
                filled.update(parse_slot_blob(blob, slots))
            filled = {k: v for k, v in filled.items() if (v or "").strip()}
            meta = st.session_state.profile_meta or {}
            prev = st.session_state.result or {}
            reply_meta = {
                "sewoon": prev.get("sewoon") or meta.get("sewoon") or [],
                "dayun": prev.get("dayun") or meta.get("dayun") or [],
                "gender": meta.get("gender") or "",
                "day_stem": (prev.get("feats") or {}).get("일간") or meta.get("day_stem"),
            }
            # 사주 본문 + QA 재생성
            q = pending.get("question") or ""
            row = prev.get("row") or st.session_state.profile_row
            base = ""
            if row:
                try:
                    data = run_analysis(row, pillars, st.session_state.profile_note, q, chart_meta=meta)
                    base = build_teacher_reply(
                        q, data.get("sections") or [], data.get("cases") or [], reply_meta, pillars,
                    )
                    st.session_state.result = data
                except Exception as e:
                    base = f"(사주 재계산 일부 생략: {e})"
            qa_part = render_sample_with_saju(
                pending.get("item") or {},
                pillars=pillars,
                meta=reply_meta,
                slot_answers=filled,
            )
            final = (base + "\n\n---\n\n" if base else "") + qa_part
            st.session_state.chat.append({
                "role": "user",
                "text": "추가 정보: " + ", ".join(f"{k}={v}" for k, v in filled.items()) if filled else "추가 정보 없이 재요청",
            })
            st.session_state.chat.append({"role": "assistant", "text": final})
            st.session_state.qa_pending = {
                **pending,
                "last_slots": filled,
            }
            st.rerun()

    if len(st.session_state.chat) < 6:
        fcols = st.columns(2)
        for i, q in enumerate(["결혼 시기", "재물·투자 시기", "이직·승진", "올해 건강"]):
            if fcols[i % 2].button(q, key=f"cq_{i}", use_container_width=True):
                st.session_state["_chat_q"] = q

    # 질문 탭에서 넘어온 슬롯
    preset_slots = st.session_state.pop("_chat_slots", None)

    q = st.session_state.pop("_chat_q", None) or st.chat_input("예: 내년 결혼 진행해도 될까?")
    if q:
        st.session_state.chat.append({"role": "user", "text": q})
        row = (st.session_state.result or {}).get("row") or st.session_state.profile_row
        if row:
            try:
                prev = st.session_state.result or {}
                meta = extract_meta(prev) or (st.session_state.profile_meta or {})
                with st.spinner("질문에 맞춰 풀이 중..."):
                    data = run_analysis(row, pillars, st.session_state.profile_note, q, chart_meta=meta)
                reply_meta = {
                    "sewoon": data.get("sewoon") or compute_sewoon() or meta.get("sewoon") or [],
                    "dayun": data.get("dayun") or meta.get("dayun") or [],
                    "wolwoon": data.get("wolwoon") or meta.get("wolwoon"),
                    "wolwoon_list": data.get("wolwoon_list") or [],
                    "day_stem": (data.get("feats") or {}).get("일간") or (row or {}).get("day_stem"),
                    "gender": meta.get("gender") or (st.session_state.profile_meta or {}).get("gender") or row.get("gender") or "",
                }
                reply = build_teacher_reply(
                    q,
                    data.get("sections") or [],
                    data.get("cases") or [],
                    reply_meta,
                    pillars,
                )
                # QA 매칭 + 슬롯
                item = get_matched_item(q)
                try:
                    qa_extra = answer_user_question(
                        q, pillars=pillars, meta=reply_meta, slot_answers=preset_slots,
                    )
                    if qa_extra:
                        reply = reply + "\n\n---\n\n" + qa_extra
                    if item:
                        st.session_state.qa_pending = {
                            "id": item.get("id"),
                            "question": item.get("question") or q,
                            "slots": item.get("required_slots") or [],
                            "item": item,
                        }
                except Exception:
                    pass
                st.session_state.chat.append({"role": "assistant", "text": reply})
                st.session_state.result = data
            except Exception as e:
                st.session_state.chat.append({"role": "assistant", "text": f"오류: {e}"})
        else:
            st.session_state.chat.append({
                "role": "assistant",
                "text": "사주 데이터가 없습니다. 출생/팔자에서 먼저 등록해 주세요.",
            })
        st.rerun()


# 첫 실행 로딩 (사례·규칙) 진행률
if "boot_done" not in st.session_state:
    st.session_state.boot_done = False
if not st.session_state.boot_done:
    prog = st.progress(0, text="시작 중...")
    try:
        prog.progress(20, text="규칙 로드 20%")
        _ = get_store()
        prog.progress(55, text="실전 사례 로드 55%")
        try:
            from saju_ml.case_store import get_case_store
            _ = get_case_store()
        except Exception:
            pass
        prog.progress(85, text="엔진 준비 85%")
        prog.progress(100, text="완료 100%")
    except Exception:
        pass
    st.session_state.boot_done = True
    try:
        prog.empty()
    except Exception:
        pass


page = st.session_state.page
if page == "home":
    page_home()
elif page == "birth":
    page_birth()
elif page == "pillars":
    page_pillars()
elif page == "result":
    page_result()
elif page == "qlist":
    page_qlist()
elif page == "chat":
    page_chat()
else:
    page_home()
