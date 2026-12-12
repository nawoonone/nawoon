# -*- coding: utf-8 -*-
"""
사주 AI 챗봇 · 나운명리 (Celestial Wheel & Crimson Cartouche Edition)
"""
import streamlit as st
import streamlit.components.v1 as components
import os
import sqlite3
import json
import random
import re
import hashlib
import shutil
import time
import base64
from datetime import date, datetime
from collections import Counter

from lunar_python import Solar
import chromadb
from chromadb.utils import embedding_functions
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
import google.generativeai as genai

# ==========================================
# [0] 기본 설정 및 전역 상수
# ==========================================
st.set_page_config(
    page_title="나운명리 · 사주 AI 챗봇",
    page_icon="✦",
    layout="centered",
    initial_sidebar_state="collapsed",
)

PDF_FILES = ["전자책.pdf", "전자책-1.pdf", "uploaded_book.pdf"]
ADMIN_EMAIL = "admin@nawoon.com"
EBOOK_PRICE = 5000
EBOOK_EMAIL = "kss01022654242@gmail.com"

# ==========================================
# [0-1] Celestial Wheel & Crimson Cartouche CSS
# ==========================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700;900&family=Noto+Serif+KR:wght@600;700;900&display=swap');

/* 🚨 Streamlit 기본 헤더/툴바/사이드바 숨김 */
header[data-testid="stHeader"] { display: none !important; }
div[data-testid="stToolbar"] { display: none !important; }
.stDeployButton { display: none !important; }
#MainMenu { display: none !important; }
footer { display: none !important; }
section[data-testid="stSidebar"] { display: none !important; }
button[data-testid="collapsedControl"] { display: none !important; }

/* 전체 밤하늘 배경 */
.stApp {
  background:
    radial-gradient(circle at 78% 14%, rgba(212, 175, 55, 0.14) 0%, rgba(28, 45, 92, 0.22) 28%, transparent 55%),
    radial-gradient(circle at 22% 82%, rgba(30, 50, 105, 0.22) 0%, transparent 50%),
    radial-gradient(circle at 50% 42%, rgba(212, 175, 55, 0.08) 0%, transparent 55%),
    linear-gradient(180deg, #090e21 0%, #070b1a 48%, #050814 100%) !important;
  color: #f5efe2 !important;
  font-family: 'Noto Sans KR', sans-serif !important;
}

/* 모바일 세로 프레임 비율 */
.block-container {
  padding-top: 10px !important;
  padding-bottom: 92px !important;
  max-width: 430px !important;
  margin: 0 auto !important;
  position: relative;
}

/* 전체 시안 프레임 컨테이너 */
.nawoon-frame {
  position: relative;
  border-radius: 26px;
  padding: 14px 14px 18px;
  background:
    radial-gradient(circle at 50% 42%, rgba(235, 196, 98, 0.08) 0%, transparent 58%),
    linear-gradient(180deg, rgba(11, 17, 38, 0.92) 0%, rgba(7, 11, 26, 0.97) 100%);
  border: 1px solid rgba(218, 180, 86, 0.36);
  box-shadow: 0 18px 48px rgba(0, 0, 0, 0.75), inset 0 0 26px rgba(218, 180, 86, 0.06);
  overflow: hidden;
}

.corner-fretwork {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 1;
}

.nawoon-content {
  position: relative;
  z-index: 2;
}

/* 상단 명패 로고 */
.top-plaque-area {
  text-align: center;
  margin-top: 4px;
  margin-bottom: 2px;
}
.plaque-svg {
  width: 124px;
  height: auto;
  display: inline-block;
  filter: drop-shadow(0 10px 18px rgba(0, 0, 0, 0.65));
}

/* 중앙 천문 휠 + 타이틀 + 서브필 */
.wheel-stage {
  text-align: center;
  margin-top: -6px;
}
.wheel-svg {
  width: 100%;
  max-width: 376px;
  height: auto;
  display: block;
  margin: 0 auto;
  filter: drop-shadow(0 0 22px rgba(218, 180, 86, 0.16));
}

.hero-main-title {
  font-family: 'Noto Serif KR', serif !important;
  font-size: 1.62rem !important;
  font-weight: 900 !important;
  line-height: 1.32 !important;
  letter-spacing: -0.01em !important;
  margin-top: -6px !important;
  margin-bottom: 12px !important;
  text-shadow: 0 3px 14px rgba(0, 0, 0, 0.85) !important;
  text-align: center !important;
}
.hero-line-white {
  color: #f8f5ee !important;
  display: block !important;
}
.hero-line-gold {
  color: #e6be62 !important;
  display: block !important;
}
/* HTML이 텍스트로 새어나오는 현상 방지 */
.stMarkdown, .stMarkdown p, .stMarkdown div {
  word-break: keep-all;
}

.feature-pill {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 7px 16px;
  border-radius: 999px;
  background: linear-gradient(180deg, rgba(20, 27, 52, 0.92), rgba(10, 14, 30, 0.95));
  border: 1px solid rgba(218, 180, 86, 0.52);
  box-shadow: 0 4px 14px rgba(0, 0, 0, 0.5), inset 0 0 10px rgba(218, 180, 86, 0.12);
  color: #e9cf8b;
  font-size: 0.78rem;
  font-weight: 700;
  letter-spacing: 0.01em;
  margin-bottom: 14px;
}

/* 시안과 동일한 크림슨 + 골드 이중 테두리 CTA 버튼 */
div.stButton > button[kind="primary"] {
  background: linear-gradient(180deg, #c2293f 0%, #98192b 52%, #7c1221 100%) !important;
  color: #fbf4e4 !important;
  font-family: 'Noto Sans KR', sans-serif !important;
  font-size: 1.02rem !important;
  font-weight: 800 !important;
  letter-spacing: 0.01em !important;
  border-radius: 16px !important;
  border: 2px solid #e5c166 !important;
  box-shadow:
    inset 0 0 0 2px rgba(124, 18, 33, 0.95),
    inset 0 0 0 3.5px rgba(229, 193, 102, 0.55),
    0 8px 24px rgba(0, 0, 0, 0.65),
    0 0 18px rgba(218, 180, 86, 0.2) !important;
  min-height: 54px !important;
  padding: 10px 18px !important;
  transition: transform 0.15s ease, filter 0.15s ease !important;
}
div.stButton > button[kind="primary"]:hover {
  filter: brightness(1.08);
  transform: translateY(-1px);
}

div.stButton > button[kind="secondary"] {
  background: linear-gradient(180deg, rgba(18, 26, 52, 0.95), rgba(10, 15, 32, 0.98)) !important;
  color: #e8c776 !important;
  font-weight: 700 !important;
  border-radius: 13px !important;
  border: 1.5px solid rgba(218, 180, 86, 0.48) !important;
  min-height: 46px !important;
}

/* 사주 팔자 4주 카드 */
.pillar-section {
  background: rgba(10, 16, 36, 0.88);
  border: 1px solid rgba(218, 180, 86, 0.38);
  border-radius: 16px;
  padding: 12px 10px;
  margin: 12px 0;
}
.pillar-header-title {
  font-size: 0.8rem;
  font-weight: 700;
  color: #e8c776;
  margin-bottom: 10px;
  display: block;
}
.pillar-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 6px;
}
.pillar-card {
  border-radius: 12px;
  padding: 10px 4px;
  text-align: center;
  border: 1px solid rgba(218, 180, 86, 0.28);
}
.pillar-label { font-size: 0.65rem; color: rgba(245, 239, 226, 0.65); margin-bottom: 2px; }
.pillar-ganzhi { font-size: 1.2rem; font-weight: 900; margin-bottom: 4px; font-family: 'Noto Serif KR', serif; }
.pillar-elem { font-size: 0.7rem; font-weight: 700; }
.pillar-meaning { font-size: 0.6rem; color: rgba(245, 239, 226, 0.55); margin-top: 2px; }

.elem-water { background: linear-gradient(160deg, #0b1930, #12284a); }
.elem-water .pillar-ganzhi { color: #60a5fa; }
.elem-fire  { background: linear-gradient(160deg, #2b0d14, #42131d); }
.elem-fire  .pillar-ganzhi { color: #f87171; }
.elem-earth { background: linear-gradient(160deg, #241c0a, #36290e); }
.elem-earth .pillar-ganzhi { color: #f3d27a; }
.elem-wood  { background: linear-gradient(160deg, #0b2118, #123325); }
.elem-wood  .pillar-ganzhi { color: #4ade80; }
.elem-metal { background: linear-gradient(160deg, #171c28, #232b3d); }
.elem-metal .pillar-ganzhi { color: #e2e8f0; }

/* 프로필/오늘 운세/채팅/플랜/전자책/간명지 */
.profile-banner {
  background: linear-gradient(135deg, rgba(16, 25, 54, 0.95), rgba(56, 17, 30, 0.85));
  border-radius: 16px;
  padding: 16px;
  text-align: center;
  margin-bottom: 12px;
  border: 1px solid rgba(218, 180, 86, 0.42);
}
.profile-pillars {
  font-size: 1.28rem;
  font-weight: 900;
  color: #f3d27a;
  margin: 6px 0;
  font-family: 'Noto Serif KR', serif;
}
.hero-daily {
  background: linear-gradient(145deg, #101936, #192447, #2c101b);
  border-radius: 16px;
  padding: 20px 16px;
  text-align: center;
  margin-bottom: 14px;
  border: 1px solid rgba(218, 180, 86, 0.42);
}
.hero-title { color: #fff6e0; font-size: 1.2rem; font-weight: 800; margin: 8px 0; font-family: 'Noto Serif KR', serif; }
.hero-desc  { color: #cfc9bc; font-size: 0.85rem; line-height: 1.55; }
.hero-score { color: #f3d27a; font-size: 1.8rem; font-weight: 900; margin-top: 10px; }

.user-bubble {
  background: linear-gradient(135deg, #98192b, #bd253a);
  border: 1px solid rgba(229, 193, 102, 0.6);
  color: #fff8eb;
  border-radius: 14px 14px 2px 14px;
  padding: 12px 16px;
  margin: 8px 0 8px 28px;
  font-size: 0.9rem;
  line-height: 1.5;
}
.bot-bubble {
  background: linear-gradient(145deg, #0d142b, #121b38);
  border: 1px solid rgba(218, 180, 86, 0.36);
  color: #f5efe2;
  border-radius: 14px 14px 14px 2px;
  padding: 14px 16px;
  margin: 8px 28px 8px 0;
  font-size: 0.9rem;
  line-height: 1.6;
}
.bot-bubble .tip {
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px dashed rgba(218, 180, 86, 0.3);
  font-size: 0.75rem;
  color: #e8c776;
}

.plan-card {
  background: linear-gradient(160deg, #0d152e, #152042);
  border: 1px solid rgba(218, 180, 86, 0.38);
  border-radius: 16px;
  padding: 14px 8px;
  text-align: center;
  height: 100%;
}
.plan-title { font-size: 0.98rem; font-weight: 800; color: #fff6e0; margin-bottom: 6px; }
.plan-price { font-size: 1.1rem; font-weight: 900; color: #f3d27a; margin-bottom: 8px; }
.plan-desc  { font-size: 0.73rem; color: #c5bfb2; line-height: 1.45; }

.usage-box {
  background: linear-gradient(135deg, rgba(16, 25, 54, 0.92), rgba(56, 17, 30, 0.85));
  border-radius: 16px;
  padding: 18px;
  text-align: center;
  margin-bottom: 18px;
  border: 1px solid rgba(218, 180, 86, 0.42);
}

.ebook-card {
  background: linear-gradient(145deg, #0d152e, #1d1226);
  border: 1.5px solid #d4af37;
  border-radius: 20px;
  padding: 22px 18px;
  text-align: center;
  margin: 14px 0;
}
.ebook-card h3 { color: #fff4d6; font-size: 1.18rem; margin-bottom: 10px; line-height: 1.4; font-family: 'Noto Serif KR', serif; }
.ebook-price { font-size: 1.75rem; font-weight: 900; color: #f3d27a; margin: 10px 0; }

.ganmyeongji-card {
  background-color: #f9f6f0;
  color: #2c2c2c;
  padding: 28px 22px;
  border-radius: 12px;
  border: 2px solid #c5a03c;
  font-family: 'Noto Serif KR', serif;
  line-height: 2.0;
  font-size: 0.98rem;
  margin-top: 14px;
}
.ganmyeongji-title {
  text-align: center;
  font-size: 1.55rem;
  font-weight: 900;
  color: #5c1620;
  letter-spacing: 0.2em;
  border-bottom: 2px solid #d4c4a8;
  padding-bottom: 12px;
  margin-bottom: 20px;
}
.ganmyeongji-section-title {
  font-weight: 900;
  color: #7d1523;
  font-size: 1.05rem;
  margin-top: 14px;
  margin-bottom: 4px;
}
.ganmyeongji-text {
  color: #2c2c2c;
  font-size: 0.94rem;
  line-height: 1.85;
}

/* ==========================================
   하단 6탭 네비게이션 바 (시안 스타일)
   ========================================== */
.bottom-nav {
  position: fixed;
  bottom: 0;
  left: 50%;
  transform: translateX(-50%);
  width: 100%;
  max-width: 430px;
  background: linear-gradient(180deg, rgba(11, 17, 36, 0.96) 0%, rgba(6, 9, 20, 0.99) 100%);
  backdrop-filter: blur(14px);
  border-top: 1px solid rgba(218, 180, 86, 0.35);
  display: flex;
  justify-content: space-around;
  align-items: center;
  padding: 8px 4px 12px;
  z-index: 9999;
}
.nav-item {
  text-align: center;
  color: #a9b2c7;
  font-size: 0.72rem;
  text-decoration: none !important;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 3px;
  flex: 1;
  transition: all 0.18s ease;
  cursor: pointer;
}
.nav-item:hover, .nav-item.active {
  color: #f3d27a;
}
.nav-item.active .nav-text {
  font-weight: 800;
}
.nav-icon-svg {
  width: 22px;
  height: 22px;
  display: block;
}
.nav-text {
  font-weight: 600;
  font-size: 0.7rem;
  line-height: 1.1;
}

div[data-testid="stChatInput"] {
  background: rgba(7, 11, 26, 0.96) !important;
  border-top: 1px solid rgba(218, 180, 86, 0.35);
  padding-bottom: 76px !important;
}
div[data-testid="stChatInput"] textarea {
  background: rgba(14, 22, 46, 0.95) !important;
  color: #f5efe2 !important;
  border-radius: 24px !important;
  border: 1px solid rgba(218, 180, 86, 0.45) !important;
}

/* ========== 모바일 글자 가독성 (선택적 적용) ========== */
/* 제목 */
h1, h2, h3, h4, h5, h6 {
  color: #f3d27a !important;
}

/* 폼 라벨 - 모바일에서 절대 안 흐려지게 */
[data-testid="stWidgetLabel"],
[data-testid="stWidgetLabel"] p,
[data-testid="stWidgetLabel"] span,
[data-testid="stWidgetLabel"] label,
label[data-testid="stWidgetLabel"],
div[data-testid="stRadio"] > label,
.stRadio > label,
.stDateInput > label,
.stNumberInput > label {
  color: #f3d27a !important;
  -webkit-text-fill-color: #f3d27a !important;
  font-weight: 800 !important;
  font-size: 0.95rem !important;
  opacity: 1 !important;
  visibility: visible !important;
}

/* 라디오 옵션 글자 (남/여) */
div[data-testid="stRadio"] label p,
div[data-testid="stRadio"] label span,
div[data-testid="stRadio"] [data-testid="stMarkdownContainer"] p {
  color: #f5efe2 !important;
  -webkit-text-fill-color: #f5efe2 !important;
  opacity: 1 !important;
  font-weight: 700 !important;
  visibility: visible !important;
}

/* 캡션 */
[data-testid="stCaptionContainer"] p {
  color: #d6d0c4 !important;
  opacity: 1 !important;
}

/* 알림/경고/정보 박스 - 글자 무조건 보이게 */
[data-testid="stAlert"] {
  background: #1a2744 !important;
  border: 1px solid rgba(218,180,86,0.5) !important;
  color: #f5efe2 !important;
}
[data-testid="stAlert"] p,
[data-testid="stAlert"] span,
[data-testid="stAlert"] div {
  color: #f5efe2 !important;
  opacity: 1 !important;
}
/* Streamlit warning (노란 박스) */
div[data-testid="stAlert"][kind="warning"],
div[role="alert"] {
  background: #3d2e0a !important;
  color: #ffe9a8 !important;
}
div[data-testid="stAlert"][kind="warning"] p,
div[data-testid="stAlert"][kind="warning"] span {
  color: #ffe9a8 !important;
}
/* info */
div[data-testid="stAlert"][kind="info"] {
  background: #0d2137 !important;
  color: #c8e1ff !important;
}
div[data-testid="stAlert"][kind="info"] p {
  color: #c8e1ff !important;
}
/* success */
div[data-testid="stAlert"][kind="success"] {
  background: #0d2818 !important;
  color: #b6f3c8 !important;
}
div[data-testid="stAlert"][kind="success"] p {
  color: #b6f3c8 !important;
}
/* error */
div[data-testid="stAlert"][kind="error"] {
  background: #3b1219 !important;
  color: #ffc9d1 !important;
}
div[data-testid="stAlert"][kind="error"] p {
  color: #ffc9d1 !important;
}

/* ===== 입력 필드 숫자/글자 강제 검정 ===== */
[data-testid="stDateInput"] input,
[data-testid="stNumberInput"] input,
[data-baseweb="input"] input,
.stDateInput input,
.stNumberInput input,
input[type="text"],
input[type="number"],
input[type="date"] {
  color: #111111 !important;
  -webkit-text-fill-color: #111111 !important;
  background-color: #ffffff !important;
  opacity: 1 !important;
  caret-color: #111111 !important;
}

/* 날짜 입력 플레이스홀더/값 */
[data-testid="stDateInput"] input::placeholder {
  color: #666666 !important;
  -webkit-text-fill-color: #666666 !important;
  opacity: 1 !important;
}

/* 숫자 입력 컨테이너 */
.stNumberInput div[data-baseweb="input"],
.stDateInput div[data-baseweb="input"] {
  background: #ffffff !important;
}
.stNumberInput button {
  color: #111111 !important;
  background: #f0f0f0 !important;
}

/* expander */
[data-testid="stExpander"] summary span {
  color: #f3d27a !important;
}

/* 버튼 글자 */
div.stButton > button[kind="primary"] {
  color: #fbf4e4 !important;
}
div.stButton > button[kind="secondary"] {
  color: #e8c776 !important;
}

/* 마크다운 기본 본문 (표 셀은 제외하기 위해 범위 제한) */
[data-testid="stMarkdownContainer"] > p,
[data-testid="stMarkdownContainer"] > ul,
[data-testid="stMarkdownContainer"] > ol {
  color: #f5efe2 !important;
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# [1] 상태 관리 및 DB
# ==========================================
def init_db():
    conn = sqlite3.connect("nawoon_users.db")
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        email TEXT PRIMARY KEY,
        usage_count INTEGER DEFAULT 0,
        is_subscribed INTEGER DEFAULT 0,
        plan_type TEXT DEFAULT 'FREE',
        last_usage_date TEXT DEFAULT ''
    )''')
    try:
        c.execute("ALTER TABLE users ADD COLUMN last_usage_date TEXT DEFAULT ''")
    except sqlite3.OperationalError:
        pass
    c.execute('''CREATE TABLE IF NOT EXISTS system (key TEXT PRIMARY KEY, value TEXT)''')
    conn.commit()
    conn.close()

def check_user(email, action="check"):
    if not email:
        return True
    today = date.today().isoformat()
    conn = sqlite3.connect("nawoon_users.db")
    c = conn.cursor()
    c.execute("SELECT usage_count, is_subscribed, last_usage_date FROM users WHERE email=?", (email,))
    row = c.fetchone()

    if not row:
        c.execute("INSERT INTO users (email, usage_count, is_subscribed, last_usage_date) VALUES (?, 0, 0, ?)", (email, today))
        conn.commit()
        usage, sub, last_date = 0, 0, today
    else:
        usage, sub, last_date = row
        if last_date != today:
            c.execute("UPDATE users SET usage_count=0, last_usage_date=? WHERE email=?", (today, email))
            conn.commit()
            usage = 0

    if action == "subscribe":
        c.execute("UPDATE users SET is_subscribed=1, plan_type='PLUS' WHERE email=?", (email,))
        conn.commit()
        conn.close()
        return True
    elif action == "use":
        if sub == 0 and usage >= 3:
            conn.close()
            return False
        c.execute("UPDATE users SET usage_count = usage_count + 1 WHERE email=?", (email,))
        conn.commit()
    conn.close()
    return True

def get_usage(email):
    if not email:
        return (0, 0)
    today = date.today().isoformat()
    conn = sqlite3.connect("nawoon_users.db")
    c = conn.cursor()
    c.execute("SELECT usage_count, is_subscribed, last_usage_date FROM users WHERE email=?", (email,))
    row = c.fetchone()

    if row:
        usage, sub, last_date = row
        if last_date != today:
            usage = 0
            c.execute("UPDATE users SET usage_count=0, last_usage_date=? WHERE email=?", (today, email))
            conn.commit()
    else:
        usage, sub = 0, 0
    conn.close()
    return (usage, sub)

def init_state():
    defaults = {
        "page": "home",
        "chat": [],
        "profile_pillars": "",
        "profile_row": {},
        "profile_meta": {},
        "api_key": "",
        "ai_result": "",
        "email": "guest@nawoon.com",
        "is_admin": False,
        "show_subscribe_modal": False,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

def go(page):
    st.session_state.page = page
    st.query_params["page"] = page
    st.rerun()

def check_admin(email):
    st.session_state.is_admin = (email == ADMIN_EMAIL)

# ==========================================
# [2] 사주 계산 엔진
# ==========================================
STEMS = list("甲乙丙丁戊己庚辛壬癸")
BRANCHES = list("子丑寅卯辰巳午未申酉戌亥")
# 오행별 선명한 컬러 (모바일에서도 또렷하게)
STEM_COLOR = {
    "甲": "#2e7d32", "乙": "#43a047",   # 목 - 초록
    "丙": "#c62828", "丁": "#e53935",   # 화 - 빨강
    "戊": "#c9a227", "己": "#d4af37",   # 토 - 금색
    "庚": "#546e7a", "辛": "#78909c",   # 금 - 은회색
    "壬": "#1565c0", "癸": "#1e88e5",   # 수 - 파랑
}
BRANCH_BG = {
    "子": "#0d2137", "亥": "#0d2137",   # 수 - 짙은 남색
    "寅": "#1b5e20", "卯": "#2e7d32",   # 목 - 초록
    "巳": "#b71c1c", "午": "#c62828",   # 화 - 빨강
    "申": "#cfd8dc", "酉": "#eceff1",   # 금 - 밝은 은색
    "丑": "#c9a227", "辰": "#d4af37",   # 토 - 금색
    "未": "#c9a227", "戌": "#d4af37",
}
BRANCH_FG = {
    "子": "#ffffff", "亥": "#ffffff",
    "寅": "#ffffff", "卯": "#ffffff",
    "巳": "#ffffff", "午": "#ffffff",
    "申": "#1a1a1a", "酉": "#1a1a1a",   # 밝은 배경 → 검정 글자
    "丑": "#1a1a1a", "辰": "#1a1a1a",   # 금색 배경 → 검정 글자
    "未": "#1a1a1a", "戌": "#1a1a1a",
}
ELEMENT = {
    "甲": "목", "乙": "목", "丙": "화", "丁": "화", "戊": "토", "己": "토",
    "庚": "금", "辛": "금", "壬": "수", "癸": "수",
    "子": "수", "丑": "토", "寅": "목", "卯": "목", "辰": "토", "巳": "화",
    "午": "화", "未": "토", "申": "금", "酉": "금", "戌": "토", "亥": "수"
}
ELEM_CLASS = {"목": "elem-wood", "화": "elem-fire", "토": "elem-earth", "금": "elem-metal", "수": "elem-water"}
ELEM_ICON = {"목": "🌳 木", "화": "🔥 火", "토": "⛰️ 土", "금": "⚙️ 金", "수": "💧 水"}
PILLAR_MEANING = {
    "년주": "성장 · 지혜", "월주": "열정 · 직관",
    "일주": "안정 · 신뢰", "시주": "성장 · 확장"
}

def calculate_chart(birth_date, birth_time):
    solar = Solar.fromYmdHms(
        birth_date.year, birth_date.month, birth_date.day,
        birth_time.hour, birth_time.minute, 0
    )
    lunar = solar.getLunar()
    bazi = lunar.getEightChar()
    row = {
        "year_stem": bazi.getYear()[0], "year_branch": bazi.getYear()[1],
        "month_stem": bazi.getMonth()[0], "month_branch": bazi.getMonth()[1],
        "day_stem": bazi.getDay()[0], "day_branch": bazi.getDay()[1],
        "hour_stem": bazi.getTime()[0], "hour_branch": bazi.getTime()[1],
        "birth_year": birth_date.year, "birth_month": birth_date.month, "birth_day": birth_date.day,
        "day_master": bazi.getDay()[0]
    }
    pillars = f"{bazi.getYear()} {bazi.getMonth()} {bazi.getDay()} {bazi.getTime()}"
    return row, pillars

def compute_dayun(row, birth_year, gender):
    ys_i = STEMS.index(row["year_stem"]) if row["year_stem"] in STEMS else 0
    ms_i = STEMS.index(row["month_stem"]) if row["month_stem"] in STEMS else 0
    mb_i = BRANCHES.index(row["month_branch"]) if row["month_branch"] in BRANCHES else 0
    yang_year = (ys_i % 2 == 0)
    is_male = (gender == "남")
    forward = (yang_year and is_male) or ((not yang_year) and (not is_male))
    step = 1 if forward else -1
    dayun = []
    for i in range(8):
        s = (ms_i + step * (i + 1)) % 10
        b = (mb_i + step * (i + 1)) % 12
        sa = 5.0 + i * 10
        dayun.append({
            "ganzhi": STEMS[s] + BRANCHES[b],
            "start_age": int(sa),
            "end_age": int(sa) + 9,
            "start_year": birth_year + int(sa)
        })
    return dayun, forward

def get_daily_fortune(day_master, today_ganzhi="丁未"):
    dm_elem = ELEMENT.get(day_master, "토")
    themes = {
        "화": ("주체·경쟁", f"오늘은 {day_master}(화) 일간인 당신에게 비견의 기운이 흐르는 날이에요. 내 주관을 확실히 세우고 독립적인 결정을 내리기 좋은 날입니다."),
        "목": ("성장·도전", f"오늘은 {day_master}(목) 일간에게 식상의 기운이 가득해요. 마음속 아이디어를 세상 밖으로 꺼내보기 좋은 날입니다."),
        "금": ("결단·정리", f"오늘은 {day_master}(금) 일간에게 재성의 기운이 흐릅니다. 미뤄둔 일을 정리하고 확실한 결정을 내리기 좋습니다."),
        "수": ("지혜·전략", f"오늘은 {day_master}(수) 일간에게 관성의 기운이 찾아왔네요. 책임감 있게 행동하고 원칙을 지키는 것이 무기입니다."),
        "토": ("안정·휴식", f"오늘은 {day_master}(토) 일간에게 인성의 기운이 머뭅니다. 조급해하지 말고 내실을 다지며 에너지를 채우세요."),
    }
    theme, desc = themes.get(dm_elem, themes["토"])
    score = random.randint(68, 88)
    bio = {
        "신체": round(random.uniform(0.5, 0.9), 2),
        "감정": round(random.uniform(-0.8, 0.1), 2),
        "지성": round(random.uniform(0.1, 0.7), 2)
    }
    good = ["내 페이스를 지키며 결정하기", "동료와 역할 나누기", "작은 시도 시작하기"]
    bad = ["불필요한 감정 싸움", "남과 비교하며 조급해하기"]
    return {"theme": theme, "desc": desc, "score": score, "bio": bio, "good": good, "bad": bad, "today": today_ganzhi}

def analyze_saju(row):
    if not row:
        return ""
    elements = []
    for key in ["year_stem", "month_stem", "day_stem", "hour_stem",
                "year_branch", "month_branch", "day_branch", "hour_branch"]:
        val = row.get(key, "")
        if val in ELEMENT:
            elements.append(ELEMENT[val])

    counts = Counter(elements)
    day_stem = row.get("day_stem", "")
    day_elem = ELEMENT.get(day_stem, "")
    month_branch = row.get("month_branch", "")
    month_elem = ELEMENT.get(month_branch, "")

    saeng = {"목": "화", "화": "토", "토": "금", "금": "수", "수": "목"}
    geuk = {"목": "토", "토": "수", "수": "화", "화": "금", "금": "목"}

    if month_elem == day_elem or saeng.get(month_elem) == day_elem:
        strength = "신강(身強)"
        strength_desc = "기운이 넘치고 주관이 뚜렷한 편입니다. 때로는 유연함을 기르는 것이 좋습니다."
    elif geuk.get(month_elem) == day_elem:
        strength = "신약(身弱)"
        strength_desc = "기운이 섬세하고 주변 환경에 민감합니다. 자신을 보호하고 채워주는 노력이 필요합니다."
    else:
        strength = "중화(中和)"
        strength_desc = "기운이 균형을 이루고 있어 안정적입니다. 균형을 유지하는 것이 곧 강점입니다."

    if counts:
        strongest_elem = counts.most_common(1)[0][0]
        weakest_elem = [e for e in ["목", "화", "토", "금", "수"] if counts.get(e, 0) == 0]
        weakest_str = ", ".join(weakest_elem) if weakest_elem else min(counts, key=counts.get)
    else:
        strongest_elem = "알 수 없음"
        weakest_str = "알 수 없음"
        weakest_elem = []

    analysis = (
        f"당신의 사주 원국은 8글자 중 {strongest_elem}의 기운이 가장 강하고, "
        f"{weakest_str}의 기운이 상대적으로 약합니다. "
        f"일간({day_stem})의 강약은 {strength}으로, {strength_desc} "
    )
    if weakest_elem:
        elem_advice = {
            "목": "숲이나 공원을 자주 걷고, 새로운 것을 배우거나 기획하는 활동이 도움이 됩니다.",
            "화": "햇빛을 쬐고, 밝은 색상의 옷을 입거나 사람들과 어울려 에너지를 나누세요.",
            "토": "규칙적인 생활과 안정적인 루틴을 만들고, 땅을 밟으며 산책하는 것이 좋습니다.",
            "금": "불필요한 물건을 정리하고, 결단력을 기르며, 명상이나 근력 운동을 추천합니다.",
            "수": "충분한 수분을 섭취하고, 물과 관련된 공간(바다, 강)을 찾거나 유연한 사고를 기르세요."
        }
        analysis += f"부족한 {weakest_str}의 기운을 채우기 위해 {elem_advice.get(weakest_elem[0], '균형 잡힌 생활을 유지하세요')}"
    else:
        analysis += "오행이 골고루 분포되어 있어 큰 결핍은 없습니다. 다만 과한 오행을 조절하는 지혜가 필요합니다."
    return analysis

# ==========================================
# [4] RAG + 답변 생성 엔진
# ==========================================
def get_file_hash(filepaths):
    hasher = hashlib.md5()
    for path in sorted(filepaths):
        if os.path.exists(path):
            with open(path, "rb") as f:
                for chunk in iter(lambda: f.read(8192), b""):
                    hasher.update(chunk)
    return hasher.hexdigest()

def clean_pdf_text(text):
    text = re.sub(r'(classics engine|categories|primary classics|sub_topics|code|name|desc|title)[:\s]*', '', text, flags=re.IGNORECASE)
    text = re.sub(r'[^\w\s\.\,\!\?\~\-가-힣]', ' ', text)
    text = re.sub(r'\b[A-Za-z_]+\b', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

@st.cache_resource
def get_chroma_client():
    return chromadb.PersistentClient(path="./chroma_db")

def auto_learn_pdf():
    existing_pdfs = [f for f in PDF_FILES if os.path.exists(f)]
    if not existing_pdfs:
        return
    current_hash = get_file_hash(existing_pdfs)
    conn = sqlite3.connect("nawoon_users.db")
    c = conn.cursor()
    c.execute("SELECT value FROM system WHERE key='merged_pdf_hash'")
    row = c.fetchone()
    saved_hash = row[0] if row else None
    conn.close()

    if current_hash != saved_hash:
        with st.spinner("📖 전자책을 감지했습니다. 지식베이스를 구축합니다..."):
            if os.path.exists("./chroma_db"):
                try:
                    shutil.rmtree("./chroma_db")
                except Exception:
                    pass
            st.cache_resource.clear()
            client = chromadb.PersistentClient(path="./chroma_db")

            try:
                client.delete_collection(name="nawoon_saju")
            except Exception:
                pass

            collection = client.get_or_create_collection(
                name="nawoon_saju",
                embedding_function=embedding_functions.DefaultEmbeddingFunction()
            )
            raw_text = ""
            for pdf_path in existing_pdfs:
                try:
                    reader = PdfReader(pdf_path)
                    raw_text += f"\n\n[출처: {pdf_path}]\n" + "".join(
                        [p.extract_text() or "" for p in reader.pages]
                    )
                except Exception:
                    continue
            cleaned_text = clean_pdf_text(raw_text)
            chunks = RecursiveCharacterTextSplitter(
                chunk_size=800, chunk_overlap=150
            ).split_text(cleaned_text)
            batch_size = 100
            for i in range(0, len(chunks), batch_size):
                collection.add(
                    documents=chunks[i:i + batch_size],
                    metadatas=[{"source": "통합전자책"} for _ in chunks[i:i + batch_size]],
                    ids=[f"chunk_{i + j}" for j in range(len(chunks[i:i + batch_size]))]
                )
            conn = sqlite3.connect("nawoon_users.db")
            c = conn.cursor()
            c.execute(
                "INSERT OR REPLACE INTO system (key, value) VALUES ('merged_pdf_hash', ?)",
                (current_hash,)
            )
            conn.commit()
            conn.close()
            st.success(f"✅ 전자책에서 {len(chunks)}개 지식이 학습되었습니다!")

def get_chroma_collection():
    client = get_chroma_client()
    return client.get_or_create_collection(
        name="nawoon_saju",
        embedding_function=embedding_functions.DefaultEmbeddingFunction()
    )

def find_snippet(raw_context, keywords, max_len=80):
    cleaned = clean_pdf_text(raw_context)
    sentences = re.split(r'[.。!]', cleaned)
    for s in sentences:
        s = s.strip()
        if 15 <= len(s) <= max_len and any(k in s for k in keywords):
            if any(bad in s for bad in ['?', 'Page', 'pypdf', 'json', '{', '}']):
                continue
            return s
    return None

EBOOK_GUIDE = (
    "\n\n📚 **더 깊이 있는 해석이 필요하시다면**\n"
    f"전자책 『타고난 사주 팔자, 내 편으로 만드는 실전 개운법』을 추천드립니다. "
    f"60갑자 전수 백과 · 2026~2027 세운 대응 · 유명인 16인 명식 분석이 담겨 있습니다.\n"
    f"👉 **가격 {EBOOK_PRICE:,}원** | 구매 문의: `{EBOOK_EMAIL}`\n"
    "또는 전문가 1:1 상담을 통해 더 정밀한 가이드를 받아보세요."
)

def is_hard_question(question: str) -> bool:
    hard_keywords = [
        "정확한 날짜", "며칠", "몇 시", "구체적인 사람 이름", "누가",
        "복권", "당첨", "로또", "주식 종목", "코인 추천",
        "수술", "암", "사망", "죽을", "자살",
        "법적", "소송", "재판", "변호사",
        "처방", "약", "병원 진단"
    ]
    q = question.lower()
    return any(k in q for k in hard_keywords)

def generate_curated_answer(question, saju_context, row, raw_context):
    if row is None:
        row = {}
    q = question.lower()
    saju_analysis = analyze_saju(row)

    if is_hard_question(question):
        return (
            f"'{question}'에 대한 질문은 사주만으로 단정하기 어려운 영역입니다. "
            f"당신의 사주 원국을 보면 {saju_analysis} "
            f"하지만 구체적인 날짜·종목·진단 등은 전문가의 종합 상담이 더 안전합니다."
            + EBOOK_GUIDE
        )

    day_master = row.get("day_stem", "")
    day_elem = ELEMENT.get(day_master, "")

    if any(k in q for k in ["이사", "이주", "방향", "집", "주거", "부동산"]):
        base = (
            f"새로운 공간으로의 이동을 고민하고 계시군요. "
            f"사주를 살펴보면, {saju_analysis} "
            f"이사 방향은 부족한 오행을 보충해주는 쪽이 좋습니다. "
        )
        snippet = find_snippet(raw_context, ["이사", "방향", "용신", "공간"])
        if snippet:
            base += f"전자책에 따르면 \"{snippet}\"라고 조언합니다. "
        base += "지금은 서두르기보다 내실을 다진 뒤 움직이는 편이 더 유리합니다."
        return base

    if any(k in q for k in ["사업", "창업", "동업", "아이템", "자영업"]):
        industry = {
            "목": "교육·출판·디자인·컨설팅",
            "화": "IT·미디어·뷰티·엔터",
            "토": "부동산·요식·유통·플랫폼",
            "금": "금융·의료·법무·정밀기술",
            "수": "무역·여행·심리상담·유통"
        }.get(day_elem, "자신의 전문성을 살릴 수 있는 분야")
        base = (
            f"새로운 도전을 앞두고 설렘과 불안이 교차하시겠어요. "
            f"원국을 분석해보면 {saju_analysis} "
            f"{day_elem} 기운을 살릴 수 있는 {industry} 쪽이 강점과 잘 맞습니다. "
        )
        snippet = find_snippet(raw_context, ["사업", "창업", "동업", "업종"])
        if snippet:
            base += f"전자책의 기록에 따르면 \"{snippet}\"라고 조언합니다. "
        base += "작은 검증부터 시작해 자신감을 쌓아보세요."
        return base

    if any(k in q for k in ["이직", "승진", "직장", "취업", "커리어", "일자리"]):
        base = (
            f"커리어의 갈림길에 서 계시는군요. "
            f"사주를 살펴보면 {saju_analysis} "
            f"현재 기반을 다지는 시기라면 무리한 이동보다 전문성과 네트워크를 키우는 준비가 중요합니다. "
        )
        snippet = find_snippet(raw_context, ["이직", "승진", "직업", "관운", "직장"])
        if snippet:
            base += f"전자책에서는 \"{snippet}\"라고 강조합니다. "
        base += "준비가 탄탄할수록 더 큰 기회를 잡을 수 있습니다."
        return base

    if any(k in q for k in ["결혼", "연애", "인연", "배우자", "애정", "재회"]):
        base = (
            f"인연에 대한 마음이 깊으시군요. "
            f"사주를 살펴보면 {saju_analysis} "
            f"진정한 인연은 조후와 용신이 균형을 이루는 시기에 성사되는 경우가 많습니다. "
        )
        snippet = find_snippet(raw_context, ["결혼", "연애", "인연", "배우자", "도화"])
        if snippet:
            base += f"전자책에 따르면 \"{snippet}\"라고 합니다. "
        base += "조급해하지 마시고, 자신을 먼저 채우는 시간이 곧 인연을 당기는 힘이 됩니다."
        return base

    if any(k in q for k in ["재물", "돈", "투자", "부자", "수입", "금전"]):
        base = (
            f"재물에 대한 고민이 있으시군요. "
            f"사주를 살펴보면 {saju_analysis} "
            f"재성은 노력과 타이밍이 만날 때 커집니다. "
        )
        snippet = find_snippet(raw_context, ["재물", "재성", "투자", "부귀"])
        if snippet:
            base += f"전자책에서는 \"{snippet}\"라고 조언합니다. "
        base += "지금은 큰 베팅보다 안정적인 흐름을 만드는 편이 유리합니다."
        return base

    if any(k in q for k in ["건강", "질병", "몸", "컨디션"]):
        base = (
            f"건강은 모든 운의 기초입니다. "
            f"사주를 살펴보면 {saju_analysis} "
            f"부족한 오행과 관련된 장부를 특히 챙기세요. "
        )
        snippet = find_snippet(raw_context, ["건강", "오행", "장부", "수면"])
        if snippet:
            base += f"전자책에서는 \"{snippet}\"라고 강조합니다. "
        base += "수면·수분·규칙적 식사, 이 세 가지를 지키는 것만으로도 큰 차이가 납니다."
        return base

    if any(k in q for k in ["힘들", "우울", "불안", "스트레스", "고민", "포기"]):
        base = (
            f"지금 많이 지쳐 있으시군요. 그 마음 충분히 이해합니다. "
            f"사주를 살펴보면 {saju_analysis} "
            f"당신은 감수성이 깊어 기쁨도 슬픔도 크게 느끼는 사람입니다. "
        )
        snippet = find_snippet(raw_context, ["인성", "감정", "내면"])
        if snippet:
            base += f"전자책에서는 \"{snippet}\"라고 위로합니다. "
        base += "잠시 멈추고 스스로를 돌보는 것이 가장 중요합니다. 다시 빛나는 순간이 옵니다."
        return base

    if any(k in q for k in ["올해", "운세", "흐름", "2026", "2027", "신년"]):
        base = (
            f"앞날에 대한 기대와 궁금증이 크시군요. "
            f"사주를 살펴보면 {saju_analysis} "
            f"2026 병오년은 확산과 열정의 해, 2027 정미년은 수확과 정리의 해입니다. "
        )
        snippet = find_snippet(raw_context, ["2027", "정미", "병오", "세운"])
        if snippet:
            base += f"전자책에 따르면 \"{snippet}\"라고 분석합니다. "
        base += "지금 벌여놓은 일을 정리하고 진짜 내 것이 되는 것에 집중하세요."
        return base

    base = (
        f"'{question}'에 대해 고민이 많으시군요. 그 마음 충분히 이해합니다. "
        f"당신의 사주 원국을 분석해보면, {saju_analysis} "
    )
    snippet = find_snippet(raw_context, ["사주", "운명", "기질", "흐름", "인생"])
    if snippet:
        base += f"전자책의 기록에 따르면 \"{snippet}\"라고 전합니다. "
    base += (
        "심리학적으로는 지금의 고민을 '문제'가 아닌 '성장의 기회'로 바라보세요. "
        "자신의 기질을 이해하고 받아들일 때 비로소 운명의 주인이 될 수 있습니다."
    )
    if random.random() < 0.35:
        base += EBOOK_GUIDE
    return base

def format_bot_reply(text: str) -> str:
    text = text.replace("\n\n", "<br><br>").replace("\n", "<br>")
    return f'<div class="bot-bubble">{text}<div class="tip">✦ Tip · 사주는 방향을 제시할 뿐, 최종 선택은 본인의 마음입니다.</div></div>'

def chat_like_human(question, saju_context, mode="chat", row=None):
    collection = get_chroma_collection()
    raw_context = ""
    try:
        if collection.count() > 0:
            search_query = f"{saju_context} {question}"
            results = collection.query(query_texts=[search_query], n_results=3)
            raw_context = "\n\n".join(results["documents"][0]) if results.get("documents") else ""
    except Exception:
        raw_context = ""

    api_key = st.session_state.get("api_key", "") or os.environ.get("GEMINI_API_KEY", "")
    saju_analysis = analyze_saju(row)

    if is_hard_question(question) and mode == "chat":
        return generate_curated_answer(question, saju_context, row, raw_context), True

    if not api_key:
        if mode == "report" and row:
            return generate_offline_ganmyeongji(row, raw_context), True
        return generate_curated_answer(question, saju_context, row, raw_context), True

    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-1.5-flash")

        if mode == "report":
            prompt = f"""
당신은 30년 경력의 노련한 철학관 원장님입니다.
사용자의 사주를 풀이한 '전통 간명지(看命紙)'를 작성해 주세요.
절대 번호나 기호를 쓰지 말고, '명국(命局)의 대요', '성정(性情)', '직업(職業)', '재물(財物)', '대운(大運)' 5가지 소제목으로 줄글 형태의 문어체(~이다)로 작성하세요.

[사주 정보]: {saju_context}
[사주 원국 분석]: {saju_analysis}
[참고 지식베이스]: {raw_context[:2000]}
"""
        else:
            prompt = f"""
당신은 심리학적 통찰력과 명리학을 겸비한 최고의 상담가입니다.
[상담 원칙]
1. 먼저 내담자의 감정에 깊이 공감하고 위로하세요.
2. 내담자의 사주 원국({saju_analysis})을 분석하여 구체적인 근거를 제시하세요.
3. 실질적이고 현실적인 대안(행동 지침)을 1~2가지 제시하세요.
4. 절대 지식베이스의 문장을 그대로 복사하지 말고, 자연스러운 대화체로 풀어내세요.
5. 번호나 목록 기호를 쓰지 말고 줄글로 작성하세요.
6. 답변하기 어려운 주제(정확한 날짜, 종목 추천, 의료·법률 진단 등)는 솔직히 한계를 말하고, 전자책 구매(가격 5,000원, 문의 {EBOOK_EMAIL}) 또는 전문가 상담을 권유하세요.

[사주 정보]: {saju_context}
[사주 원국 분석]: {saju_analysis}
[참고 지식베이스]: {raw_context[:1500]}
[사용자 질문]: {question}
"""
        response = model.generate_content(prompt)
        return response.text, False
    except Exception:
        return generate_curated_answer(question, saju_context, row, raw_context), True

def generate_offline_ganmyeongji(row, raw_context):
    analysis = analyze_saju(row)
    day = row.get("day_stem", "")
    return f"""
<div class="ganmyeongji-section-title">명국(命局)의 대요</div>
<div class="ganmyeongji-text">{analysis}</div>
<div class="ganmyeongji-section-title">성정(性情)</div>
<div class="ganmyeongji-text">일간 {day}의 기질이 중심을 이룬다. 섬세함과 추진력이 공존하며, 관찰력과 집중력이 장점이다. 지나친 완벽주의로 스스로를 소진하지 않도록 주의가 필요하다.</div>
<div class="ganmyeongji-section-title">직업(職業)</div>
<div class="ganmyeongji-text">전문성과 신뢰를 바탕으로 한 분야가 유리하다. 무리한 이동보다 현재 위치에서 깊이를 더하는 전략이 성공의 열쇠가 된다.</div>
<div class="ganmyeongji-section-title">재물(財物)</div>
<div class="ganmyeongji-text">재물은 노력과 타이밍이 만날 때 커진다. 안정적인 흐름을 만들고 큰 베팅은 신중히 결정하는 편이 좋다.</div>
<div class="ganmyeongji-section-title">대운(大運)</div>
<div class="ganmyeongji-text">지금은 기반을 다지는 구간이다. 서두르지 말고 준비에 충실하면, 다가오는 운의 파도에서 더 큰 기회를 잡을 수 있다.</div>
"""

def format_to_ganmyeongji(text):
    sections = re.split(r'(명국|성정|직업|재물|대운)', text)
    html = ""
    for part in sections:
        if part in ["명국", "성정", "직업", "재물", "대운"]:
            html += f'<div class="ganmyeongji-section-title">{part}</div>'
        else:
            cleaned = part.strip()
            if cleaned:
                html += f'<div class="ganmyeongji-text">{cleaned}</div>'
    return html if html else f'<div class="ganmyeongji-text">{text}</div>'

# ==========================================
# [5] 시안 동일 SVG / UI 렌더 헬퍼
# ==========================================
CORNER_SVG = """
<svg class="corner-fretwork" viewBox="0 0 430 760" preserveAspectRatio="none">
  <defs>
    <linearGradient id="goldLine" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#f5dc93" stop-opacity="0.78"/>
      <stop offset="50%" stop-color="#c99c38" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#f5dc93" stop-opacity="0.72"/>
    </linearGradient>
  </defs>
  <!-- 외곽/내곽 골드 라인 -->
  <rect x="10" y="10" width="410" height="740" rx="18" fill="none" stroke="url(#goldLine)" stroke-width="1.2"/>
  <rect x="17" y="17" width="396" height="726" rx="14" fill="none" stroke="rgba(218,180,86,0.22)" stroke-width="0.9"/>
  <!-- 좌상단 전통 격자 -->
  <path d="M17 78 H48 V48 H78 V17 M17 58 H32 V32 H58 V17 M28 78 V62 H62 V28 H78"
        fill="none" stroke="#e4be63" stroke-width="1.5" opacity="0.75"/>
  <!-- 우상단 전통 격자 -->
  <path d="M413 78 H382 V48 H352 V17 M413 58 H398 V32 H372 V17 M402 78 V62 H368 V28 H352"
        fill="none" stroke="#e4be63" stroke-width="1.5" opacity="0.75"/>
  <!-- 우상단 배경 천문 원호 -->
  <circle cx="385" cy="85" r="105" fill="none" stroke="rgba(218,180,86,0.16)" stroke-width="1"/>
  <circle cx="385" cy="85" r="82" fill="none" stroke="rgba(218,180,86,0.12)" stroke-width="0.8"/>
  <line x1="280" y1="85" x2="430" y2="85" stroke="rgba(218,180,86,0.13)" stroke-width="0.8"/>
  <line x1="385" y1="0" x2="385" y2="190" stroke="rgba(218,180,86,0.13)" stroke-width="0.8"/>
  <!-- 좌상단 별자리 -->
  <polyline points="42,155 76,138 114,162 96,196 62,188" fill="none" stroke="#e6c471" stroke-width="1.1" opacity="0.55"/>
  <circle cx="42" cy="155" r="2.2" fill="#ffe7a3"/><circle cx="76" cy="138" r="2.6" fill="#ffe7a3"/>
  <circle cx="114" cy="162" r="2.2" fill="#ffe7a3"/><circle cx="96" cy="196" r="2" fill="#ffe7a3"/>
  <circle cx="62" cy="188" r="2" fill="#ffe7a3"/>
  <!-- 우상단 별자리 -->
  <polyline points="325,126 355,104 388,122 372,152" fill="none" stroke="#e6c471" stroke-width="1.1" opacity="0.55"/>
  <circle cx="325" cy="126" r="2" fill="#ffe7a3"/><circle cx="355" cy="104" r="2.5" fill="#ffe7a3"/>
  <circle cx="388" cy="122" r="2.2" fill="#ffe7a3"/><circle cx="372" cy="152" r="2" fill="#ffe7a3"/>
  <!-- 좌하단 별자리 -->
  <polyline points="46,565 82,535 124,548 104,588 64,596" fill="none" stroke="#e6c471" stroke-width="1.1" opacity="0.5"/>
  <circle cx="46" cy="565" r="2" fill="#ffe7a3"/><circle cx="82" cy="535" r="2.4" fill="#ffe7a3"/>
  <circle cx="124" cy="548" r="2" fill="#ffe7a3"/><circle cx="104" cy="588" r="2.2" fill="#ffe7a3"/>
  <!-- 우하단 별자리 -->
  <polyline points="325,525 362,508 394,536 374,568" fill="none" stroke="#e6c471" stroke-width="1.1" opacity="0.5"/>
  <circle cx="325" cy="525" r="2" fill="#ffe7a3"/><circle cx="362" cy="508" r="2.4" fill="#ffe7a3"/>
  <circle cx="394" cy="536" r="2.2" fill="#ffe7a3"/>
</svg>
"""

PLAQUE_SVG = """
<svg class="plaque-svg" viewBox="0 0 180 210">
  <defs>
    <linearGradient id="crimsonGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#b92338"/>
      <stop offset="55%" stop-color="#8c1525"/>
      <stop offset="100%" stop-color="#690d1a"/>
    </linearGradient>
    <linearGradient id="goldTrim" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#f7df99"/>
      <stop offset="50%" stop-color="#d2a33e"/>
      <stop offset="100%" stop-color="#f2d282"/>
    </linearGradient>
  </defs>
  <!-- 외곽 골드 문양 테두리 -->
  <path d="M44 12 H136 C144 12 150 18 150 26 C158 26 164 32 164 40 V158 C164 166 158 172 150 172 C148 186 136 196 120 196 H60 C44 196 32 186 30 172 C22 172 16 166 16 158 V40 C16 32 22 26 30 26 C30 18 36 12 44 12 Z"
        fill="#131a33" stroke="url(#goldTrim)" stroke-width="2.5"/>
  <!-- 붉은 명패 본체 -->
  <path d="M48 20 H132 C138 20 143 25 143 31 C150 31 155 36 155 42 V154 C155 160 150 165 143 165 C141 177 131 186 117 186 H63 C49 186 39 177 37 165 C30 165 25 160 25 154 V42 C25 36 30 31 37 31 C37 25 42 20 48 20 Z"
        fill="url(#crimsonGrad)" stroke="#f0cf7d" stroke-width="2"/>
  <!-- 내부 골드 라인 -->
  <path d="M52 26 H128 C133 26 137 30 137 35 C143 35 148 40 148 46 V150 C148 156 143 161 137 161 C135 171 126 179 113 179 H67 C54 179 45 171 43 161 C37 161 32 156 32 150 V46 C32 40 37 35 43 35 C43 30 47 26 52 26 Z"
        fill="none" stroke="rgba(247,223,153,0.55)" stroke-width="1.2"/>
  <text x="90" y="76" text-anchor="middle" fill="#fbf3df" font-family="'Noto Serif KR', serif" font-size="38" font-weight="900">나운</text>
  <text x="90" y="122" text-anchor="middle" fill="#fbf3df" font-family="'Noto Serif KR', serif" font-size="38" font-weight="900">명리</text>
  <text x="90" y="152" text-anchor="middle" fill="#f3d27a" font-family="'Noto Sans KR', sans-serif" font-size="11.5" font-weight="800" letter-spacing="1.2">NAUN MYUNGRI</text>
</svg>
"""

WHEEL_SVG = """
<svg class="wheel-svg" viewBox="0 0 420 350">
  <defs>
    <radialGradient id="wheelGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#f3d27a" stop-opacity="0.22"/>
      <stop offset="55%" stop-color="#223466" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#070b1a" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="goldStroke" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#fae39c"/>
      <stop offset="50%" stop-color="#cca03d"/>
      <stop offset="100%" stop-color="#f4d586"/>
    </linearGradient>
    <linearGradient id="cloudGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#293d75"/>
      <stop offset="100%" stop-color="#141f42"/>
    </linearGradient>
  </defs>

  <circle cx="210" cy="175" r="168" fill="url(#wheelGlow)"/>

  <!-- 외곽 3중 천문 링 -->
  <circle cx="210" cy="175" r="142" fill="none" stroke="url(#goldStroke)" stroke-width="2.2"/>
  <circle cx="210" cy="175" r="134" fill="none" stroke="rgba(244,213,134,0.65)" stroke-width="1.2"/>
  <circle cx="210" cy="175" r="102" fill="none" stroke="url(#goldStroke)" stroke-width="1.8"/>
  <circle cx="210" cy="175" r="95" fill="none" stroke="rgba(244,213,134,0.45)" stroke-width="1" stroke-dasharray="3 3"/>
  <circle cx="210" cy="175" r="64" fill="none" stroke="url(#goldStroke)" stroke-width="1.5"/>

  <!-- 12분할 방사선 & 8방위 선 -->
  <g stroke="rgba(244,213,134,0.42)" stroke-width="1">
    <line x1="210" y1="33" x2="210" y2="317"/>
    <line x1="68" y1="175" x2="352" y2="175"/>
    <line x1="110" y1="75" x2="310" y2="275"/>
    <line x1="310" y1="75" x2="110" y2="275"/>
    <line x1="139" y1="52" x2="281" y2="298"/>
    <line x1="281" y1="52" x2="139" y2="298"/>
    <line x1="87" y1="104" x2="333" y2="246"/>
    <line x1="333" y1="104" x2="87" y2="246"/>
  </g>

  <!-- 외곽 링 빛나는 노드 -->
  <circle cx="210" cy="33" r="4" fill="#fff0be"/>
  <circle cx="210" cy="317" r="4" fill="#fff0be"/>
  <circle cx="68" cy="175" r="4.5" fill="#fff0be"/>
  <circle cx="352" cy="175" r="4.5" fill="#fff0be"/>
  <circle cx="110" cy="75" r="3.2" fill="#f3d27a"/>
  <circle cx="310" cy="75" r="3.2" fill="#f3d27a"/>
  <circle cx="110" cy="275" r="3.2" fill="#f3d27a"/>
  <circle cx="310" cy="275" r="3.2" fill="#f3d27a"/>

  <!-- 휠 내부 별자리 라인 -->
  <g stroke="#f5d98e" stroke-width="1.15" fill="none" opacity="0.85">
    <polyline points="176,84 194,74 212,88 198,100"/>
    <polyline points="236,82 256,94 244,112 226,102"/>
    <polyline points="118,142 136,130 152,146 134,160"/>
    <polyline points="274,136 296,148 286,166 266,154"/>
    <polyline points="124,212 144,202 156,220 136,230"/>
    <polyline points="266,210 288,202 298,222 276,230"/>
    <polyline points="178,256 198,246 218,262 198,272"/>
    <polyline points="236,256 258,248 268,266 246,274"/>
  </g>
  <g fill="#fff2c2">
    <circle cx="176" cy="84" r="2"/><circle cx="194" cy="74" r="2.4"/><circle cx="212" cy="88" r="2"/>
    <circle cx="236" cy="82" r="2"/><circle cx="256" cy="94" r="2.3"/><circle cx="244" cy="112" r="1.9"/>
    <circle cx="118" cy="142" r="2"/><circle cx="136" cy="130" r="2.2"/><circle cx="152" cy="146" r="2"/>
    <circle cx="274" cy="136" r="2"/><circle cx="296" cy="148" r="2.3"/><circle cx="286" cy="166" r="2"/>
    <circle cx="124" cy="212" r="2"/><circle cx="144" cy="202" r="2.2"/><circle cx="156" cy="220" r="1.9"/>
    <circle cx="266" cy="210" r="2"/><circle cx="288" cy="202" r="2.2"/><circle cx="298" cy="222" r="2"/>
    <circle cx="178" cy="256" r="2"/><circle cx="198" cy="246" r="2.3"/><circle cx="218" cy="262" r="2"/>
    <circle cx="236" cy="256" r="2"/><circle cx="258" cy="248" r="2.2"/><circle cx="268" cy="266" r="2"/>
  </g>

  <!-- 중심 8각 황금 별 -->
  <polygon points="210,104 222,156 274,175 222,194 210,246 198,194 146,175 198,156"
           fill="url(#goldStroke)" stroke="#fff4cc" stroke-width="1" opacity="0.95"/>
  <polygon points="210,126 218,167 252,175 218,183 210,224 202,183 168,175 202,167"
           fill="#e8c368" opacity="0.9"/>

  <!-- 중심 태극 문양 -->
  <circle cx="210" cy="175" r="23" fill="#0d152e" stroke="#f7df99" stroke-width="2.2"/>
  <path d="M210,154 A21,21 0 0,1 210,196 A10.5,10.5 0 0,1 210,175 A10.5,10.5 0 0,0 210,154 Z" fill="#c7283e"/>
  <path d="M210,196 A21,21 0 0,1 210,154 A10.5,10.5 0 0,1 210,175 A10.5,10.5 0 0,0 210,196 Z" fill="#1e498a"/>
  <circle cx="210" cy="164.5" r="3.4" fill="#1e498a"/>
  <circle cx="210" cy="185.5" r="3.4" fill="#f7df99"/>

  <!-- 4방향 전통 구름 (좌상·우상·좌하·우하) -->
  <g transform="translate(64, 114)" fill="url(#cloudGrad)" stroke="#e5c166" stroke-width="1.3">
    <path d="M6 20 C2 20 0 16 3 13 C2 8 8 4 14 6 C18 1 28 1 32 7 C38 6 44 10 43 16 C46 18 44 22 39 22 H12 C9 22 7 21 6 20 Z"/>
    <path d="M12 15 Q20 11 27 15" fill="none" stroke="#f5dc93" stroke-width="1"/>
  </g>
  <g transform="translate(292, 92)" fill="url(#cloudGrad)" stroke="#e5c166" stroke-width="1.3">
    <path d="M8 22 C3 22 1 17 5 14 C4 8 11 4 18 6 C23 0 35 1 40 8 C47 7 53 12 51 18 C54 20 51 24 46 24 H14 C11 24 9 23 8 22 Z"/>
    <path d="M16 16 Q26 11 35 16" fill="none" stroke="#f5dc93" stroke-width="1.1"/>
  </g>
  <g transform="translate(76, 224)" fill="url(#cloudGrad)" stroke="#e5c166" stroke-width="1.3">
    <path d="M7 21 C2 21 0 16 4 13 C3 8 10 4 16 6 C21 1 32 1 37 7 C43 6 49 11 47 17 C50 19 48 23 43 23 H13 C10 23 8 22 7 21 Z"/>
    <path d="M14 15 Q23 11 31 15" fill="none" stroke="#f5dc93" stroke-width="1"/>
  </g>
  <g transform="translate(274, 220)" fill="url(#cloudGrad)" stroke="#e5c166" stroke-width="1.3">
    <path d="M8 23 C3 23 1 18 5 15 C4 9 11 4 18 6 C24 0 36 1 41 8 C48 7 54 12 52 19 C55 21 52 25 47 25 H15 C11 25 9 24 8 23 Z"/>
    <path d="M16 17 Q27 12 36 17" fill="none" stroke="#f5dc93" stroke-width="1.1"/>
  </g>
</svg>
"""

NAV_ICONS = {
    "home": '<svg class="nav-icon-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M3 10.5L12 3.5L21 10.5"/><path d="M5 10V20H19V10"/><path d="M10 20V14H14V20"/></svg>',
    "chat": '<svg class="nav-icon-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M20 14.5C20 16.4 18.2 18 16 18H9L5 21V17.6C3.8 16.8 3 15.7 3 14.5V8.5C3 6.5 4.8 5 7 5H16C18.2 5 20 6.5 20 8.5V14.5Z"/><circle cx="8.5" cy="11.5" r="1" fill="currentColor"/><circle cx="12" cy="11.5" r="1" fill="currentColor"/><circle cx="15.5" cy="11.5" r="1" fill="currentColor"/></svg>',
    "result": '<svg class="nav-icon-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><rect x="6" y="4" width="12" height="16" rx="2"/><path d="M9 8H15"/><path d="M9 12H15"/><path d="M9 16H13"/></svg>',
    "daily": '<svg class="nav-icon-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="12" cy="12" r="4.5"/><path d="M12 2.5V5M12 19V21.5M2.5 12H5M19 12H21.5M5.3 5.3L7.1 7.1M16.9 16.9L18.7 18.7M18.7 5.3L16.9 7.1M7.1 16.9L5.3 18.7"/></svg>',
    "premium": '<svg class="nav-icon-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M12 3L14.4 9.6L21 12L14.4 14.4L12 21L9.6 14.4L3 12L9.6 9.6L12 3Z"/></svg>',
    "ebook": '<svg class="nav-icon-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M4 5.5C4 4.7 4.7 4 5.5 4H10.5C11.3 4 12 4.7 12 5.5V19.5C12 18.7 11.3 18 10.5 18H5.5C4.7 18 4 18.7 4 19.5V5.5Z"/><path d="M20 5.5C20 4.7 19.3 4 18.5 4H13.5C12.7 4 12 4.7 12 5.5V19.5C12 18.7 12.7 18 13.5 18H18.5C19.3 18 20 18.7 20 19.5V5.5Z"/></svg>',
    "admin": '<svg class="nav-icon-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="12" cy="12" r="3"/><path d="M19.4 15A1.65 1.65 0 0 0 20 12a1.65 1.65 0 0 0-.6-3l1.2-2-2.1-1.2-1.2 2a1.65 1.65 0 0 0-2.6-.4L13.5 3h-3L9.3 5a1.65 1.65 0 0 0-2.6.4l-1.2-2L3.4 4.6l1.2 2A1.65 1.65 0 0 0 4 12a1.65 1.65 0 0 0 .6 3l-1.2 2 2.1 1.2 1.2-2a1.65 1.65 0 0 0 2.6.4L10.5 21h3l1.2-2a1.65 1.65 0 0 0 2.6-.4l1.2 2 2.1-1.2-1.2-2z"/></svg>',
}

def get_asset_path(name):
    """UI 에셋 경로 반환 (여러 위치 탐색)"""
    candidates = [
        f"ui_assets/{name}",
        f"/home/workdir/ui_assets/{name}",
        f"/home/workdir/artifacts/ui_assets/{name}",
        f"artifacts/ui_assets/{name}",
        f"./ui_assets/{name}",
        name,
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return None

def render_top_plaque():
    """로고 명패 - 이미지 우선, 없으면 SVG"""
    logo_path = get_asset_path("logo_plaque.png")
    if logo_path:
        st.markdown('<div class="top-plaque-area">', unsafe_allow_html=True)
        st.image(logo_path, width=130)
        st.markdown('</div>', unsafe_allow_html=True)
    else:
        st.markdown(
            f'<div class="top-plaque-area">{PLAQUE_SVG}</div>',
            unsafe_allow_html=True
        )

def render_celestial_landing():
    """메인 랜딩 - 미리 생성한 이미지 우선 사용"""
    landing_path = get_asset_path("home_landing.png")
    if landing_path:
        st.image(landing_path, use_container_width=True)
    else:
        # fallback to SVG
        html = f"""
        <div class="wheel-stage">
          {WHEEL_SVG}
          <div class="hero-main-title">
            <span class="hero-line-white">사주를 넣는 순간</span>
            <span class="hero-line-gold">운명의 지도가 열립니다</span>
          </div>
          <div class="feature-pill">✦ 전자책 지식베이스 · AI 상담 · 대운 분석 ✦</div>
        </div>
        """
        st.markdown(html, unsafe_allow_html=True)

def render_pillar_cards(row):
    if not row:
        return
    pillars = [
        ("년주", row.get("year_stem", "?"), row.get("year_branch", "?")),
        ("월주", row.get("month_stem", "?"), row.get("month_branch", "?")),
        ("일주", row.get("day_stem", "?"), row.get("day_branch", "?")),
        ("시주", row.get("hour_stem", "?"), row.get("hour_branch", "?")),
    ]
    cards_html = ""
    for label, stem, branch in pillars:
        elem = ELEMENT.get(stem, "토")
        cls = ELEM_CLASS.get(elem, "elem-earth")
        icon = ELEM_ICON.get(elem, "⛰️ 土")
        meaning = PILLAR_MEANING.get(label, "")
        cards_html += (
            f'<div class="pillar-card {cls}">'
            f'<div class="pillar-label">{label}</div>'
            f'<div class="pillar-ganzhi">{stem}{branch}</div>'
            f'<div class="pillar-elem">{icon}</div>'
            f'<div class="pillar-meaning">{meaning}</div>'
            f'</div>'
        )
    st.markdown(
        f'<div class="pillar-section"><div class="pillar-header-title">✦ 사주 팔자 구성</div>'
        f'<div class="pillar-grid">{cards_html}</div></div>',
        unsafe_allow_html=True
    )

def bottom_nav_bar():
    pages = [
        ("home", "홈"),
        ("chat", "상담"),
        ("result", "명식"),
        ("daily", "오늘"),
        ("premium", "플랜"),
        ("ebook", "전자책"),
    ]
    if st.session_state.get("is_admin", False):
        pages.append(("admin", "관리"))

    nav_html = '<div class="bottom-nav">'
    for key, lab in pages:
        active_class = "active" if st.session_state.page == key else ""
        icon_svg = NAV_ICONS.get(key, NAV_ICONS["home"])
        nav_html += (
            f'<a href="?page={key}" target="_self" class="nav-item {active_class}">'
            f'{icon_svg}<span class="nav-text">{lab}</span>'
            f'</a>'
        )
    nav_html += '</div>'
    st.markdown(nav_html, unsafe_allow_html=True)

def _stem_fg(stem):
    """금색(토) 천간은 검정 글자, 나머지는 흰색"""
    return "#1a1a1a" if stem in ("戊", "己") else "#ffffff"

def notice(msg, kind="warning"):
    """항상 글자가 보이는 안내 박스"""
    colors = {
        "warning": ("#3d2e0a", "#ffe9a8", "#c9a227"),
        "info": ("#0d2137", "#c8e1ff", "#3b82f6"),
        "success": ("#0d2818", "#b6f3c8", "#22c55e"),
        "error": ("#3b1219", "#ffc9d1", "#ef4444"),
    }
    bg, fg, border = colors.get(kind, colors["warning"])
    st.markdown(
        f'<div style="background:{bg};color:{fg};border:1px solid {border};'
        f'border-radius:12px;padding:14px 16px;margin:10px 0;font-weight:600;'
        f'font-size:0.95rem;line-height:1.5;">{msg}</div>',
        unsafe_allow_html=True
    )

def render_myeongshik_simple(row):
    """components.html 로 렌더 → Streamlit이 스타일 못 지움"""
    order = [
        ("時", row.get("hour_stem"), row.get("hour_branch")),
        ("日", row.get("day_stem"), row.get("day_branch")),
        ("月", row.get("month_stem"), row.get("month_branch")),
        ("年", row.get("year_stem"), row.get("year_branch")),
    ]
    heads = "".join(
        f"<th style='color:#f3d27a;padding:8px;font-weight:800;font-size:0.9rem;'>{lab}</th>"
        for lab, _, _ in order
    )
    row_st, row_br = [], []
    for _, stem, branch in order:
        stem, branch = stem or "?", branch or "?"
        bg_s = STEM_COLOR.get(stem, "#334155")
        fg_s = _stem_fg(stem)
        bg_b = BRANCH_BG.get(branch, "#1e293b")
        fg_b = BRANCH_FG.get(branch, "#ffffff")
        row_st.append(
            f"<td style='background:{bg_s};color:{fg_s};"
            f"font-size:1.35rem;font-weight:900;padding:12px 6px;"
            f"border:1px solid rgba(218,180,86,0.45);'>{stem}</td>"
        )
        row_br.append(
            f"<td style='background:{bg_b};color:{fg_b};"
            f"font-size:1.35rem;font-weight:900;padding:12px 6px;"
            f"border:1px solid rgba(218,180,86,0.45);'>{branch}</td>"
        )
    html = f"""
    <div style="background:linear-gradient(145deg,#0d152e,#080d1c);
         border:1px solid rgba(218,180,86,0.45);border-radius:14px;
         padding:14px;margin:4px 0;font-family:'Noto Sans KR',sans-serif;">
      <div style="text-align:center;font-size:1.05rem;font-weight:800;
           color:#f3d27a;margin-bottom:10px;">사주 명식</div>
      <table style="width:100%;border-collapse:collapse;text-align:center;">
        <tr>{heads}</tr>
        <tr>{''.join(row_st)}</tr>
        <tr>{''.join(row_br)}</tr>
      </table>
      <div style="text-align:center;color:#d6d0c4;font-size:0.82rem;margin-top:10px;">
        일간 {row.get('day_stem')} ({ELEMENT.get(row.get('day_stem'),'')})
      </div>
    </div>
    """
    components.html(html, height=220, scrolling=False)

def render_dayun_simple(dayun, forward=True):
    """components.html 로 렌더 → 컬러/글자 확실히 표시"""
    cells = []
    for d in dayun:
        gz = d.get("ganzhi") or "??"
        stem, br = (gz[0], gz[1]) if len(gz) >= 2 else ("?", "?")
        bg_s = STEM_COLOR.get(stem, "#334155")
        fg_s = _stem_fg(stem)
        bg_b = BRANCH_BG.get(br, "#1e293b")
        fg_b = BRANCH_FG.get(br, "#ffffff")
        cells.append(
            f"<td style='padding:3px;vertical-align:top;'>"
            f"<div style='font-size:0.6rem;color:#f3d27a;font-weight:700;margin-bottom:2px;'>"
            f"{d.get('start_age')}-{d.get('end_age')}</div>"
            f"<div style='background:{bg_s};color:{fg_s};"
            f"font-weight:900;padding:7px 2px;border-radius:6px 6px 0 0;font-size:1.05rem;'>{stem}</div>"
            f"<div style='background:{bg_b};color:{fg_b};"
            f"font-weight:900;padding:7px 2px;border-radius:0 0 6px 6px;font-size:1.05rem;'>{br}</div>"
            f"</td>"
        )
    direction = "순행" if forward else "역행"
    html = f"""
    <div style="background:linear-gradient(145deg,#0d152e,#080d1c);
         border:1px solid rgba(218,180,86,0.45);border-radius:14px;
         padding:14px;margin:4px 0;font-family:'Noto Sans KR',sans-serif;">
      <div style="text-align:center;font-size:1.05rem;font-weight:800;
           color:#f3d27a;margin-bottom:10px;">대운 ({direction})</div>
      <table style="width:100%;border-collapse:collapse;text-align:center;">
        <tr>{''.join(cells)}</tr>
      </table>
    </div>
    """
    components.html(html, height=160, scrolling=False)

def render_daily_hero(fort):
    today_str = datetime.now().strftime("%Y-%m-%d")
    st.markdown(f"""<div class="hero-daily">
<div style="color:#f3d27a;font-size:0.8rem;">{today_str} · 일운 {fort['today']}</div>
<div class="hero-title">오늘은 「{fort['theme']}」의 날</div>
<div class="hero-desc">{fort['desc']}</div>
<div class="hero-score">{fort['score']}점</div>
</div>""", unsafe_allow_html=True)

# ==========================================
# [6] 페이지별 로직
# ==========================================
def page_home():
    if st.session_state.profile_pillars:
        # 사주 등록된 경우
        st.markdown(
            f'<div class="nawoon-frame">{CORNER_SVG}<div class="nawoon-content">',
            unsafe_allow_html=True
        )
        render_top_plaque()
        st.markdown(f"""
        <div class="profile-banner">
            <div style="color:#f3d27a;font-size:0.8rem;">등록된 사주</div>
            <div class="profile-pillars">{st.session_state.profile_pillars}</div>
            <div style="color:#d6d0c4;font-size:0.8rem;">오늘도 내 흐름을 확인하세요</div>
        </div>
        """, unsafe_allow_html=True)
        render_pillar_cards(st.session_state.profile_row)
        fort = get_daily_fortune(st.session_state.profile_row["day_stem"])
        render_daily_hero(fort)

        c1, c2, c3 = st.columns(3)
        if c1.button("오늘 상세", type="primary", use_container_width=True):
            go("daily")
        if c2.button("명식·리포트", type="secondary", use_container_width=True):
            go("result")
        if c3.button("상담하기", type="secondary", use_container_width=True):
            go("chat")
        st.markdown('</div></div>', unsafe_allow_html=True)
    else:
        # 사주 미등록 홈: 시안 이미지 (하단 장식 네비 영역 잘라서 실제 네비와 중복 방지)
        landing_path = get_asset_path("home_landing.png")
        if landing_path:
            import base64 as b64mod
            with open(landing_path, "rb") as f:
                img_b64 = b64mod.b64encode(f.read()).decode()
            components.html(f"""
            <a href="?page=birth" target="_self" style="display:block;text-decoration:none;">
              <div style="width:100%;overflow:hidden;border-radius:16px;max-height:560px;">
                <img src="data:image/png;base64,{img_b64}"
                     style="width:100%;display:block;margin-top:0;"
                     alt="사주 등록하고 오늘 운세 보기"/>
              </div>
            </a>
            """, height=580, scrolling=False)
        else:
            st.markdown(
                f'<div class="nawoon-frame">{CORNER_SVG}<div class="nawoon-content">',
                unsafe_allow_html=True
            )
            render_top_plaque()
            render_celestial_landing()
            if st.button("+ 사주 등록하고 오늘 운세 보기", type="primary", use_container_width=True):
                go("birth")
            st.markdown('</div></div>', unsafe_allow_html=True)

def render_biorhythm(bio):
    """바이오리듬 시각화"""
    items = [
        ("신체", bio.get("신체", 0), "#f87171"),
        ("감정", bio.get("감정", 0), "#60a5fa"),
        ("지성", bio.get("지성", 0), "#4ade80"),
    ]
    bars = ""
    for name, val, color in items:
        # -1 ~ 1 범위를 0~100%로
        pct = int(max(0, min(100, (val + 1) * 50)))
        sign = f"{val:+.2f}"
        bars += f"""
        <div style="margin:8px 0;">
          <div style="display:flex;justify-content:space-between;margin-bottom:4px;">
            <span style="color:#f5efe2;font-weight:700;font-size:0.85rem;">{name}</span>
            <span style="color:{color};font-weight:800;font-size:0.85rem;">{sign}</span>
          </div>
          <div style="background:rgba(255,255,255,0.08);border-radius:8px;height:10px;overflow:hidden;">
            <div style="width:{pct}%;background:{color};height:100%;border-radius:8px;"></div>
          </div>
        </div>
        """
    html = f"""
    <div style="background:linear-gradient(145deg,#0d152e,#121b38);border:1px solid rgba(218,180,86,0.4);
         border-radius:14px;padding:16px;margin:10px 0;">
      <div style="text-align:center;color:#f3d27a;font-weight:800;margin-bottom:10px;">오늘의 바이오리듬</div>
      {bars}
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)

def page_daily():
    render_top_plaque()
    if not st.session_state.profile_pillars:
        notice("사주를 먼저 등록해주세요.", "warning")
        if st.button("등록하기", type="primary"):
            go("birth")
        return

    render_pillar_cards(st.session_state.profile_row)
    fort = get_daily_fortune(st.session_state.profile_row["day_stem"])
    render_daily_hero(fort)

    # 바이오리듬
    if fort.get("bio"):
        render_biorhythm(fort["bio"])

    # 오늘의 지침
    st.markdown(
        '<div style="color:#f3d27a;font-weight:800;margin:14px 0 6px;">✅ 하면 좋은 것</div>',
        unsafe_allow_html=True
    )
    for g in fort["good"]:
        st.markdown(
            f'<div style="color:#f5efe2;padding:4px 0 4px 8px;">• {g}</div>',
            unsafe_allow_html=True
        )
    st.markdown(
        '<div style="color:#f3d27a;font-weight:800;margin:14px 0 6px;">⚠️ 피하면 좋은 것</div>',
        unsafe_allow_html=True
    )
    for b in fort["bad"]:
        st.markdown(
            f'<div style="color:#f5efe2;padding:4px 0 4px 8px;">• {b}</div>',
            unsafe_allow_html=True
        )

def page_birth():
    render_top_plaque()
    st.markdown(
        '<h3 style="color:#f3d27a !important; text-align:center; font-weight:900; margin:12px 0 18px;">✦ 사주 등록</h3>',
        unsafe_allow_html=True
    )
    st.markdown('<p style="color:#f3d27a;font-weight:800;margin:0 0 4px;">성별</p>', unsafe_allow_html=True)
    gender = st.radio("성별", ["남", "여"], horizontal=True, label_visibility="collapsed")
    st.markdown('<p style="color:#f3d27a;font-weight:800;margin:12px 0 4px;">생년월일</p>', unsafe_allow_html=True)
    birth = st.date_input("생년월일", date(1990, 5, 15), date(1920, 1, 1), date(2030, 12, 31), label_visibility="collapsed")
    h1, h2 = st.columns(2)
    with h1:
        st.markdown('<p style="color:#f3d27a;font-weight:800;margin:0 0 4px;">시</p>', unsafe_allow_html=True)
        hour = st.number_input("시", 0, 23, 12, label_visibility="collapsed")
    with h2:
        st.markdown('<p style="color:#f3d27a;font-weight:800;margin:0 0 4px;">분</p>', unsafe_allow_html=True)
        minute = st.number_input("분", 0, 59, 0, label_visibility="collapsed")

    if st.button("사주 분석 시작", type="primary", use_container_width=True):
        row, pillars = calculate_chart(
            birth, datetime.strptime(f"{hour}:{minute}", "%H:%M").time()
        )
        row["gender"] = gender
        dayun, forward = compute_dayun(row, birth.year, gender)
        st.session_state.profile_pillars = pillars
        st.session_state.profile_row = row
        st.session_state.profile_meta = {
            "dayun": dayun, "forward": forward, "birth_year": birth.year
        }
        st.session_state.chat = []
        go("result")

def page_result():
    render_top_plaque()
    if not st.session_state.profile_pillars:
        notice("사주를 먼저 등록해주세요.", "warning")
        if st.button("등록하기", type="primary"):
            go("birth")
        return

    row = st.session_state.profile_row
    meta = st.session_state.profile_meta
    pillars = st.session_state.profile_pillars

    st.markdown(f"""<div style="background:linear-gradient(90deg,#111b3a,#3d111b);padding:16px;border-radius:12px;
text-align:center;margin-bottom:12px;border:1px solid rgba(218,180,86,0.45);">
<h2 style="margin:0;color:#f3d27a;font-size:1.2rem;font-family:'Noto Serif KR',serif;">{pillars}</h2>
<p style="margin:6px 0 0;color:#d6d0c4;font-size:0.75rem;">지금은 기반을 다지는 구간입니다. 서두르지 마세요.</p>
</div>""", unsafe_allow_html=True)

    render_pillar_cards(row)
    render_myeongshik_simple(row)
    render_dayun_simple(meta.get("dayun", []), meta.get("forward", True))

    st.divider()
    if st.button("간명지 받기", type="primary", use_container_width=True):
        with st.spinner("붓을 들어 간명지를 작성하고 계십니다..."):
            saju_context = f"사주팔자: {pillars}, 일간: {row['day_stem']}, 월지: {row['month_branch']}"
            result_text, is_fallback = chat_like_human(
                "사주 종합 분석", saju_context, mode="report", row=row
            )
            ganmyeongji_html = result_text if is_fallback else format_to_ganmyeongji(result_text)
            full_html = (
                f"<div class='ganmyeongji-card'>"
                f"<div class='ganmyeongji-title'>看命紙 (간명지)</div>"
                f"{ganmyeongji_html}"
                f"<div style='text-align:center;margin-top:20px;font-size:0.8rem;color:#7d1523;"
                f"border-top:1px dashed #d4c4a8;padding-top:12px;'>"
                f"나운명리 연구소 · 당신의 빛나는 내일을 응원합니다</div></div>"
            )
            st.markdown(full_html, unsafe_allow_html=True)

    st.divider()
    if st.button("이 사주로 고민 상담하기", type="secondary", use_container_width=True):
        go("chat")

def page_chat():
    render_top_plaque()

    if not st.session_state.profile_pillars:
        notice("먼저 사주를 등록해주세요.", "info")
        if st.button("등록하기", type="primary"):
            go("birth")
        return

    pillars = st.session_state.profile_pillars
    row = st.session_state.profile_row
    render_pillar_cards(row)

    email = st.session_state.get("email", "")
    usage, sub = get_usage(email) if email else (0, 0)

    if sub:
        st.caption(f"등록 사주: **{pillars}** · **무제한 이용 중** ✦")
    else:
        remain = max(0, 3 - usage)
        st.caption(f"등록 사주: **{pillars}** · 오늘 남은 무료 채팅 **{remain}회**")

    fort = get_daily_fortune(row["day_stem"])
    st.info(f"오늘 · **{fort['theme']}** — {fort['desc'][:60]}…")

    if not st.session_state.chat:
        st.session_state.chat = [{
            "role": "assistant",
            "text": (
                f"안녕하세요! 사주 **{pillars}**를 가진 당신의 이야기를 들려주는 상담가입니다.\n\n"
                f"오늘은 **{fort['theme']}**의 기운이 흐르는 날이네요. 어떤 고민이 있으신가요? 편하게 말씀해 주세요."
            )
        }]

    for msg in st.session_state.chat:
        if msg["role"] == "user":
            st.markdown(f'<div class="user-bubble">{msg["text"]}</div>', unsafe_allow_html=True)
        else:
            st.markdown(format_bot_reply(msg["text"]), unsafe_allow_html=True)

    fcols = st.columns(2)
    quick = ["결혼 시기", "재물·투자", "이직·승진", "올해 건강"]
    for i, q in enumerate(quick):
        if fcols[i % 2].button(q, key=f"cq_{i}", type="secondary", use_container_width=True):
            st.session_state["_chat_q"] = q

    q = st.session_state.pop("_chat_q", None) or st.chat_input("사주에 대해 무엇이든 물어보세요...")

    if q:
        if email and not sub and not check_user(email, "use"):
            st.error("오늘 무료 질문 3회를 모두 사용하셨습니다. 유료 플랜으로 업그레이드해주세요.")
            time.sleep(1.5)
            go("premium")
            return

        st.session_state.chat.append({"role": "user", "text": q})
        saju_context = f"사주팔자: {pillars}, 일간: {row['day_stem']}, 월지: {row['month_branch']}"
        with st.spinner("답변을 준비하고 있습니다..."):
            reply, _ = chat_like_human(q, saju_context, mode="chat", row=row)
        st.session_state.chat.append({"role": "assistant", "text": reply})
        st.rerun()


def page_premium():
    render_top_plaque()

    email = st.session_state.get("email", "")
    usage, sub = get_usage(email) if email else (0, 0)
    plan_label = "PLUS" if sub else "FREE"

    st.markdown(f"""<div style="text-align:center;margin-bottom:16px;">
<span style="font-size:1.2rem;font-weight:800;color:#f3d27a;">플랜·구독</span>
<span style="background:#111a36;color:#f3d27a;padding:2px 10px;border-radius:6px;
font-size:0.75rem;margin-left:8px;border:1px solid rgba(218,180,86,0.4);">{plan_label}</span>
</div>""", unsafe_allow_html=True)

    st.markdown(f"""<div class="usage-box">
<div style="color:#fff6e0;font-size:1rem;font-weight:700;margin-bottom:4px;">오늘 사용량</div>
<div style="color:#f3d27a;font-size:0.85rem;">채팅 <b>{usage}/3</b>회 사용</div>
</div>""", unsafe_allow_html=True)

    if st.session_state.get("show_subscribe_modal", False):
        st.info(f"✦ **플랜 구독 안내**\n\n구독을 원하시면 아래 이메일로 **성함 · 연락처 · 플랜명**을 보내주세요.\n\n📧 **{EBOOK_EMAIL}**")
        if st.button("닫기", type="secondary", use_container_width=True):
            st.session_state.show_subscribe_modal = False
            st.rerun()

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("""<div class="plan-card">
<div class="plan-title">FREE</div>
<div class="plan-price">0원</div>
<div class="plan-desc">데일리 1회<br>채팅 3회<br>사례 3건</div>
</div>""", unsafe_allow_html=True)
        st.button("이용 중", use_container_width=True, type="secondary", key="btn_free", disabled=True)
    with c2:
        st.markdown("""<div class="plan-card" style="border-color:#f3d27a;">
<div class="plan-title">PLUS</div>
<div class="plan-price">월 9,900</div>
<div class="plan-desc">채팅 무제한<br>히스토리 저장<br>심층 상담 5회</div>
</div>""", unsafe_allow_html=True)
        if st.button("구독하기", use_container_width=True, type="primary", key="btn_plus"):
            st.session_state.show_subscribe_modal = True
            st.rerun()
    with c3:
        st.markdown("""<div class="plan-card">
<div class="plan-title">PRO</div>
<div class="plan-price">연 79,000</div>
<div class="plan-desc">모든 기능 무제한<br>최대 사례 제공<br>우선 업데이트</div>
</div>""", unsafe_allow_html=True)
        if st.button("구독하기", use_container_width=True, type="primary", key="btn_pro"):
            st.session_state.show_subscribe_modal = True
            st.rerun()

    st.divider()
    st.markdown("### 📖 전자책")
    if st.button("전자책 구매 안내 보기", use_container_width=True, type="primary", key="btn_ebook_from_plan"):
        go("ebook")

    st.markdown("---")
    with st.expander("🔒 관리자 모드 (전자책 업로드)", expanded=False):
        admin_email = st.text_input(
            "관리자 이메일",
            value=st.session_state.get("email", ""),
            placeholder="admin@nawoon.com",
            key="admin_email_plan"
        )
        if admin_email:
            st.session_state.email = admin_email
            check_admin(admin_email)

        if st.session_state.get("is_admin"):
            st.success("✅ 관리자 권한 확인됨")
            uploaded = st.file_uploader(
                "PDF 업로드 (사주 해석 지식베이스용)",
                type=["pdf"],
                accept_multiple_files=True,
                key="admin_pdf_upload"
            )
            if uploaded:
                for i, pdf in enumerate(uploaded):
                    target = "전자책.pdf" if i == 0 else f"전자책-{i}.pdf"
                    with open(target, "wb") as f:
                        f.write(pdf.getbuffer())
                conn = sqlite3.connect("nawoon_users.db")
                c = conn.cursor()
                c.execute("DELETE FROM system WHERE key='merged_pdf_hash'")
                conn.commit()
                conn.close()
                st.success("PDF 업로드 완료. 새로고침하면 재학습이 시작됩니다.")
                st.rerun()

            api_key_input = st.text_input(
                "Google Gemini API Key",
                value=st.session_state.get("api_key", ""),
                type="password",
                key="admin_api_key"
            )
            if api_key_input:
                st.session_state.api_key = api_key_input
                st.success("API 키 저장됨")
        else:
            st.caption("관리자 이메일(admin@nawoon.com)을 입력하면 업로드 기능이 활성화됩니다.")


def page_ebook():
    render_top_plaque()

    st.markdown(f"""<div class="ebook-card">
<h3>📖 타고난 사주 팔자,<br>내 편으로 만드는 실전 개운법</h3>
<p style="color:#f3d27a;font-size:0.85rem;margin:10px 0;">
60갑자 전수 백과<br>2026년 말 결산 &amp; 2027 정미년 대응<br>
월별·일간별 완벽 대응법 · 12신살<br>유명인 16인 명식 분석
</p>
<div class="ebook-price">{EBOOK_PRICE:,}원</div>
<p style="color:#b8b2a6;font-size:0.75rem;line-height:1.5;">
구매를 원하시면 아래 이메일로<br>
<b style="color:#fff4d6;">성함 · 연락처 · 결제 의사</b>를 보내주세요.
</p>
<p style="margin-top:16px;font-size:0.95rem;color:#f3d27a;font-weight:700;">
📧 {EBOOK_EMAIL}
</p>
</div>""", unsafe_allow_html=True)

    st.markdown("""
**포함 내용**
- 2026 병오년 연말 마무리 전략 & 2027 정미년 12개월 운세 가이드
- 초보자도 3분 만에 따라 하는 만세력 기초 + 일간·십성·12운성 해석법
- 갑자~계해 60갑자 일주 전체 재물·직업 전략 백과
- 12지지 합충형파해 · 12신살 활용 · 유명인 16인 종합 명식 분석
""")

    st.info(
        f"이메일을 보내주시면 결제 안내와 전자책 파일을 발송해 드립니다.\n\n"
        f"**수신 이메일:** `{EBOOK_EMAIL}`\n\n"
        f"**가격:** {EBOOK_PRICE:,}원"
    )

    if st.button("← 플랜으로 돌아가기", type="secondary", use_container_width=True):
        go("premium")


def page_admin():
    render_top_plaque()
    st.markdown("### 🛠️ 관리자 설정")
    st.caption("이 페이지는 관리자 전용입니다. API 키와 지식베이스를 관리할 수 있습니다.")

    email = st.text_input(
        "관리자 이메일",
        value=st.session_state.get("email", ""),
        placeholder="admin@nawoon.com"
    )
    if email:
        st.session_state.email = email
        check_admin(email)

    if not st.session_state.get("is_admin"):
        st.warning("⚠️ 관리자 이메일을 입력해주세요. (admin@nawoon.com)")
        st.stop()

    st.success("✅ 관리자 권한이 확인되었습니다.")
    st.divider()

    st.markdown("#### 🔑 API 및 지식베이스 설정")
    saved_key = st.session_state.get("api_key", "")
    api_key_input = st.text_input(
        "Google Gemini API Key",
        value=saved_key,
        type="password",
        help="없으면 전자책 직접 참조 모드로 작동합니다."
    )
    if api_key_input:
        st.session_state.api_key = api_key_input

    uploaded_pdf = st.file_uploader(
        "전자책 PDF 업로드 (파일 변경 시 자동 재학습)",
        type=["pdf"],
        accept_multiple_files=True
    )
    if uploaded_pdf:
        for i, pdf in enumerate(uploaded_pdf):
            target_name = "전자책.pdf" if i == 0 else f"전자책-{i}.pdf"
            with open(target_name, "wb") as f:
                f.write(pdf.getbuffer())
        conn = sqlite3.connect("nawoon_users.db")
        c = conn.cursor()
        c.execute("DELETE FROM system WHERE key='merged_pdf_hash'")
        conn.commit()
        conn.close()
        st.success("PDF 업로드 완료. 페이지를 새로고침하면 재학습이 시작됩니다.")
        st.rerun()


# ==========================================
# [7] 메인 실행
# ==========================================
init_db()
init_state()
auto_learn_pdf()

if "page" in st.query_params:
    page_param = st.query_params["page"]
    if page_param in ["home", "daily", "birth", "result", "chat", "premium", "ebook", "admin"]:
        st.session_state.page = page_param

routes = {
    "home": page_home,
    "daily": page_daily,
    "birth": page_birth,
    "result": page_result,
    "chat": page_chat,
    "premium": page_premium,
    "ebook": page_ebook,
    "admin": page_admin,
}
routes.get(st.session_state.page, page_home)()
bottom_nav_bar()
