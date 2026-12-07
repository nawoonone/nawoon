# -*- coding: utf-8 -*-
"""
사주 ML FINAL v2
  - 사주 등록 즉시 오늘의 운세 표시
  - 해석 문장 품질 / 사례 표현 / API 보강 (engine_plus)
  - 데일리 루프 · 타임라인 · 프리미엄
실행: streamlit run app_final.py
"""
from __future__ import annotations

import sys
from pathlib import Path
from datetime import date

import streamlit as st

BASE = Path(__file__).resolve().parent
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

from product_layer import (
    inject_product_css,
    get_tier,
    get_limits,
    bump_usage,
    can_use,
    remaining,
    tier_badge_html,
    generate_daily_fortune,
    save_daily_history,
    persist_profile,
    load_profile,
    render_premium_page,
    render_daily_page,
    render_timeline_page,
    render_share_card,
    emotional_one_liner,
    render_upgrade_cta,
    render_daily_hero,
    TIER_FREE,
    TIER_PRO,
)
from engine_plus import (
    build_rich_reading,
    build_chat_reply,
    try_fetch_api_interpret,
    STEM_KR,
)

try:
    from saju_ml.feature_engineer import extract_features
    from saju_ml.chart_calculator import (
        BirthInput, calculate_chart, CITY_DB, COUNTRY_DEFAULT_CITY,
    )
    from saju_ml.saju_api_client import get_api_key, save_api_key, create_free_key, get_api_base
    HAS_CORE = True
except Exception:
    HAS_CORE = False
    CITY_DB = {"서울": (37.57, 126.98)}
    COUNTRY_DEFAULT_CITY = {"한국": "서울"}
    def get_api_key(): return None
    def save_api_key(k): pass
    def create_free_key(e): return None
    def get_api_base(): return "https://saju-api.pages.dev"
    def extract_features(r): return {}
    class BirthInput:
        def __init__(self, **kw): self.__dict__.update(kw)
    def calculate_chart(bi): raise RuntimeError("saju_ml 패키지 필요")

try:
    from saju_ml.case_store import get_case_store
except Exception:
    get_case_store = None

STEMS = list("甲乙丙丁戊己庚辛壬癸")
BRANCHES = list("子丑寅卯辰巳午未申酉戌亥")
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
ELEMENT = {
    "甲": "목", "乙": "목", "丙": "화", "丁": "화", "戊": "토", "己": "토",
    "庚": "금", "辛": "금", "壬": "수", "癸": "수",
    "子": "수", "丑": "토", "寅": "목", "卯": "목", "辰": "토", "巳": "화",
    "午": "화", "未": "토", "申": "금", "酉": "금", "戌": "토", "亥": "수",
}
COUNTRY_LIST = ["한국", "중국", "일본", "미국", "대만", "홍콩", "싱가포르", "말레이시아", "태국", "영국", "프랑스", "독일"]
CITY_LIST = sorted(CITY_DB.keys()) if CITY_DB else ["서울"]


def compute_dayun(year_stem, month_stem, month_branch, gender, birth_year, start_age=5.0, n=10):
    ys_i = STEMS.index(year_stem) if year_stem in STEMS else 0
    ms_i = STEMS.index(month_stem) if month_stem in STEMS else 0
    mb_i = BRANCHES.index(month_branch) if month_branch in BRANCHES else 0
    yang_year = (ys_i % 2 == 0)
    is_male = (gender or "남").strip() in ("남", "男", "male", "M", "m")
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
            "start_age": int(sa), "end_age": int(sa) + 9,
            "start_year": int(birth_year) + int(sa),
            "end_year": int(birth_year) + int(sa) + 9,
        })
    return direction, float(start_age), dayun


def compute_sewoon(span=7):
    today = date.today()
    out = []
    for y in range(today.year - 1, today.year + span + 1):
        i = (y - 1984) % 60
        out.append({"year": y, "ganzhi": STEMS[i % 10] + BRANCHES[i % 12], "current": y == today.year})
    return out


def compute_wolwoon_year(year: int):
    yi = (year - 1984) % 60
    year_stem_i = yi % 10
    base = {0: 2, 5: 2, 1: 4, 6: 4, 2: 6, 7: 6, 3: 8, 8: 8, 4: 0, 9: 0}[year_stem_i]
    return [{"month": m + 1, "ganzhi": STEMS[(base + m) % 10] + BRANCHES[(2 + m) % 12]} for m in range(12)]


st.set_page_config(
    page_title="사주 ML · 나만의 운명 코치",
    page_icon="🔮",
    layout="centered",
    initial_sidebar_state="collapsed",
)
st.markdown("""
<style>
  .stApp { background: linear-gradient(180deg, #0a0a0f 0%, #12121c 40%, #0d0d14 100%); color: #e8e6f0; }
  h1,h2,h3,h4 { color: #ddd6fe !important; }
  .block-container { padding-top: 1rem; max-width: 860px; }
  div[data-testid="stChatMessage"] { background: #1a1a24; border-radius: 14px; border: 1px solid #2a2a3a; }
  .saju-card {
    background: linear-gradient(145deg, #1a1a28, #12121a);
    border: 1px solid #3b3b55; border-radius: 16px; padding: 16px 18px; margin: 10px 0 16px;
    box-shadow: 0 8px 24px rgba(0,0,0,0.35);
  }
  .saju-title { text-align:center; font-size:1.2rem; font-weight:800; color:#ddd6fe; margin-bottom:8px; }
  .muted { color:#9ca3af; font-size:0.85rem; }
  table.saju-table { width:100%; border-collapse:collapse; text-align:center;
    background:#14141e; color:#f3f4f6; border:1px solid #333; border-radius:10px; overflow:hidden; }
  table.saju-table th { background:#2a2a3d; color:#c4b5fd; padding:10px; font-size:0.9rem; }
  table.saju-table td { padding:10px 4px; border:1px solid #2a2a3d; }
  .chip { display:inline-block; padding:4px 12px; border-radius:999px; font-size:0.8rem;
    background:#1e1e2e; border:1px solid #3b3b55; color:#c4b5fd; margin:3px 4px 3px 0; }
  .stButton > button { border-radius:12px !important; font-weight:700 !important; }
</style>
""", unsafe_allow_html=True)
inject_product_css()


def init_state():
    ss = st.session_state
    defaults = {
        "page": "home", "result": None, "chat": [],
        "profile_row": None, "profile_pillars": "", "profile_note": "", "profile_meta": {},
        "tier": get_tier(), "show_daily_on_result": False, "api_payload": None,
    }
    for k, v in defaults.items():
        if k not in ss:
            ss[k] = v
    if not ss.profile_pillars:
        saved = load_profile()
        if saved.get("pillars"):
            ss.profile_pillars = saved.get("pillars", "")
            ss.profile_meta = saved.get("meta") or {}
            ss.profile_row = saved.get("row")
            ss.profile_note = saved.get("note", "")


def go(page: str):
    st.session_state.page = page
    st.rerun()


def nav_bar():
    pages = [
        ("home", "홈"), ("daily", "오늘"), ("birth", "등록"),
        ("result", "명식"), ("timeline", "기록"), ("chat", "상담"), ("premium", "플랜"),
    ]
    cols = st.columns(len(pages))
    for i, (key, lab) in enumerate(pages):
        typ = "primary" if st.session_state.page == key else "secondary"
        if cols[i].button(lab, use_container_width=True, type=typ, key=f"nav_{key}"):
            go(key)
    st.markdown(
        f"<div style='text-align:right;margin:-6px 0 8px' class='muted'>"
        f"플랜 {tier_badge_html()} · 오늘 채팅 {remaining('chat')}회</div>",
        unsafe_allow_html=True,
    )
    st.divider()


def match_cases(row, top_k: int):
    if not get_case_store:
        return []
    try:
        store = get_case_store()
        if store and hasattr(store, "match"):
            return store.match(row, top_k=top_k) or []
    except Exception:
        pass
    return []


def run_analysis(row, pillars, note, question, chart_meta=None, api_payload=None):
    feats = {}
    try:
        feats = extract_features(row) or {}
    except Exception:
        feats = {"일간": row.get("day_stem"), "월지": row.get("month_branch")}
        for k in ["year_stem", "month_stem", "day_stem", "hour_stem",
                  "year_branch", "month_branch", "day_branch", "hour_branch"]:
            v = row.get(k)
            if v in ELEMENT:
                feats[ELEMENT[v]] = feats.get(ELEMENT[v], 0) + 1
    meta = chart_meta or {}
    gender = meta.get("gender") or row.get("gender") or ""
    dayun = meta.get("dayun") or []
    sewoon = meta.get("sewoon") or compute_sewoon()
    cases = match_cases(row, get_limits()["case_match"])
    rich = build_rich_reading(
        feats, row, meta, cases, question or "",
        api_payload=api_payload or st.session_state.get("api_payload"),
        case_limit=get_limits()["case_match"],
    )
    return {
        "feats": feats, "row": row, "pillars": pillars, "note": note,
        "gender": gender, "dayun": dayun,
        "dayun_direction": meta.get("dayun_direction"),
        "dayun_start_age": meta.get("dayun_start_age"),
        "sewoon": sewoon,
        "wolwoon_list": meta.get("wolwoon_list") or compute_wolwoon_year(date.today().year),
        "birth_year": meta.get("birth_year") or row.get("birth_year"),
        "question": question,
        "sections": [("상담 리포트", rich)],
        "cases": cases,
        "rich": rich,
    }


def current_sewoon_gz(meta: dict) -> str:
    for s in (meta.get("sewoon") or compute_sewoon()):
        if s.get("current"):
            return s.get("ganzhi") or ""
    return ""


def fortune_for_profile():
    meta = st.session_state.profile_meta or {}
    row = st.session_state.profile_row or {}
    ds = meta.get("day_stem") or row.get("day_stem") or "甲"
    by = meta.get("birth_year") or row.get("birth_year")
    bm = meta.get("birth_month") or row.get("birth_month")
    bd = meta.get("birth_day") or row.get("birth_day")
    return generate_daily_fortune(
        ds,
        current_sewoon_gz(meta),
        row=row,
        pillars=st.session_state.profile_pillars or "",
        birth_year=by,
        birth_month=bm,
        birth_day=bd,
    )


def render_myeongshik_simple(row, feats):
    order = [
        ("時", row.get("hour_stem"), row.get("hour_branch")),
        ("日", row.get("day_stem"), row.get("day_branch")),
        ("月", row.get("month_stem"), row.get("month_branch")),
        ("年", row.get("year_stem"), row.get("year_branch")),
    ]
    heads = "".join(f"<th>{lab}</th>" for lab, _, _ in order)
    row_st, row_br = [], []
    for _, stem, branch in order:
        stem, branch = stem or "?", branch or "?"
        row_st.append(
            f"<td style='background:{STEM_COLOR.get(stem,'#444')};color:#fff;"
            f"font-size:1.5rem;font-weight:800;padding:12px'>{stem}</td>"
        )
        row_br.append(
            f"<td style='background:{BRANCH_BG.get(branch,'#333')};"
            f"color:{BRANCH_FG.get(branch,'#fff')};font-size:1.5rem;font-weight:800;padding:12px'>{branch}</td>"
        )
    st.markdown(
        f"<div class='saju-card'><div class='saju-title'>사주 명식</div>"
        f"<table class='saju-table'><tr>{heads}</tr><tr>{''.join(row_st)}</tr>"
        f"<tr>{''.join(row_br)}</tr></table>"
        f"<p class='muted' style='text-align:center;margin:8px 0 0'>"
        f"일간 {feats.get('일간','-')} ({STEM_KR.get(feats.get('일간') or '', '')}) · "
        f"강약 {feats.get('강약','-')}</p></div>",
        unsafe_allow_html=True,
    )


def render_dayun_simple(dayun, current_age=None):
    if not dayun:
        return
    cells = []
    for d in dayun[:8]:
        gz = d.get("ganzhi") or "??"
        stem, br = (gz[0], gz[1]) if len(gz) >= 2 else ("?", "?")
        mark = ""
        try:
            if current_age is not None and int(d["start_age"]) <= int(current_age) <= int(d["end_age"]):
                mark = "outline:2px solid #fbbf24;"
        except Exception:
            pass
        cells.append(
            f"<td style='padding:6px;{mark}'>"
            f"<div style='font-size:0.7rem;color:#a5b4fc'>{d.get('start_age')}-{d.get('end_age')}</div>"
            f"<div style='background:{STEM_COLOR.get(stem,'#444')};color:#fff;font-weight:800;padding:6px'>{stem}</div>"
            f"<div style='background:{BRANCH_BG.get(br,'#333')};color:{BRANCH_FG.get(br,'#fff')};font-weight:800;padding:6px'>{br}</div>"
            f"</td>"
        )
    st.markdown(
        f"<div class='saju-card'><div class='saju-title'>대운</div>"
        f"<table class='saju-table'><tr>{''.join(cells)}</tr></table></div>",
        unsafe_allow_html=True,
    )


def finalize_registration(row, pillars, note, question, meta, api_payload=None):
    data = run_analysis(row, pillars, note, question, chart_meta=meta, api_payload=api_payload)
    st.session_state.result = data
    st.session_state.profile_row = row
    st.session_state.profile_pillars = pillars
    st.session_state.profile_meta = meta
    st.session_state.profile_note = note
    st.session_state.api_payload = api_payload
    st.session_state.show_daily_on_result = True
    fort = generate_daily_fortune(meta.get("day_stem") or row.get("day_stem") or "甲", current_sewoon_gz(meta), row=row, pillars=pillars, birth_year=meta.get("birth_year") or row.get("birth_year"), birth_month=meta.get("birth_month") or row.get("birth_month"), birth_day=meta.get("birth_day") or row.get("birth_day"))
    save_daily_history(fort)
    persist_profile(pillars, meta, row, note)
    go("result")


def page_home():
    nav_bar()
    pillars = st.session_state.profile_pillars
    if pillars:
        st.markdown(
            f"""<div class="product-banner">
              <div class="muted">등록된 사주</div>
              <div style="font-size:1.5rem;font-weight:900;color:#f5f3ff;letter-spacing:0.08em">{pillars}</div>
              <div class="muted" style="margin-top:6px">오늘도 내 흐름을 확인하세요 {tier_badge_html()}</div>
            </div>""",
            unsafe_allow_html=True,
        )
        fort = fortune_for_profile()
        render_daily_hero(fort)
        c1, c2, c3 = st.columns(3)
        if c1.button("오늘 상세", type="primary", use_container_width=True):
            go("daily")
        if c2.button("명식·리포트", use_container_width=True):
            go("result")
        if c3.button("상담", use_container_width=True):
            go("chat")
    else:
        st.markdown(
            """<div class="hero-daily">
              <div class="date">사주 ML · 나만의 운명 코치</div>
              <div class="headline">사주를 넣는 순간<br/>오늘의 운세가 열립니다</div>
              <div class="action">데일리 · 심층 리포트 · 유사 사례 · 프리미엄</div>
            </div>""",
            unsafe_allow_html=True,
        )
        if st.button("사주 등록하고 오늘 운세 보기", type="primary", use_container_width=True):
            go("birth")

    with st.expander("Saju API 키 (선택 · 해석 보강)", expanded=False):
        st.caption(f"API: `{get_api_base()}` · 키 있으면 등록 시 interpret 보강")
        cur = get_api_key()
        st.write("현재: " + ("설정됨" if cur else "없음"))
        k = st.text_input("API 키", value=cur or "", type="password")
        col_a, col_b = st.columns(2)
        if col_a.button("키 저장") and k.strip():
            save_api_key(k.strip())
            st.success("저장됨")
            st.rerun()
        email = st.text_input("무료 키 이메일")
        if col_b.button("무료 발급") and email.strip():
            try:
                key = create_free_key(email.strip())
                if key:
                    save_api_key(key)
                    st.success("발급·저장 완료")
                    st.rerun()
            except Exception as e:
                st.error(str(e))


def page_daily():
    nav_bar()
    meta = st.session_state.profile_meta or {}
    ds = meta.get("day_stem") or (st.session_state.profile_row or {}).get("day_stem") or "甲"
    render_daily_page(st.session_state.profile_pillars, ds, current_sewoon_gz(meta), row=st.session_state.profile_row, birth_year=meta.get('birth_year'), birth_month=meta.get('birth_month'), birth_day=meta.get('birth_day'))


def page_birth():
    nav_bar()
    st.markdown("### 사주 등록")
    st.caption("등록이 끝나는 즉시 오늘의 운세와 상담 리포트가 열립니다.")
    tab1, tab2 = st.tabs(["출생 정보", "팔자 직접 입력"])

    with tab1:
        gender = st.radio("성별", ["남", "여"], horizontal=True, key="gen")
        birth = st.date_input("생년월일", date(1990, 5, 15), date(1920, 1, 1), date(2024, 12, 31))
        h1, h2 = st.columns(2)
        hour = h1.number_input("시", 0, 23, 12)
        minute = h2.number_input("분", 0, 59, 0)
        country = st.selectbox("국가", COUNTRY_LIST, 0)
        dc = COUNTRY_DEFAULT_CITY.get(country, "서울")
        city = st.selectbox("도시", CITY_LIST, CITY_LIST.index(dc) if dc in CITY_LIST else 0)
        question = st.text_input("질문 (선택)", placeholder="예: 결혼 시기, 이직, 재물")
        if st.button("계산 + 오늘 운세 보기", type="primary", use_container_width=True, key="btn_birth"):
            try:
                bi = BirthInput(
                    year=birth.year, month=birth.month, day=birth.day,
                    hour=int(hour), minute=int(minute), gender=gender,
                )
                chart = calculate_chart(bi)
                row = {
                    "year_stem": chart.year_stem, "year_branch": chart.year_branch,
                    "month_stem": chart.month_stem, "month_branch": chart.month_branch,
                    "day_stem": chart.day_stem, "day_branch": chart.day_branch,
                    "hour_stem": chart.hour_stem, "hour_branch": chart.hour_branch,
                    "gender": gender, "birth_year": birth.year,
                    "birth_month": birth.month, "birth_day": birth.day,
                }
                pt = (
                    f"{chart.year_stem}{chart.year_branch} "
                    f"{chart.month_stem}{chart.month_branch} "
                    f"{chart.day_stem}{chart.day_branch} "
                    f"{chart.hour_stem}{chart.hour_branch}"
                )
                direction, start_age, dayun = compute_dayun(
                    chart.year_stem, chart.month_stem, chart.month_branch, gender, birth.year,
                )
                meta = {
                    "gender": gender, "dayun": dayun, "dayun_direction": direction,
                    "dayun_start_age": start_age, "sewoon": compute_sewoon(),
                    "wolwoon_list": compute_wolwoon_year(date.today().year),
                    "birth_year": birth.year, "birth_month": birth.month, "birth_day": birth.day,
                    "day_stem": chart.day_stem,
                }
                api_payload = try_fetch_api_interpret(
                    {"year": birth.year, "month": birth.month, "day": birth.day,
                     "hour": int(hour), "minute": int(minute), "gender": gender},
                    get_api_key(),
                )
                finalize_registration(row, pt, "", question, meta, api_payload)
            except Exception as e:
                st.error(f"오류: {e}")
                if not HAS_CORE:
                    st.info("saju_ml 패키지가 있는 폴더에서 실행하거나 팔자 직접 입력을 사용하세요.")

    with tab2:
        cols = st.columns(4)
        stems, branches = [], []
        for i, lab in enumerate(["시주", "일주", "월주", "년주"]):
            with cols[i]:
                st.caption(lab)
                stems.append(st.selectbox("천", STEMS, key=f"s{i}", label_visibility="collapsed"))
                branches.append(st.selectbox("지", BRANCHES, key=f"b{i}", label_visibility="collapsed"))
        preview = " ".join(f"{s}{b}" for s, b in zip(stems, branches))
        st.info(f"입력: **{preview}**")
        gender_p = st.radio("성별", ["남", "여"], horizontal=True, key="gp")
        byear = st.number_input("출생 연도", 1920, 2024, 1990)
        q2 = st.text_input("질문 (선택)", key="q2")
        if st.button("분석 + 오늘 운세 보기", type="primary", use_container_width=True, key="btn_p"):
            row = {
                "hour_stem": stems[0], "hour_branch": branches[0],
                "day_stem": stems[1], "day_branch": branches[1],
                "month_stem": stems[2], "month_branch": branches[2],
                "year_stem": stems[3], "year_branch": branches[3],
                "gender": gender_p, "birth_year": int(byear),
            }
            direction, start_age, dayun = compute_dayun(
                row["year_stem"], row["month_stem"], row["month_branch"], gender_p, int(byear),
            )
            meta = {
                "gender": gender_p, "dayun": dayun, "dayun_direction": direction,
                "dayun_start_age": start_age, "sewoon": compute_sewoon(),
                "wolwoon_list": compute_wolwoon_year(date.today().year),
                "birth_year": int(byear), "day_stem": row["day_stem"],
            }
            finalize_registration(row, preview, "직접 입력", q2, meta, None)


def page_result():
    nav_bar()
    data = st.session_state.result
    if not data and st.session_state.profile_row:
        data = run_analysis(
            st.session_state.profile_row,
            st.session_state.profile_pillars,
            st.session_state.profile_note,
            "",
            chart_meta=st.session_state.profile_meta,
            api_payload=st.session_state.get("api_payload"),
        )
        st.session_state.result = data
    if not data:
        st.warning("분석 결과가 없습니다.")
        if st.button("사주 등록"):
            go("birth")
        return

    feats = data.get("feats") or {}
    row = data.get("row") or {}

    st.markdown("#### 오늘의 운세")
    fort = fortune_for_profile()
    if st.session_state.get("show_daily_on_result"):
        st.session_state.show_daily_on_result = False
        if can_use("daily") or get_tier() != TIER_FREE:
            bump_usage("daily")
        save_daily_history(fort)
    render_daily_hero(fort)
    g1, g2 = st.columns(2)
    with g1:
        st.markdown("**하면 좋은 것**")
        for x in fort["good"]:
            st.markdown(f"- {x}")
    with g2:
        st.markdown("**피하면 좋은 것**")
        for x in fort["bad"]:
            st.markdown(f"- {x}")

    st.divider()
    one = emotional_one_liner(feats)
    st.markdown(
        f"""<div class="product-banner">
          <div style="font-size:1.5rem;font-weight:900;color:#f5f3ff;letter-spacing:0.06em">{data.get('pillars','')}</div>
          <div class="muted" style="margin-top:8px">{one}</div>
        </div>""",
        unsafe_allow_html=True,
    )
    render_myeongshik_simple(row, feats)

    dayun = data.get("dayun") or []
    cur_age = None
    try:
        by = data.get("birth_year")
        if by:
            cur_age = date.today().year - int(by)
    except Exception:
        pass
    st.markdown(f"#### 대운 ({data.get('dayun_direction') or '-'})")
    render_dayun_simple(dayun, cur_age)

    sewoon = data.get("sewoon") or []
    if sewoon:
        st.markdown("#### 세운")
        st.markdown("".join(
            f"<span class='chip'>{s['year']} {s['ganzhi']}{' ★' if s.get('current') else ''}</span>"
            for s in sewoon
        ), unsafe_allow_html=True)

    st.markdown("#### 상담 리포트")
    rich = data.get("rich") or ""
    st.markdown(rich)

    st.markdown("#### 심층 리포트")
    if get_tier() == TIER_FREE:
        render_upgrade_cta("심층 리포트는 Plus 이상 기능입니다.")
    else:
        if can_use("deep") or get_tier() == TIER_PRO:
            if st.button("심층 리포트 다시 생성", type="primary"):
                bump_usage("deep")
                q = st.text_input("심층 질문", value=data.get("question") or "종합 전략", key="deep_q")
                deep = build_rich_reading(
                    feats, row, st.session_state.profile_meta or {},
                    data.get("cases") or [], q,
                    api_payload=st.session_state.get("api_payload"),
                    case_limit=get_limits()["case_match"],
                )
                st.markdown(deep)
        else:
            st.warning("오늘 심층 리포트 횟수를 모두 사용했습니다.")

    render_share_card(data.get("pillars", ""), one)
    if st.button("이 사주로 상담하기", type="primary", use_container_width=True):
        go("chat")


def page_timeline():
    nav_bar()
    meta = st.session_state.profile_meta or {}
    render_timeline_page(meta.get("dayun") or [], meta.get("birth_year"))


def page_chat():
    nav_bar()
    st.markdown("### 사주 ML 봇")
    if not st.session_state.profile_pillars:
        st.info("먼저 사주를 등록하세요.")
        if st.button("등록하기"):
            go("birth")
        return

    pillars = st.session_state.profile_pillars
    st.caption(f"등록 사주: {pillars} · 오늘 남은 채팅 {remaining('chat')}회")
    fort = fortune_for_profile()
    st.info(f"오늘 · **{fort['theme']}** — {fort['message']}")

    if not st.session_state.chat:
        st.session_state.chat = [{
            "role": "assistant",
            "text": (
                f"사주 **{pillars}** 기준으로 상담을 시작합니다.\n\n"
                f"오늘은 **{fort['theme']}** 흐름입니다. 한 가지씩 구체적으로 물어봐 주세요."
            ),
        }]

    for msg in st.session_state.chat:
        with st.chat_message(msg["role"]):
            st.markdown(msg["text"])

    fcols = st.columns(2)
    for i, q in enumerate(["결혼 시기", "재물·투자", "이직·승진", "올해 건강"]):
        if fcols[i % 2].button(q, key=f"cq_{i}", use_container_width=True):
            st.session_state["_chat_q"] = q

    q = st.session_state.pop("_chat_q", None) or st.chat_input("예: 내년 결혼 진행해도 될까?")
    if q:
        if not can_use("chat"):
            st.session_state.chat.append({"role": "user", "text": q})
            st.session_state.chat.append({
                "role": "assistant",
                "text": "오늘 무료 채팅 횟수를 모두 사용했습니다. 플랜에서 Plus로 올려 주세요.",
            })
            st.rerun()
        bump_usage("chat")
        st.session_state.chat.append({"role": "user", "text": q})
        row = st.session_state.profile_row or {}
        meta = st.session_state.profile_meta or {}
        try:
            data = run_analysis(
                row, pillars, st.session_state.profile_note, q,
                chart_meta=meta, api_payload=st.session_state.get("api_payload"),
            )
            reply = build_chat_reply(
                q, data.get("feats") or {}, row, meta,
                data.get("cases") or [],
                api_payload=st.session_state.get("api_payload"),
            )
            st.session_state.chat.append({"role": "assistant", "text": reply})
            st.session_state.result = data
        except Exception as e:
            st.session_state.chat.append({"role": "assistant", "text": f"오류: {e}"})
        st.rerun()


def page_premium():
    nav_bar()
    render_premium_page()


init_state()
routes = {
    "home": page_home, "daily": page_daily, "birth": page_birth,
    "result": page_result, "timeline": page_timeline, "chat": page_chat, "premium": page_premium,
}
routes.get(st.session_state.page, page_home)()
