# -*- coding: utf-8 -*-
"""
product_layer.py — 데일리 루프 + 감정경험 + 프리미엄/구독
원본 saju_ml 엔진 위에 얹는 제품 레이어.
"""
from __future__ import annotations

import json
import hashlib
from pathlib import Path
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional
from daily_engine import generate_personalized_fortune, fortune_changed_hint

import streamlit as st

BASE = Path(__file__).resolve().parent
USER_DATA = BASE / "user_data"
USER_DATA.mkdir(exist_ok=True)

# ─── Tiers ───────────────────────────────────────────────────────────────────
TIER_FREE, TIER_PLUS, TIER_PRO = "free", "plus", "pro"

FREE_LIMITS = {"daily_view": 1, "chat_per_day": 3, "deep_report": 0, "case_match": 3, "timeline_events": 5}
PLUS_LIMITS = {"daily_view": 999, "chat_per_day": 30, "deep_report": 5, "case_match": 15, "timeline_events": 100}
PRO_LIMITS  = {"daily_view": 9999, "chat_per_day": 999, "deep_report": 999, "case_match": 50, "timeline_events": 9999}

STEMS = list("甲乙丙丁戊己庚辛壬癸")
ELEMENT = {
    "甲": "목", "乙": "목", "丙": "화", "丁": "화", "戊": "토", "己": "토",
    "庚": "금", "辛": "금", "壬": "수", "癸": "수",
    "子": "수", "丑": "토", "寅": "목", "卯": "목", "辰": "토", "巳": "화",
    "午": "화", "未": "토", "申": "금", "酉": "금", "戌": "토", "亥": "수",
}
TEN_CAT = {
    "목": {"비겁": "목", "식상": "화", "재성": "토", "관성": "금", "인성": "수"},
    "화": {"비겁": "화", "식상": "토", "재성": "금", "관성": "수", "인성": "목"},
    "토": {"비겁": "토", "식상": "금", "재성": "수", "관성": "목", "인성": "화"},
    "금": {"비겁": "금", "식상": "수", "재성": "목", "관성": "화", "인성": "토"},
    "수": {"비겁": "수", "식상": "목", "재성": "화", "관성": "토", "인성": "금"},
}
DAILY_THEMES = {
    "목": ["성장", "시작", "배움", "확장"],
    "화": ["표현", "열정", "관계", "주목"],
    "토": ["안정", "정리", "신뢰", "기반"],
    "금": ["결정", "정리", "수익", "마무리"],
    "수": ["흐름", "직관", "휴식", "연결"],
}
DAILY_ACTIONS = {
    "목": {"good": ["새로운 아이디어를 메모하세요", "산책·가벼운 운동으로 기운을 올리세요", "배우거나 가르치는 자리를 만드세요"],
           "bad": ["급한 계약 서명", "과도한 확장 약속"]},
    "화": {"good": ["중요한 대화를 오늘 하세요", "결과물을 공개·공유하세요", "사람을 만나는 일정을 잡으세요"],
           "bad": ["감정적인 말다툼", "과로·수면 부족"]},
    "토": {"good": ["서류·계정·일정을 정리하세요", "신뢰를 쌓는 작은 약속을 지키세요", "재무 현황을 숫자로 확인하세요"],
           "bad": ["어설픈 이동·이직 결정", "미루던 일을 또 미루기"]},
    "금": {"good": ["마감·정산을 오늘 끝내세요", "가격·조건을 명확히 하세요", "불필요한 것을 정리·처분하세요"],
           "bad": ["감정적 소비", "애매한 합의"]},
    "수": {"good": ["직관이 오는 시간을 비워 두세요", "물·수면·휴식을 우선하세요", "조용한 환경에서 중요한 생각을 하세요"],
           "bad": ["무리한 일정 추가", "감정 기복에 휘둘린 결정"]},
}

# ─── Persistence ─────────────────────────────────────────────────────────────
def _uid() -> str:
    raw = str(BASE) + str(Path.home())
    return hashlib.md5(raw.encode()).hexdigest()[:12]

def _path(name: str) -> Path:
    return USER_DATA / f"{_uid()}_{name}.json"

def load_json(name: str, default=None):
    p = _path(name)
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {} if default is None else default

def save_json(name: str, data):
    _path(name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

def get_tier() -> str:
    data = load_json("premium", {"tier": TIER_FREE})
    tier = data.get("tier", TIER_FREE)
    until = data.get("until")
    if until and tier != TIER_FREE:
        try:
            if date.fromisoformat(until) < date.today():
                return TIER_FREE
        except Exception:
            pass
    return tier

def set_tier(tier: str, days: int = 30):
    until = (date.today() + timedelta(days=max(days, 1))).isoformat()
    save_json("premium", {"tier": tier, "until": until, "activated": datetime.now().isoformat()})
    st.session_state["tier"] = tier

def get_limits() -> dict:
    t = get_tier()
    if t == TIER_PRO:
        return PRO_LIMITS
    if t == TIER_PLUS:
        return PLUS_LIMITS
    return FREE_LIMITS

def usage_today() -> dict:
    d = load_json("usage", {})
    today = date.today().isoformat()
    if d.get("date") != today:
        d = {"date": today, "chat": 0, "daily": 0, "deep": 0}
        save_json("usage", d)
    return d

def bump_usage(key: str, n: int = 1) -> dict:
    d = usage_today()
    d[key] = d.get(key, 0) + n
    save_json("usage", d)
    return d

def can_use(feature: str) -> bool:
    limits, usage = get_limits(), usage_today()
    mapping = {"chat": "chat_per_day", "daily": "daily_view", "deep": "deep_report"}
    lim_key = mapping.get(feature)
    if not lim_key:
        return True
    return usage.get(feature if feature != "chat" else "chat", 0) < limits[lim_key]

def remaining(feature: str) -> int:
    limits, usage = get_limits(), usage_today()
    if feature == "chat":
        return max(0, limits["chat_per_day"] - usage.get("chat", 0))
    if feature == "daily":
        return max(0, limits["daily_view"] - usage.get("daily", 0))
    if feature == "deep":
        return max(0, limits["deep_report"] - usage.get("deep", 0))
    return 0

# ─── Daily Fortune ───────────────────────────────────────────────────────────
def _day_element(d: date) -> str:
    base = date(1984, 2, 2)
    stem = STEMS[((d - base).days) % 10]
    return ELEMENT.get(stem, "토")


def generate_daily_fortune(day_stem: str, sewoon_gz: str = "", row: dict | None = None,
                           pillars: str = "", birth_year=None, birth_month=None, birth_day=None) -> dict:
    """하위 호환 래퍼 — 명식 row가 있으면 개인화 엔진 사용."""
    row = row or {"day_stem": day_stem or "甲", "day_branch": "子"}
    if "day_stem" not in row or not row.get("day_stem"):
        row = {**row, "day_stem": day_stem or "甲"}
    fort = generate_personalized_fortune(
        row,
        pillars=pillars,
        birth_year=birth_year,
        birth_month=birth_month,
        birth_day=birth_day,
    )
    # 하위 호환 키 유지
    fort.setdefault("sewoon", sewoon_gz or fort.get("sewoon"))
    return fort


def save_daily_history(fortune: dict):
    hist = load_json("daily_history", [])
    hist = [h for h in hist if h.get("date") != fortune["date"]]
    hist.insert(0, {
        "date": fortune["date"],
        "theme": fortune["theme"],
        "score": fortune["score"],
        "headline": fortune["headline"],
        "message": fortune["message"],
    })
    save_json("daily_history", hist[:60])

def load_daily_history() -> list:
    return load_json("daily_history", [])

# ─── Timeline ────────────────────────────────────────────────────────────────
def load_timeline() -> list:
    return load_json("timeline", [])

def add_timeline_event(year: int, title: str, category: str, note: str = "") -> tuple:
    events = load_timeline()
    if len(events) >= get_limits()["timeline_events"] and get_tier() == TIER_FREE:
        return False, "무료 플랜은 타임라인 기록 수가 제한됩니다. Plus로 업그레이드하세요."
    events.append({
        "id": hashlib.md5(f"{year}{title}{datetime.now()}".encode()).hexdigest()[:8],
        "year": int(year),
        "title": title.strip(),
        "category": category,
        "note": (note or "").strip(),
        "created": datetime.now().isoformat(),
    })
    events.sort(key=lambda x: x["year"])
    save_json("timeline", events)
    return True, "기록되었습니다."

def delete_timeline_event(eid: str):
    save_json("timeline", [e for e in load_timeline() if e.get("id") != eid])

# ─── Profile persist ─────────────────────────────────────────────────────────
def persist_profile(pillars: str, meta: dict, row: Any, note: str = ""):
    save_json("profile", {
        "pillars": pillars,
        "meta": meta,
        "row": row,
        "note": note,
        "saved_at": datetime.now().isoformat(),
    })

def load_profile() -> dict:
    return load_json("profile", {})

# ─── UI helpers ──────────────────────────────────────────────────────────────
PRODUCT_CSS = """
<style>
  .hero-daily {
    background: linear-gradient(135deg, #1e1b4b, #4c1d95, #7c3aed);
    border-radius: 20px; padding: 24px 20px; text-align: center;
    border: 1px solid #8b5cf6; margin-bottom: 18px;
    box-shadow: 0 12px 40px rgba(124,58,237,0.25);
  }
  .hero-daily .date { font-size: 0.9rem; color: #c4b5fd; margin-bottom: 6px; }
  .hero-daily .headline { font-size: 1.4rem; font-weight: 900; color: #fff; line-height: 1.35; margin: 8px 0 12px; }
  .hero-daily .action { font-size: 1.02rem; color: #e9d5ff; font-weight: 600; }
  .premium-badge {
    display: inline-block; background: linear-gradient(90deg,#f59e0b,#d97706);
    color: #1c1917; font-weight: 800; font-size: 0.7rem; padding: 2px 8px;
    border-radius: 6px; margin-left: 6px; vertical-align: middle;
  }
  .free-badge {
    display: inline-block; background: #374151; color: #d1d5db;
    font-weight: 700; font-size: 0.7rem; padding: 2px 8px; border-radius: 6px; margin-left: 6px;
  }
  .lock-card {
    background: #1a1a24; border: 1px dashed #4b5563; border-radius: 14px;
    padding: 20px; text-align: center; color: #9ca3af;
  }
  .timeline-item {
    border-left: 3px solid #7c3aed; padding: 8px 0 8px 16px; margin: 6px 0;
  }
  .share-card {
    background: linear-gradient(145deg,#1e1b4b,#312e81);
    border-radius: 16px; padding: 20px; text-align: center;
    border: 1px solid #8b5cf6; margin: 12px 0;
  }
  .product-banner {
    text-align: center; padding: 16px 12px; margin-bottom: 12px;
    background: linear-gradient(135deg, #1e1b4b 0%, #312e81 50%, #1e1b4b 100%);
    border-radius: 16px; border: 1px solid #4c1d95;
  }
</style>
"""

def inject_product_css():
    st.markdown(PRODUCT_CSS, unsafe_allow_html=True)

def tier_badge_html() -> str:
    t = get_tier()
    if t == TIER_PRO:
        return '<span class="premium-badge">PRO</span>'
    if t == TIER_PLUS:
        return '<span class="premium-badge">PLUS</span>'
    return '<span class="free-badge">FREE</span>'

def render_upgrade_cta(reason: str = "", key: str = "up"):
    st.markdown(
        f"""<div class="lock-card">
          <div style="font-size:1.1rem;font-weight:800;color:#e9d5ff;margin-bottom:6px">🔒 프리미엄 기능</div>
          <div style="margin-bottom:8px">{reason or "이 기능은 Plus 이상에서 이용할 수 있습니다."}</div>
        </div>""",
        unsafe_allow_html=True,
    )

def render_daily_hero(fortune: dict):
    il = fortune.get("ilwoon") or ""
    si = fortune.get("siwoon") or ""
    sub = fortune.get("sub") or ""
    hour_line = fortune.get("hour_line") or ""
    st.markdown(
        f"""<div class="hero-daily">
          <div class="date">{fortune.get('date', date.today().isoformat())} {fortune.get('time','')} · 일운 {il} · 시운 {si} · 세운 {fortune.get('sewoon') or '-'}</div>
          <div class="headline">{fortune.get('headline','')}</div>
          <div class="action">{fortune.get('message','')}</div>
          <div style="margin-top:8px;font-size:0.85rem;color:#c4b5fd">{sub}</div>
          <div style="margin-top:4px;font-size:0.85rem;color:#e9d5ff">{hour_line}</div>
          <div style="margin-top:14px;font-size:2rem;font-weight:900;color:#fde68a">
            {fortune.get('score',70)}<span style="font-size:0.9rem">점</span>
          </div>
        </div>""",
        unsafe_allow_html=True,
    )
    bio = fortune.get("biorhythm") or {}
    if bio:
        def bar(v):
            # v in -1..1 → width
            pct = int((v + 1) * 50)
            color = "#4ade80" if v >= 0 else "#f87171"
            return f"<div style='margin:4px 0'><span style='display:inline-block;width:48px'>{{}}</span> <span style='display:inline-block;background:#1e1e2e;width:120px;height:8px;border-radius:4px;vertical-align:middle'><span style='display:block;background:{color};width:{pct}%;height:8px;border-radius:4px'></span></span> <span style='color:#94a3b8;font-size:0.75rem'>{v:+.2f}</span></div>"
        st.markdown(
            "<div class='saju-card'><div class='saju-title'>바이오리듬</div>"
            + bar(bio.get("physical", 0)).format("신체")
            + bar(bio.get("emotional", 0)).format("감정")
            + bar(bio.get("intellectual", 0)).format("지성")
            + "</div>",
            unsafe_allow_html=True,
        )
    tips = fortune.get("bio_tips") or []
    if tips:
        for t in tips:
            st.caption(f"↻ {t}")


def render_share_card(pillars: str, one_liner: str):
    st.markdown(
        f"""<div class="share-card">
          <div style="font-size:0.85rem;color:#c4b5fd">나의 사주 한 줄</div>
          <div style="font-size:1.3rem;font-weight:900;color:#fff;margin:8px 0">{pillars}</div>
          <div style="color:#e9d5ff">{one_liner}</div>
        </div>""",
        unsafe_allow_html=True,
    )

def emotional_one_liner(feats: dict) -> str:
    strength = (feats or {}).get("강약") or ""
    if strength == "신약":
        return "지금은 기반을 다지는 구간입니다. 서두르지 마세요."
    if strength == "신강":
        return "밀어붙일 힘이 있습니다. 방향을 정하면 됩니다."
    return "당신의 흐름을 읽었습니다. 오늘 할 일만 고르면 됩니다."

def render_premium_page():
    """전체 플랜/구독 페이지 렌더."""
    inject_product_css()
    t = get_tier()
    st.markdown(f"### 플랜 · 구독  {tier_badge_html()}", unsafe_allow_html=True)

    usage, limits = usage_today(), get_limits()
    st.markdown(
        f"""<div class="product-banner">
          <div style="font-weight:800;color:#ddd6fe">오늘 사용량</div>
          <div class="muted" style="margin-top:6px">
            채팅 {usage.get('chat',0)}/{limits['chat_per_day']} ·
            데일리 {usage.get('daily',0)}/{limits['daily_view']} ·
            심층 {usage.get('deep',0)}/{limits['deep_report']}
          </div>
        </div>""",
        unsafe_allow_html=True,
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("#### FREE · 0원")
        st.caption("데일리 1회 · 채팅 3회 · 사례 3건 · 타임라인 5")
        if t == TIER_FREE:
            st.success("이용 중")
    with c2:
        st.markdown("#### PLUS · 월 9,900")
        st.caption("데일리 무제한+히스토리 · 채팅 30 · 심층 5 · 사례 15 · 타임라인 100")
        if t == TIER_PLUS:
            st.success("이용 중")
        elif st.button("Plus 30일 체험", key="pl_plus", use_container_width=True):
            set_tier(TIER_PLUS, 30)
            st.success("Plus 활성화 (데모)")
            st.rerun()
    with c3:
        st.markdown("#### PRO · 연 79,000")
        st.caption("모든 기능 무제한 · 최대 사례 · 우선 업데이트")
        if t == TIER_PRO:
            st.success("이용 중")
        elif st.button("Pro 30일 체험", key="pl_pro", use_container_width=True):
            set_tier(TIER_PRO, 30)
            st.success("Pro 활성화 (데모)")
            st.rerun()

    st.info("실제 결제(토스·카카오페이·Stripe)는 배포 시 연결. 지금은 체험 버튼으로 티어·제한을 검증합니다.")
    if t != TIER_FREE and st.button("무료로 되돌리기 (테스트)"):
        set_tier(TIER_FREE, 0)
        st.rerun()

    st.markdown("#### 왜 구독하나요?")
    st.markdown(
        "- **매일 달라지는 한 줄** — 오늘 할 일 / 피할 일이 具体적으로 나옵니다.\n"
        "- **기록이 쌓일수록 정확해짐** — 타임라인 + 데일리 히스토리가 ‘내 패턴’을 만듭니다.\n"
        "- **필요할 때 깊이** — 심층 리포트와 확장 사례는 결정의 순간에 씁니다."
    )

def render_daily_page(profile_pillars: str, day_stem: str, sewoon_gz: str = "", go_fn=None, row=None, birth_year=None, birth_month=None, birth_day=None):
    """데일리 페이지 본문."""
    inject_product_css()
    st.markdown("### 오늘의 사주 코치")
    if not profile_pillars:
        st.warning("먼저 사주를 등록해 주세요.")
        return

    if not can_use("daily") and get_tier() == TIER_FREE:
        render_upgrade_cta("무료는 하루 1회 오늘의 운세만 볼 수 있습니다. Plus로 무제한 + 히스토리를 여세요.")
        return

    fort = generate_daily_fortune(day_stem, sewoon_gz, row=row, pillars=profile_pillars, birth_year=birth_year, birth_month=birth_month, birth_day=birth_day)
    bump_usage("daily")
    save_daily_history(fort)
    render_daily_hero(fort)

    a, b = st.columns(2)
    with a:
        st.markdown("#### ✅ 오늘 하면 좋은 것")
        for x in fort["good"]:
            st.markdown(f"- {x}")
    with b:
        st.markdown("#### ⚠️ 오늘 피하면 좋은 것")
        for x in fort["bad"]:
            st.markdown(f"- {x}")

    st.caption(f"테마: {', '.join(fort['themes'])} · 관계: {fort['relation']} · 오늘 오행: {fort['day_element']}")

    st.markdown("#### 최근 데일리 기록")
    hist = load_daily_history()
    if get_tier() == TIER_FREE:
        st.caption("전체 히스토리는 Plus 이상")
        if hist:
            h = hist[0]
            st.markdown(f"- **{h.get('date')}** · {h.get('theme')} · {h.get('score')}점")
    else:
        for h in hist[:14]:
            st.markdown(
                f"<div class='timeline-item'><b>{h.get('date')}</b> · {h.get('theme')} · "
                f"<span style='color:#fde68a'>{h.get('score')}점</span><br/>"
                f"<span style='color:#9ca3af;font-size:0.85rem'>{h.get('message','')}</span></div>",
                unsafe_allow_html=True,
            )

def render_timeline_page(dayun: list = None, birth_year: int = None):
    inject_product_css()
    st.markdown("### 인생 기록 타임라인")
    st.caption("실제 사건을 올려 두면 대운·세운과 대조할 수 있습니다. 다시 오게 만드는 두 번째 이유입니다.")

    with st.expander("＋ 사건 기록하기", expanded=True):
        c1, c2 = st.columns(2)
        year = c1.number_input("연도", 1950, 2040, date.today().year, key="tl_year")
        cat = c2.selectbox("분류", ["직업", "연애·결혼", "재물", "건강", "학업", "이동", "기타"], key="tl_cat")
        title = st.text_input("제목", placeholder="예: 첫 이직, 결혼, 사업 시작", key="tl_title")
        note = st.text_area("메모 (선택)", height=70, key="tl_note")
        if st.button("기록 추가", type="primary", key="tl_add"):
            if not (title or "").strip():
                st.error("제목을 입력하세요.")
            else:
                ok, msg = add_timeline_event(int(year), title, cat, note)
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.warning(msg)
                    render_upgrade_cta(msg)

    events = load_timeline()
    if not events:
        st.info("아직 기록이 없습니다. 이직·연애·큰 소비·건강 이슈를 연도별로 남겨 보세요.")
        return

    for e in reversed(events):
        y = e.get("year")
        du_label = ""
        if dayun and birth_year:
            try:
                age = int(y) - int(birth_year)
                for d in dayun:
                    if int(d.get("start_age", 0)) <= age <= int(d.get("end_age", 0)):
                        du_label = f" · 대운 {d.get('ganzhi')}"
                        break
            except Exception:
                pass
        st.markdown(
            f"""<div class="timeline-item">
              <b>{y}</b> · {e.get('category')}{du_label}<br/>
              <span style="font-size:1.05rem;font-weight:700">{e.get('title')}</span>
              <div style="color:#9ca3af;font-size:0.85rem">{e.get('note') or ''}</div>
            </div>""",
            unsafe_allow_html=True,
        )
        if st.button("삭제", key=f"tldel_{e.get('id')}"):
            delete_timeline_event(e.get("id"))
            st.rerun()
