import base64
import hashlib
import imaplib
import json
import math
import os
import random
import re
import shutil
import sqlite3
import urllib.error
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta
from email import message_from_bytes
from email.header import decode_header

import chromadb
from chromadb.utils import embedding_functions
import google.generativeai as genai
from langchain_text_splitters import RecursiveCharacterTextSplitter
from lunar_python import Solar
from pypdf import PdfReader
import streamlit as st

# ==========================================
# [0] 앱 기본 상수 및 스타일 설정
# ==========================================
st.set_page_config(
    page_title="나운명리 · 사주 AI 챗봇",
    page_icon="☯",
    layout="centered",
    initial_sidebar_state="collapsed"
)

PDF_FILES = ["전자책.pdf", "전자책-1.pdf"]
DEFAULT_ADMIN_EMAILS = ["kss01022654242@gmail.com"]
PURCHASE_CONTACT_EMAIL = "kss01022654242@gmail.com"
SAVED_SAJU_FILE = "nawoon_saved_saju.json"
SUBSCRIBERS_JSON_FILE = "subscribers.json"
DEFAULT_GITHUB_REPO = "nawoonone/nawoon"
DEFAULT_GITHUB_BRANCH = "main"
DEFAULT_ADMIN_PIN = "0422"

FREE_CHAT_LIMIT = 3
PLUS_CHAT_LIMIT = 30
PRO_CHAT_LIMIT = 9999

st.markdown("""<style>
  :root {
    --bg-deep: #070d1c;
    --bg-card: rgba(14, 24, 48, 0.90);
    --bg-card-solid: #0e1830;
    --gold-bright: #f7dc9c;
    --gold-primary: #e6c17a;
    --gold-dim: #9c7a3c;
    --border-gold: rgba(230, 193, 122, 0.34);
    --border-gold-strong: rgba(247, 220, 156, 0.65);
    --text-main: #f3efe6;
    --text-sub: #b5bfd3;
    --text-muted: #7f8ca6;
    --font-serif: 'Noto Serif KR', 'Batang', serif;
    --font-sans: 'Noto Sans KR', -apple-system, BlinkMacSystemFont, sans-serif;
  }

  #MainMenu, footer, header, div[data-testid="stToolbar"], div[data-testid="stDecoration"] {
    display: none !important;
  }

  .stApp {
    background-color: var(--bg-deep) !important;
    background-image:
      radial-gradient(1.5px 1.5px at 18% 12%, rgba(247, 220, 156, 0.65), transparent),
      radial-gradient(1px 1px at 82% 18%, rgba(255, 255, 255, 0.5), transparent),
      radial-gradient(1.5px 1.5px at 74% 44%, rgba(230, 193, 122, 0.45), transparent),
      radial-gradient(1px 1px at 26% 62%, rgba(255, 255, 255, 0.4), transparent),
      radial-gradient(1.5px 1.5px at 88% 76%, rgba(247, 220, 156, 0.5), transparent),
      radial-gradient(circle at 50% 24%, rgba(30, 56, 108, 0.58) 0%, rgba(7, 13, 28, 0.96) 68%) !important;
    color: var(--text-main) !important;
    font-family: var(--font-sans) !important;
  }

  .block-container {
    max-width: 520px !important;
    padding: 0.9rem 1rem 6.2rem 1rem !important;
  }

  .nawoon-topbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 6px 2px 12px;
    border-bottom: 1px solid var(--border-gold);
    margin-bottom: 14px;
  }
  .nawoon-brand {
    font-family: var(--font-serif);
    font-size: 16px;
    font-weight: 700;
    color: var(--gold-bright);
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .nawoon-badge {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 999px;
    background: rgba(230, 193, 122, 0.14);
    border: 1px solid var(--border-gold);
    color: var(--gold-primary);
    font-family: var(--font-sans);
    font-size: 10.5px;
    font-weight: 700;
  }
  .plan-status-pill {
    font-size: 11px;
    color: var(--text-sub);
    background: rgba(16, 28, 54, 0.85);
    border: 1px solid var(--border-gold);
    padding: 4px 10px;
    border-radius: 999px;
  }
  .plan-status-pill b { color: var(--gold-bright); }

  .royal-seal-wrap {
    display: flex;
    justify-content: center;
    margin: 2px 0 12px;
  }
  .royal-seal {
    width: 78px;
    height: 78px;
    border-radius: 14px;
    background: linear-gradient(145deg, #872b24 0%, #561612 100%);
    border: 2px solid var(--gold-primary);
    box-shadow: 0 0 0 3px #141c33, 0 0 0 4.5px var(--gold-dim), 0 8px 24px rgba(0, 0, 0, 0.65);
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 4px;
  }
  .royal-seal-text {
    font-family: var(--font-serif);
    font-size: 17px;
    font-weight: 900;
    line-height: 1.12;
    color: var(--gold-bright);
    letter-spacing: 0.08em;
    text-shadow: 0 1px 4px rgba(0, 0, 0, 0.6);
  }
  .royal-seal-sub {
    font-size: 7px;
    letter-spacing: 0.12em;
    color: var(--gold-primary);
    margin-top: 3px;
    font-weight: 600;
  }

  .home-hero-frame {
    position: relative;
    border: 1px solid var(--border-gold);
    border-radius: 18px;
    padding: 18px 14px 22px;
    text-align: center;
    background:
      radial-gradient(circle at 50% 36%, rgba(230, 193, 122, 0.14), transparent 62%),
      linear-gradient(180deg, rgba(14, 25, 50, 0.78) 0%, rgba(7, 13, 28, 0.94) 100%);
    box-shadow: inset 0 0 32px rgba(230, 193, 122, 0.08), 0 12px 30px rgba(0,0,0,0.45);
    margin-bottom: 14px;
  }
  .home-hero-frame::before {
    content: "";
    position: absolute;
    inset: 6px;
    border: 1px solid rgba(230, 193, 122, 0.18);
    border-radius: 13px;
    pointer-events: none;
  }

  .celestial-wheel-wrap {
    width: 230px;
    height: 230px;
    margin: 0 auto 14px;
    position: relative;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  .celestial-wheel-svg {
    width: 100%;
    height: 100%;
    filter: drop-shadow(0 0 18px rgba(230, 193, 122, 0.28));
  }
  .spin-slow {
    transform-origin: 150px 150px;
    animation: spinClockwise 75s linear infinite;
  }
  .spin-reverse {
    transform-origin: 150px 150px;
    animation: spinCounter 55s linear infinite;
  }
  @keyframes spinClockwise {
    from { transform: rotate(0deg); }
    to { transform: rotate(360deg); }
  }
  @keyframes spinCounter {
    from { transform: rotate(360deg); }
    to { transform: rotate(0deg); }
  }

  .hero-headline {
    font-family: var(--font-serif);
    font-size: 24px;
    font-weight: 700;
    line-height: 1.42;
    color: #f7ead0;
    text-shadow: 0 2px 14px rgba(0, 0, 0, 0.75);
    margin-bottom: 12px;
  }

  .hero-sub-pill {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    padding: 6px 14px;
    border-radius: 999px;
    background: rgba(7, 13, 28, 0.85);
    border: 1px solid var(--border-gold);
    color: var(--gold-primary);
    font-size: 12px;
    font-weight: 600;
    margin-bottom: 8px;
  }

  div[data-testid="stHorizontalBlock"] { gap: 8px; }
  button[data-testid="baseButton-primary"] {
    background: linear-gradient(180deg, #822620 0%, #5c1814 100%) !important;
    color: var(--gold-bright) !important;
    border: 1.5px solid var(--gold-primary) !important;
    border-radius: 11px !important;
    font-family: var(--font-serif) !important;
    font-size: 15.5px !important;
    font-weight: 700 !important;
    min-height: 48px !important;
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.55), inset 0 0 0 1.5px rgba(230, 193, 122, 0.22) !important;
    transition: all 0.2s ease !important;
  }
  button[data-testid="baseButton-primary"]:hover {
    background: linear-gradient(180deg, #962c25 0%, #6d1d18 100%) !important;
    border-color: var(--gold-bright) !important;
    transform: translateY(-1px);
  }

  /* 보조 버튼(secondary) 모바일 라이트모드 흰박스 글자 안보임 완벽 해결 */
  button[kind="secondary"],
  button[data-testid="baseButton-secondary"],
  div.stButton > button:not([kind="primary"]):not([data-testid="baseButton-primary"]) {
    background-color: #101c36 !important;
    background: rgba(16, 28, 54, 0.95) !important;
    color: #f3efe6 !important;
    border: 1px solid var(--border-gold) !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    min-height: 42px !important;
    transition: all 0.2s ease !important;
  }

  button[kind="secondary"] *,
  button[data-testid="baseButton-secondary"] *,
  div.stButton > button:not([kind="primary"]):not([data-testid="baseButton-primary"]) * {
    color: #f3efe6 !important;
  }

  button[kind="secondary"]:hover,
  button[kind="secondary"]:active,
  button[data-testid="baseButton-secondary"]:hover,
  button[data-testid="baseButton-secondary"]:active,
  div.stButton > button:not([kind="primary"]):not([data-testid="baseButton-primary"]):hover {
    border-color: var(--gold-primary) !important;
    color: var(--gold-bright) !important;
    background-color: #18294d !important;
    background: rgba(24, 41, 77, 0.98) !important;
  }

  button[kind="secondary"]:hover *,
  button[kind="secondary"]:active *,
  button[data-testid="baseButton-secondary"]:hover *,
  button[data-testid="baseButton-secondary"]:active * {
    color: var(--gold-bright) !important;
  }

  .saju-card {
    background: var(--bg-card);
    border: 1px solid var(--border-gold);
    border-radius: 14px;
    padding: 16px;
    margin: 10px 0 14px;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
    color: var(--text-main);
  }
  .saju-title {
    font-family: var(--font-serif);
    font-size: 16px;
    font-weight: 700;
    color: var(--gold-primary);
    margin-bottom: 12px;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }

  .purchase-notice-card {
    background: linear-gradient(145deg, rgba(126, 39, 34, 0.36), rgba(14, 24, 48, 0.96));
    border: 1.5px solid var(--gold-bright);
    border-radius: 14px;
    padding: 16px;
    margin: 12px 0 14px;
    box-shadow: 0 10px 26px rgba(0, 0, 0, 0.45);
    color: var(--text-main);
  }
  .purchase-email-box {
    background: rgba(7, 13, 28, 0.9);
    border: 1px dashed var(--gold-primary);
    border-radius: 10px;
    padding: 10px 12px;
    margin: 10px 0;
    color: var(--gold-bright);
    font-weight: 700;
    font-size: 13.5px;
    word-break: break-all;
  }

  .sub-row-card {
    background: rgba(7, 13, 28, 0.82);
    border: 1px solid rgba(230, 193, 122, 0.24);
    border-radius: 10px;
    padding: 10px 12px;
    margin-bottom: 8px;
    font-size: 12.5px;
    line-height: 1.55;
  }

  .dayun-item-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: rgba(7, 13, 28, 0.78);
    border: 1px solid rgba(230, 193, 122, 0.2);
    border-radius: 10px;
    padding: 9px 12px;
    margin-bottom: 7px;
    font-size: 12.8px;
  }
  .dayun-item-row.active-dayun {
    border: 1.5px solid var(--gold-bright);
    background: rgba(126, 39, 34, 0.32);
  }

  table.saju-table {
    width: 100%;
    border-collapse: collapse;
    text-align: center;
    background: rgba(7, 13, 28, 0.85);
    color: var(--text-main);
    border: 1px solid var(--border-gold);
    border-radius: 10px;
    overflow: hidden;
    margin-bottom: 8px;
  }
  table.saju-table th {
    background: rgba(230, 193, 122, 0.14);
    color: var(--gold-bright);
    padding: 9px 4px;
    font-size: 12px;
    font-weight: 600;
    border-bottom: 1px solid var(--border-gold);
  }
  table.saju-table td {
    padding: 10px 4px;
    border: 1px solid rgba(230, 193, 122, 0.14);
  }

  .profile-banner {
    background: linear-gradient(135deg, rgba(118, 35, 30, 0.45), rgba(16, 28, 54, 0.95));
    border-radius: 14px;
    padding: 18px;
    text-align: center;
    margin-bottom: 14px;
    border: 1px solid var(--border-gold-strong);
  }
  .profile-pillars {
    font-family: var(--font-serif);
    font-size: 1.65rem;
    font-weight: 900;
    color: var(--gold-bright);
    letter-spacing: 0.08em;
    margin: 6px 0;
  }

  .hero-daily {
    background: linear-gradient(135deg, rgba(118, 35, 30, 0.42), rgba(16, 28, 54, 0.94));
    border-radius: 16px;
    padding: 20px 18px;
    text-align: center;
    margin-bottom: 14px;
    border: 1px solid var(--border-gold-strong);
    color: var(--text-main);
  }
  .hero-date { color: var(--gold-primary); font-size: 12px; font-weight: 600; margin-bottom: 6px; }
  .hero-title { font-family: var(--font-serif); color: var(--gold-bright); font-size: 1.45rem; font-weight: 700; margin-bottom: 10px; }
  .hero-desc { color: var(--text-main); font-size: 13.5px; line-height: 1.65; margin-bottom: 12px; }
  .hero-score { font-family: var(--font-serif); color: #fbbf24; font-size: 2rem; font-weight: 900; }

  .bio-metrics-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 6px;
    margin-bottom: 12px;
  }
  .bio-stat-box {
    background: rgba(7, 13, 28, 0.8);
    border: 1px solid rgba(230, 193, 122, 0.22);
    border-radius: 10px;
    padding: 9px 4px;
    text-align: center;
  }
  .bio-stat-label { font-size: 11px; color: var(--text-sub); margin-bottom: 3px; }
  .bio-stat-val { font-size: 15px; font-weight: 800; }
  .bio-stat-state { font-size: 10px; color: var(--text-muted); margin-top: 2px; }

  .bio-chart-wrap {
    background: rgba(7, 13, 28, 0.82);
    border: 1px solid rgba(230, 193, 122, 0.22);
    border-radius: 12px;
    padding: 10px 8px 6px;
  }
  .bio-legend {
    display: flex;
    justify-content: center;
    gap: 12px;
    font-size: 11px;
    color: var(--text-sub);
    margin-top: 4px;
  }

  .lucky-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
    margin-bottom: 12px;
  }
  .lucky-item {
    background: rgba(7, 13, 28, 0.78);
    border: 1px solid rgba(230, 193, 122, 0.24);
    border-radius: 10px;
    padding: 10px 6px;
    text-align: center;
  }
  .lucky-label { font-size: 11px; color: var(--text-muted); margin-bottom: 3px; }
  .lucky-val { font-family: var(--font-serif); font-size: 13.5px; font-weight: 700; color: var(--gold-bright); }

  .guideline-box {
    background: rgba(7, 13, 28, 0.72);
    border-left: 3px solid var(--gold-primary);
    padding: 10px 12px;
    border-radius: 0 8px 8px 0;
    margin-bottom: 8px;
  }
  .guideline-box.caution { border-left-color: #f87171; }
  .guideline-head { font-size: 13px; font-weight: 700; color: var(--gold-bright); margin-bottom: 4px; }
  .guideline-box.caution .guideline-head { color: #fca5a5; }
  .guideline-body { font-size: 12.8px; color: var(--text-main); line-height: 1.55; }

  .time-slot-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
  }
  .time-slot {
    background: rgba(7, 13, 28, 0.75);
    border: 1px solid rgba(230, 193, 122, 0.2);
    border-radius: 10px;
    padding: 10px 8px;
    text-align: center;
  }
  .time-slot-period { font-size: 11.5px; font-weight: 700; color: var(--gold-primary); margin-bottom: 4px; }
  .time-slot-desc { font-size: 11.2px; color: var(--text-sub); line-height: 1.4; }

  .ohaeng-bar-row { display: flex; align-items: center; gap: 10px; margin-bottom: 8px; }
  .ohaeng-label { width: 48px; font-size: 12.5px; font-weight: 700; }
  .ohaeng-track { flex: 1; height: 9px; background: rgba(7, 13, 28, 0.85); border-radius: 999px; overflow: hidden; }
  .ohaeng-fill { height: 100%; border-radius: 999px; }
  .ohaeng-pct { width: 58px; text-align: right; font-size: 11.5px; color: var(--text-sub); }

  .chip {
    display: inline-block;
    padding: 5px 10px;
    margin: 3px 4px 3px 0;
    border-radius: 999px;
    background: rgba(230, 193, 122, 0.14);
    border: 1px solid var(--border-gold);
    color: var(--gold-bright);
    font-size: 12px;
    font-weight: 600;
  }

  .ganmyeongji-card {
    background-color: #f9f6f0;
    color: #2c2c2c;
    padding: 32px 26px;
    border-radius: 6px;
    border: 1.5px solid #c9b38c;
    box-shadow: 0 20px 50px rgba(0,0,0,0.65), inset 0 0 20px rgba(0,0,0,0.03);
    font-family: 'Noto Serif KR', 'Batang', serif;
    line-height: 2.15;
    letter-spacing: -0.02em;
    font-size: 1.02rem;
    margin-top: 16px;
  }
  .ganmyeongji-title {
    text-align: center;
    font-size: 1.65rem;
    font-weight: 900;
    color: #3e2723;
    letter-spacing: 0.25em;
    border-bottom: 2px solid #d4c4a8;
    padding-bottom: 14px;
    margin-bottom: 26px;
  }
  .ganmyeongji-section-title {
    font-size: 1.18rem;
    font-weight: 700;
    color: #5d4037;
    margin-top: 26px;
    margin-bottom: 10px;
    border-left: 4px solid #8d6e63;
    padding-left: 10px;
    letter-spacing: 0.04em;
  }
  .ganmyeongji-text {
    text-indent: 1.2em;
    margin-bottom: 14px;
    text-align: justify;
    word-break: keep-all;
    color: #2c2c2c;
  }
  .ganmyeongji-footer {
    text-align: center;
    margin-top: 34px;
    font-size: 0.88rem;
    color: #8d6e63;
    border-top: 1px dashed #d4c4a8;
    padding-top: 14px;
    letter-spacing: 0.08em;
  }

  .plan-card {
    background: var(--bg-card);
    border: 1px solid var(--border-gold);
    border-radius: 14px;
    padding: 16px 12px;
    text-align: center;
    margin-bottom: 10px;
  }
  .plan-title { font-family: var(--font-serif); font-size: 1.1rem; font-weight: 800; color: var(--gold-bright); margin-bottom: 6px; }
  .plan-desc { font-size: 0.82rem; color: var(--text-sub); line-height: 1.5; }

  div[data-testid="stChatMessage"] {
    background-color: var(--bg-card-solid) !important;
    border-radius: 14px !important;
    border: 1px solid var(--border-gold) !important;
    padding: 12px 14px !important;
  }
  div[data-testid="stChatMessage"] * { color: var(--text-main) !important; }
  div[data-testid="stChatInput"] { background-color: #091124 !important; }

  .stRadio label, .stDateInput label, .stNumberInput label, .stSelectbox label, .stTextInput label, .stTextArea label, .stCheckbox label {
    color: var(--gold-primary) !important;
    font-weight: 600 !important;
  }

  .nawoon-bottom-nav {
    position: fixed;
    bottom: 0;
    left: 50%;
    transform: translateX(-50%);
    width: 100%;
    max-width: 520px;
    height: 70px;
    background: rgba(7, 13, 28, 0.97);
    backdrop-filter: blur(16px);
    border-top: 1px solid var(--border-gold-strong);
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    z-index: 9999;
    padding: 6px 4px 8px;
    box-shadow: 0 -6px 24px rgba(0, 0, 0, 0.75);
  }
  .nawoon-nav-link {
    text-decoration: none !important;
    color: var(--text-muted) !important;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 4px;
    position: relative;
    transition: color 0.2s ease, transform 0.15s ease;
  }
  .nawoon-nav-link svg {
    width: 22px;
    height: 22px;
    stroke: currentColor;
    fill: none;
    stroke-width: 1.75;
  }
  .nawoon-nav-link span {
    font-family: var(--font-serif);
    font-size: 11.5px;
    font-weight: 600;
  }
  .nawoon-nav-link.active {
    color: var(--gold-bright) !important;
  }
  .nawoon-nav-link.active svg {
    filter: drop-shadow(0 0 6px rgba(230, 193, 122, 0.6));
  }
  .nawoon-nav-link.active::before {
    content: "";
    position: absolute;
    top: -6px;
    width: 26px;
    height: 2.5px;
    border-radius: 999px;
    background: var(--gold-bright);
  }
</style>""", unsafe_allow_html=True)


# ==========================================
# [1] 구독 파이프라인 (subscribers.json + GitHub API + Gmail 결제 파싱 + SQLite + PIN)
# ==========================================
def get_secret_or_env(key, default=""):
    val = os.environ.get(key, "")
    if val:
        return str(val).strip()
    try:
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    return default


def hash_password(raw_password):
    pw = (raw_password or "").strip()
    if not pw:
        return ""
    return hashlib.sha256(pw.encode("utf-8")).hexdigest()


def load_subscribers_json():
    if os.path.exists(SUBSCRIBERS_JSON_FILE):
        try:
            with open(SUBSCRIBERS_JSON_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                if "subscribers" not in data or not isinstance(data["subscribers"], dict):
                    data["subscribers"] = {}
                if "processed_mail_ids" not in data or not isinstance(data["processed_mail_ids"], list):
                    data["processed_mail_ids"] = []
                return data
        except Exception:
            pass
    return {
        "updated_at": "",
        "subscribers": {},
        "processed_mail_ids": []
    }


def save_subscribers_json(data):
    data["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with open(SUBSCRIBERS_JSON_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def push_subscribers_to_github(commit_message="chore: sync subscribers.json via nawoon subscription pipeline"):
    token = st.session_state.get("github_token", "") or get_secret_or_env("GITHUB_TOKEN", "")
    repo = st.session_state.get("github_repo", "") or get_secret_or_env("GITHUB_REPO", DEFAULT_GITHUB_REPO)
    branch = st.session_state.get("github_branch", "") or get_secret_or_env("GITHUB_BRANCH", DEFAULT_GITHUB_BRANCH)

    if not token or not repo:
        return False, "GITHUB_TOKEN 또는 GITHUB_REPO가 설정되지 않아 로컬 subscribers.json만 저장되었습니다."

    if not os.path.exists(SUBSCRIBERS_JSON_FILE):
        save_subscribers_json(load_subscribers_json())

    try:
        with open(SUBSCRIBERS_JSON_FILE, "rb") as f:
            raw_bytes = f.read()
        b64_content = base64.b64encode(raw_bytes).decode("utf-8")

        api_url = f"https://api.github.com/repos/{repo}/contents/{SUBSCRIBERS_JSON_FILE}"
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "nawoon-subscription-pipeline"
        }

        sha = None
        get_req = urllib.request.Request(f"{api_url}?ref={branch}", headers=headers, method="GET")
        try:
            with urllib.request.urlopen(get_req, timeout=12) as resp:
                resp_data = json.loads(resp.read().decode("utf-8"))
                sha = resp_data.get("sha")
        except urllib.error.HTTPError as he:
            if he.code != 404:
                return False, f"GitHub 조회 오류 ({he.code}): {he.reason}"

        payload = {
            "message": commit_message,
            "content": b64_content,
            "branch": branch
        }
        if sha:
            payload["sha"] = sha

        put_req = urllib.request.Request(
            api_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={**headers, "Content-Type": "application/json"},
            method="PUT"
        )
        with urllib.request.urlopen(put_req, timeout=15) as put_resp:
            if put_resp.status in (200, 201):
                return True, f"GitHub ({repo}@{branch})에 subscribers.json 동기화 완료"
            return False, f"GitHub 응답 코드: {put_resp.status}"
    except Exception as e:
        return False, f"GitHub 동기화 실패: {e}"


def pull_subscribers_from_github():
    token = st.session_state.get("github_token", "") or get_secret_or_env("GITHUB_TOKEN", "")
    repo = st.session_state.get("github_repo", "") or get_secret_or_env("GITHUB_REPO", DEFAULT_GITHUB_REPO)
    branch = st.session_state.get("github_branch", "") or get_secret_or_env("GITHUB_BRANCH", DEFAULT_GITHUB_BRANCH)

    if not token or not repo:
        return False, "GITHUB_TOKEN 또는 GITHUB_REPO가 설정되지 않았습니다."

    try:
        api_url = f"https://api.github.com/repos/{repo}/contents/{SUBSCRIBERS_JSON_FILE}?ref={branch}"
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "nawoon-subscription-pipeline"
        }
        req = urllib.request.Request(api_url, headers=headers, method="GET")
        with urllib.request.urlopen(req, timeout=12) as resp:
            resp_data = json.loads(resp.read().decode("utf-8"))
            encoded = resp_data.get("content", "")
            decoded_str = base64.b64decode(encoded).decode("utf-8")
            parsed = json.loads(decoded_str)
            save_subscribers_json(parsed)
            sync_json_to_sqlite(parsed)
            return True, f"GitHub ({repo}@{branch})에서 구독자 명부({len(parsed.get('subscribers', {}))}명)를 불러왔습니다."
    except Exception as e:
        return False, f"GitHub 불러오기 실패: {e}"


def sync_json_to_sqlite(json_data=None):
    if json_data is None:
        json_data = load_subscribers_json()
    subs = json_data.get("subscribers", {})
    if not subs:
        return

    conn = sqlite3.connect("nawoon_users.db")
    c = conn.cursor()
    for norm_email, info in subs.items():
        if not norm_email:
            continue
        tier = (info.get("plan_tier") or "FREE").upper()
        limit = PRO_CHAT_LIMIT if tier == "PRO" else (PLUS_CHAT_LIMIT if tier == "PLUS" else FREE_CHAT_LIMIT)
        is_sub = 1 if tier in ("PLUS", "PRO") else 0
        ebooks_str = ",".join(sorted(set(info.get("purchased_ebooks", []))))
        pw_hash = info.get("password_hash", "")
        usage_cnt = int(info.get("usage_count", 0))

        c.execute("SELECT email, usage_count, password_hash FROM users WHERE email=?", (norm_email,))
        existing = c.fetchone()
        if existing:
            keep_usage = max(int(existing[1] or 0), usage_cnt)
            keep_pw = pw_hash if pw_hash else (existing[2] or "")
            c.execute(
                "UPDATE users SET usage_count=?, is_subscribed=?, plan_tier=?, chat_limit=?, purchased_ebooks=?, password_hash=? WHERE email=?",
                (keep_usage, is_sub, tier, limit, ebooks_str, keep_pw, norm_email)
            )
        else:
            c.execute(
                "INSERT INTO users (email, usage_count, is_subscribed, plan_tier, chat_limit, purchased_ebooks, password_hash) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (norm_email, usage_cnt, is_sub, tier, limit, ebooks_str, pw_hash)
            )
    conn.commit()
    conn.close()


def sync_sqlite_to_json(auto_push=True, commit_msg="chore: update subscribers.json"):
    conn = sqlite3.connect("nawoon_users.db")
    c = conn.cursor()
    c.execute("SELECT email, usage_count, is_subscribed, plan_tier, chat_limit, purchased_ebooks, password_hash FROM users")
    rows = c.fetchall()
    conn.close()

    data = load_subscribers_json()
    subs = data.get("subscribers", {})
    for r in rows:
        em = (r[0] or "").strip().lower()
        if not em:
            continue
        prev = subs.get(em, {})
        ebooks = [x.strip() for x in (r[5] or "").split(",") if x.strip()]
        subs[em] = {
            "email": em,
            "usage_count": int(r[1] or 0),
            "is_subscribed": int(r[2] or 0),
            "plan_tier": r[3] or "FREE",
            "chat_limit": int(r[4] or FREE_CHAT_LIMIT),
            "purchased_ebooks": ebooks,
            "password_hash": r[6] or "",
            "expires_at": prev.get("expires_at", ""),
            "payment_source": prev.get("payment_source", "manual_or_app"),
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
    data["subscribers"] = subs
    save_subscribers_json(data)

    if auto_push:
        ok, msg = push_subscribers_to_github(commit_message=commit_msg)
        st.session_state["last_github_sync_status"] = f"{'✅' if ok else 'ℹ️'} {msg}"
        return ok, msg
    return True, "로컬 subscribers.json 저장 완료"


def _decode_mime_words(raw_val):
    if not raw_val:
        return ""
    parts = decode_header(raw_val)
    decoded = []
    for text_bytes, charset in parts:
        if isinstance(text_bytes, bytes):
            try:
                decoded.append(text_bytes.decode(charset or "utf-8", errors="replace"))
            except Exception:
                decoded.append(text_bytes.decode("utf-8", errors="replace"))
        else:
            decoded.append(str(text_bytes))
    return "".join(decoded)


def _extract_email_body(msg):
    body_parts = []
    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            disp = str(part.get("Content-Disposition") or "")
            if "attachment" in disp:
                continue
            if ctype in ("text/plain", "text/html"):
                payload = part.get_payload(decode=True)
                if payload:
                    charset = part.get_content_charset() or "utf-8"
                    try:
                        txt = payload.decode(charset, errors="replace")
                    except Exception:
                        txt = payload.decode("utf-8", errors="replace")
                    if ctype == "text/html":
                        txt = re.sub(r"<[^>]+>", " ", txt)
                    body_parts.append(txt)
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            charset = msg.get_content_charset() or "utf-8"
            try:
                txt = payload.decode(charset, errors="replace")
            except Exception:
                txt = payload.decode("utf-8", errors="replace")
            if msg.get_content_type() == "text/html":
                txt = re.sub(r"<[^>]+>", " ", txt)
            body_parts.append(txt)
    return re.sub(r"\s+", " ", " ".join(body_parts)).strip()


def parse_payment_email_text(subject, sender, body_text):
    combined = f"{subject} {body_text}"
    combined_upper = combined.upper()

    admin_set = set(get_admin_emails()) | {PURCHASE_CONTACT_EMAIL.lower()}
    found_emails = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", f"{sender} {combined}")
    target_email = ""
    for fe in found_emails:
        low = fe.lower()
        if low not in admin_set and not low.endswith("noreply@google.com"):
            target_email = low
            break

    amounts = []
    for m in re.findall(r"([0-9]{1,3}(?:,[0-9]{3})+|[0-9]{4,6})\s*원", combined):
        try:
            amounts.append(int(m.replace(",", "")))
        except Exception:
            pass

    plan_tier = None
    ebooks = []

    if "PRO" in combined_upper or "79,000" in combined or 79000 in amounts:
        plan_tier = "PRO"
        ebooks = ["전자책.pdf", "전자책-1.pdf"]
    elif "PLUS" in combined_upper or "9,900" in combined or 9900 in amounts:
        plan_tier = "PLUS"

    if "전자책-1" in combined or "5,000" in combined or 5000 in amounts or "개운법" in combined:
        if "전자책-1.pdf" not in ebooks:
            ebooks.append("전자책-1.pdf")
    if ("전자책.pdf" in combined or "전자책 구매" in combined or "1,000" in combined or 1000 in amounts) and "전자책-1" not in combined:
        if "전자책.pdf" not in ebooks:
            ebooks.append("전자책.pdf")

    pw_match = re.search(r"(?:비밀번호|패스워드|PIN|pin)\s*[:：]\s*([A-Za-z0-9!@#$%^&*]{4,20})", combined)
    extracted_pw = pw_match.group(1).strip() if pw_match else ""

    is_purchase_intent = any(k in combined for k in ["구매", "결제", "입금", "구독", "PLUS", "PRO", "전자책", "크몽", "스마트스토어", "9,900", "79,000", "1,000", "5,000"])
    return {
        "valid": bool(is_purchase_intent and target_email and (plan_tier or ebooks)),
        "target_email": target_email,
        "plan_tier": plan_tier,
        "ebooks": ebooks,
        "extracted_pw": extracted_pw,
        "amounts": amounts
    }


def poll_gmail_and_process_payments(gmail_user, gmail_app_password, lookback_days=7):
    gmail_user = (gmail_user or "").strip()
    gmail_app_password = (gmail_app_password or "").replace(" ", "").strip()
    if not gmail_user or not gmail_app_password:
        return False, "Gmail 주소 또는 앱 비밀번호(App Password)가 입력되지 않았습니다.", []

    data = load_subscribers_json()
    processed_ids = set(data.get("processed_mail_ids", []))
    applied_logs = []

    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com", 993)
        mail.login(gmail_user, gmail_app_password)
        mail.select("INBOX")

        since_str = (datetime.now() - timedelta(days=max(1, int(lookback_days)))).strftime("%d-%b-%Y")
        status, messages = mail.search(None, f'(SINCE "{since_str}")')
        if status != "OK" or not messages[0]:
            mail.logout()
            return True, "조회 기간 내 새 메일이 없습니다.", []

        msg_nums = messages[0].split()[-50:]
        for num in msg_nums:
            _, hdr_data = mail.fetch(num, "(BODY.PEEK[HEADER.FIELDS (MESSAGE-ID SUBJECT FROM DATE)])")
            raw_hdr = hdr_data[0][1] if hdr_data and hdr_data[0] else b""
            hdr_msg = message_from_bytes(raw_hdr)
            msg_id = (hdr_msg.get("Message-ID") or f"seq_{num.decode()}").strip()
            if msg_id in processed_ids:
                continue

            _, full_data = mail.fetch(num, "(RFC822)")
            raw_email = full_data[0][1]
            parsed_msg = message_from_bytes(raw_email)
            subj = _decode_mime_words(parsed_msg.get("Subject", ""))
            sndr = _decode_mime_words(parsed_msg.get("From", ""))
            body = _extract_email_body(parsed_msg)

            parsed = parse_payment_email_text(subj, sndr, body)
            processed_ids.add(msg_id)

            if parsed["valid"]:
                cust_email = parsed["target_email"]
                _ensure_user_row(cust_email)
                cur_rec = get_user_record(cust_email)
                new_tier = parsed["plan_tier"] if parsed["plan_tier"] else cur_rec["plan_tier"]
                set_user_subscription(
                    cust_email,
                    new_tier,
                    unlock_ebooks=parsed["ebooks"],
                    clear_ebooks=False,
                    auto_sync=False
                )
                if parsed["extracted_pw"] and not cur_rec["has_password"]:
                    set_user_password(cust_email, parsed["extracted_pw"], auto_sync=False)

                subs = data.get("subscribers", {})
                subs.setdefault(cust_email, {})
                subs[cust_email]["payment_source"] = f"gmail_auto_parser ({subj[:30]})"
                if new_tier in ("PLUS", "PRO"):
                    days = 365 if new_tier == "PRO" else 30
                    subs[cust_email]["expires_at"] = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")
                data["subscribers"] = subs

                applied_logs.append({
                    "email": cust_email,
                    "plan_tier": new_tier,
                    "ebooks": parsed["ebooks"],
                    "subject": subj[:50]
                })

        mail.logout()
        data["processed_mail_ids"] = list(processed_ids)[-500:]
        save_subscribers_json(data)
        sync_sqlite_to_json(auto_push=True, commit_msg=f"chore: gmail auto-parsed {len(applied_logs)} payment(s)")

        if applied_logs:
            return True, f"총 {len(applied_logs)}건의 결제/구매 메일을 자동 파싱하여 권한 부여 및 GitHub 동기화를 완료했습니다.", applied_logs
        return True, "신규 메일을 스캔했으나 새로 승인할 결제/구매 건은 없었습니다.", []
    except Exception as e:
        return False, f"Gmail IMAP 스캔 오류: {e}", []


def init_db():
    conn = sqlite3.connect("nawoon_users.db")
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        email TEXT PRIMARY KEY,
        usage_count INTEGER DEFAULT 0,
        is_subscribed INTEGER DEFAULT 0,
        plan_tier TEXT DEFAULT 'FREE',
        chat_limit INTEGER DEFAULT 3,
        purchased_ebooks TEXT DEFAULT '',
        password_hash TEXT DEFAULT ''
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS system (key TEXT PRIMARY KEY, value TEXT)""")

    c.execute("PRAGMA table_info(users)")
    cols = [info[1] for info in c.fetchall()]
    if "plan_tier" not in cols:
        c.execute("ALTER TABLE users ADD COLUMN plan_tier TEXT DEFAULT 'FREE'")
    if "chat_limit" not in cols:
        c.execute("ALTER TABLE users ADD COLUMN chat_limit INTEGER DEFAULT 3")
    if "purchased_ebooks" not in cols:
        c.execute("ALTER TABLE users ADD COLUMN purchased_ebooks TEXT DEFAULT ''")
    if "password_hash" not in cols:
        c.execute("ALTER TABLE users ADD COLUMN password_hash TEXT DEFAULT ''")

    c.execute("SELECT value FROM system WHERE key='admin_emails'")
    if not c.fetchone():
        c.execute("INSERT OR REPLACE INTO system (key, value) VALUES ('admin_emails', ?)", (",".join(DEFAULT_ADMIN_EMAILS),))

    c.execute("SELECT value FROM system WHERE key='admin_pin_hash'")
    if not c.fetchone():
        env_pin = get_secret_or_env("ADMIN_PIN", DEFAULT_ADMIN_PIN)
        c.execute("INSERT OR REPLACE INTO system (key, value) VALUES ('admin_pin_hash', ?)", (hash_password(env_pin),))

    conn.commit()
    conn.close()

    sync_json_to_sqlite()


def verify_admin_pin(pin_input):
    pin = (pin_input or "").strip()
    if not pin:
        return False
    conn = sqlite3.connect("nawoon_users.db")
    c = conn.cursor()
    c.execute("SELECT value FROM system WHERE key='admin_pin_hash'")
    row = c.fetchone()
    conn.close()
    saved_hash = row[0] if row and row[0] else hash_password(DEFAULT_ADMIN_PIN)
    return hash_password(pin) == saved_hash


def update_admin_pin(new_pin):
    pin = (new_pin or "").strip()
    if len(pin) < 4:
        return False, "관리자 PIN은 4자리 이상이어야 합니다."
    conn = sqlite3.connect("nawoon_users.db")
    c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO system (key, value) VALUES ('admin_pin_hash', ?)", (hash_password(pin),))
    conn.commit()
    conn.close()
    return True, "관리자 PIN 번호가 안전하게 변경되었습니다."


def get_admin_emails():
    conn = sqlite3.connect("nawoon_users.db")
    c = conn.cursor()
    c.execute("SELECT value FROM system WHERE key='admin_emails'")
    row = c.fetchone()
    conn.close()
    raw = row[0] if row and row[0] else ",".join(DEFAULT_ADMIN_EMAILS)
    emails = [e.strip().lower() for e in raw.split(",") if e.strip()]
    return emails if emails else [e.lower() for e in DEFAULT_ADMIN_EMAILS]


def set_admin_emails(email_list_str):
    cleaned = [e.strip().lower() for e in re.split(r'[,\n;]+', email_list_str or "") if e.strip()]
    if not cleaned:
        cleaned = [e.lower() for e in DEFAULT_ADMIN_EMAILS]
    conn = sqlite3.connect("nawoon_users.db")
    c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO system (key, value) VALUES ('admin_emails', ?)", (",".join(cleaned),))
    conn.commit()
    conn.close()
    return cleaned


def _ensure_user_row(email):
    norm_email = (email or "").strip().lower()
    if not norm_email:
        return None
    conn = sqlite3.connect("nawoon_users.db")
    c = conn.cursor()
    c.execute("SELECT email, usage_count, is_subscribed, plan_tier, chat_limit, purchased_ebooks, password_hash FROM users WHERE email=?", (norm_email,))
    row = c.fetchone()
    if not row:
        c.execute(
            "INSERT INTO users (email, usage_count, is_subscribed, plan_tier, chat_limit, purchased_ebooks, password_hash) VALUES (?, 0, 0, 'FREE', ?, '', '')",
            (norm_email, FREE_CHAT_LIMIT)
        )
        conn.commit()
        c.execute("SELECT email, usage_count, is_subscribed, plan_tier, chat_limit, purchased_ebooks, password_hash FROM users WHERE email=?", (norm_email,))
        row = c.fetchone()
    conn.close()
    return row


def get_user_record(email):
    norm_email = (email or "").strip().lower()
    if not norm_email:
        tier = st.session_state.get("session_plan_tier", "FREE")
        limit = PRO_CHAT_LIMIT if tier == "PRO" else (PLUS_CHAT_LIMIT if tier == "PLUS" else FREE_CHAT_LIMIT)
        used = st.session_state.get("free_chat_count", 0)
        sub = 1 if tier in ("PLUS", "PRO") else 0
        ebooks = st.session_state.get("session_purchased_ebooks", [])
        sess_pw = st.session_state.get("session_password_hash", "")
        return {
            "email": "",
            "usage_count": used,
            "is_subscribed": sub,
            "plan_tier": tier,
            "chat_limit": limit,
            "purchased_ebooks": ebooks,
            "password_hash": sess_pw,
            "has_password": bool(sess_pw)
        }

    row = _ensure_user_row(norm_email)
    ebooks = [x.strip() for x in (row[5] or "").split(",") if x.strip()]
    pw_hash = row[6] or ""
    return {
        "email": row[0],
        "usage_count": int(row[1] or 0),
        "is_subscribed": int(row[2] or 0),
        "plan_tier": row[3] or "FREE",
        "chat_limit": int(row[4] or FREE_CHAT_LIMIT),
        "purchased_ebooks": ebooks,
        "password_hash": pw_hash,
        "has_password": bool(pw_hash)
    }


def set_user_password(email, raw_password, auto_sync=True):
    norm_email = (email or "").strip().lower()
    pw_hash = hash_password(raw_password)
    if not norm_email:
        st.session_state["session_password_hash"] = pw_hash
        return True
    _ensure_user_row(norm_email)
    conn = sqlite3.connect("nawoon_users.db")
    c = conn.cursor()
    c.execute("UPDATE users SET password_hash=? WHERE email=?", (pw_hash, norm_email))
    conn.commit()
    conn.close()
    sync_sqlite_to_json(auto_push=auto_sync, commit_msg=f"chore: update password for {norm_email}")
    return True


def verify_user_password(email, raw_password):
    pw = (raw_password or "").strip()
    if not pw:
        return False, "비밀번호를 입력해주세요."
    rec = get_user_record(email)
    if not rec["has_password"]:
        return False, "이 계정에 설정된 비밀번호가 없습니다. 먼저 비밀번호를 등록해주세요."
    if hash_password(pw) != rec["password_hash"]:
        return False, "비밀번호가 일치하지 않습니다."
    return True, "비밀번호가 확인되었습니다."


def is_user_unlocked(email):
    if st.session_state.get("is_admin") and st.session_state.get("admin_pin_verified"):
        return True
    norm_email = (email or "").strip().lower()
    rec = get_user_record(norm_email)
    if rec["plan_tier"] == "FREE" and not rec["purchased_ebooks"]:
        return True
    if not rec["has_password"]:
        return True
    unlocked_set = set(st.session_state.get("unlocked_emails", []))
    return norm_email in unlocked_set


def mark_user_unlocked(email, unlocked=True):
    norm_email = (email or "").strip().lower()
    unlocked_set = set(st.session_state.get("unlocked_emails", []))
    if unlocked:
        unlocked_set.add(norm_email)
    else:
        unlocked_set.discard(norm_email)
    st.session_state["unlocked_emails"] = list(unlocked_set)


def set_user_subscription(email, plan_tier="PLUS", unlock_ebooks=None, clear_ebooks=False, auto_sync=True):
    tier = (plan_tier or "FREE").upper()
    if tier == "PRO":
        limit = PRO_CHAT_LIMIT
        is_sub = 1
    elif tier == "PLUS":
        limit = PLUS_CHAT_LIMIT
        is_sub = 1
    else:
        tier = "FREE"
        limit = FREE_CHAT_LIMIT
        is_sub = 0

    norm_email = (email or "").strip().lower()
    if not norm_email:
        st.session_state["session_plan_tier"] = tier
        st.session_state["demo_subscribed"] = bool(is_sub)
        if clear_ebooks:
            st.session_state["session_purchased_ebooks"] = []
        elif unlock_ebooks:
            cur_eb = set(st.session_state.get("session_purchased_ebooks", []))
            cur_eb.update(unlock_ebooks)
            st.session_state["session_purchased_ebooks"] = list(cur_eb)
        return True

    rec = get_user_record(norm_email)
    eb_set = set() if clear_ebooks else set(rec["purchased_ebooks"])
    if unlock_ebooks and not clear_ebooks:
        eb_set.update(unlock_ebooks)

    conn = sqlite3.connect("nawoon_users.db")
    c = conn.cursor()
    c.execute(
        "UPDATE users SET is_subscribed=?, plan_tier=?, chat_limit=?, purchased_ebooks=? WHERE email=?",
        (is_sub, tier, limit, ",".join(sorted(eb_set)), norm_email)
    )
    conn.commit()
    conn.close()
    sync_sqlite_to_json(auto_push=auto_sync, commit_msg=f"chore: set {norm_email} tier={tier}")
    return True


def cancel_user_subscription_with_password(email, raw_password, revoke_ebooks=False):
    ok, msg = verify_user_password(email, raw_password)
    if not ok:
        return False, msg
    set_user_subscription(email, "FREE", clear_ebooks=revoke_ebooks, auto_sync=True)
    mark_user_unlocked(email, False)
    return True, "비밀번호 확인이 완료되어 구독이 정상적으로 해지(FREE 등급 전환)되었습니다."


def unlock_ebook_for_user(email, ebook_name):
    norm_email = (email or "").strip().lower()
    if not norm_email:
        cur_eb = set(st.session_state.get("session_purchased_ebooks", []))
        cur_eb.add(ebook_name)
        st.session_state["session_purchased_ebooks"] = list(cur_eb)
        return True
    rec = get_user_record(norm_email)
    eb_set = set(rec["purchased_ebooks"])
    eb_set.add(ebook_name)
    conn = sqlite3.connect("nawoon_users.db")
    c = conn.cursor()
    c.execute("UPDATE users SET purchased_ebooks=? WHERE email=?", (",".join(sorted(eb_set)), norm_email))
    conn.commit()
    conn.close()
    sync_sqlite_to_json(auto_push=True, commit_msg=f"chore: unlock ebook {ebook_name} for {norm_email}")
    return True


def is_ebook_purchased(email, ebook_name):
    if st.session_state.get("is_admin") and st.session_state.get("admin_pin_verified"):
        return True
    rec = get_user_record(email)
    if not is_user_unlocked(email):
        return False
    if rec["plan_tier"] == "PRO":
        return True
    return ebook_name in rec["purchased_ebooks"]


def get_usage(email):
    rec = get_user_record(email)
    return rec["usage_count"], rec["is_subscribed"]


def check_user(email, action="check"):
    rec = get_user_record(email)
    norm_email = (email or "").strip().lower()
    used = rec["usage_count"]
    unlocked = is_user_unlocked(norm_email)
    tier = rec["plan_tier"] if unlocked else "FREE"
    limit = rec["chat_limit"] if unlocked else FREE_CHAT_LIMIT

    if action == "subscribe":
        set_user_subscription(norm_email, "PLUS")
        return True

    if action == "check":
        if tier == "PRO":
            return True
        return used < limit

    if action == "use":
        if tier == "PRO":
            if norm_email:
                conn = sqlite3.connect("nawoon_users.db")
                c = conn.cursor()
                c.execute("UPDATE users SET usage_count = usage_count + 1 WHERE email=?", (norm_email,))
                conn.commit()
                conn.close()
                sync_sqlite_to_json(auto_push=False)
            else:
                st.session_state["free_chat_count"] = used + 1
            return True

        if used >= limit:
            return False

        if norm_email:
            conn = sqlite3.connect("nawoon_users.db")
            c = conn.cursor()
            c.execute("UPDATE users SET usage_count = usage_count + 1 WHERE email=?", (norm_email,))
            conn.commit()
            conn.close()
            sync_sqlite_to_json(auto_push=False)
        else:
            st.session_state["free_chat_count"] = used + 1
        return True

    return True


def _save_saju_persistence():
    try:
        payload = {
            "profile_pillars": st.session_state.get("profile_pillars", ""),
            "profile_row": st.session_state.get("profile_row", {}),
            "profile_meta": st.session_state.get("profile_meta", {})
        }
        with open(SAVED_SAJU_FILE, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def _load_saju_persistence():
    if os.path.exists(SAVED_SAJU_FILE):
        try:
            with open(SAVED_SAJU_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            return (
                data.get("profile_pillars", ""),
                data.get("profile_row", {}),
                data.get("profile_meta", {})
            )
        except Exception:
            pass
    return "", {}, {}


def init_state():
    persisted_pillars, persisted_row, persisted_meta = _load_saju_persistence()
    defaults = {
        "page": "home",
        "chat": [],
        "profile_pillars": persisted_pillars,
        "profile_row": persisted_row,
        "profile_meta": persisted_meta,
        "api_key": get_secret_or_env("GEMINI_API_KEY", ""),
        "email": "",
        "is_admin": False,
        "admin_pin_verified": False,
        "github_token": get_secret_or_env("GITHUB_TOKEN", ""),
        "github_repo": get_secret_or_env("GITHUB_REPO", DEFAULT_GITHUB_REPO),
        "github_branch": get_secret_or_env("GITHUB_BRANCH", DEFAULT_GITHUB_BRANCH),
        "gmail_app_password": get_secret_or_env("GMAIL_APP_PASSWORD", ""),
        "last_github_sync_status": "",
        "free_chat_count": 0,
        "demo_subscribed": False,
        "session_plan_tier": "FREE",
        "session_purchased_ebooks": [],
        "session_password_hash": "",
        "unlocked_emails": [],
        "selected_plan_notice": None,
        "selected_ebook_notice": None,
        "redirect_reason": None
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

    if st.session_state.email:
        check_admin(st.session_state.email)

    qp_tab = st.query_params.get("tab", None)
    valid_tabs = {"home", "chat", "result", "daily", "birth", "timeline", "premium", "ebook", "admin"}
    if qp_tab in valid_tabs:
        st.session_state.page = qp_tab
        st.query_params.clear()


def go(page):
    st.session_state.page = page
    st.rerun()


def check_admin(email):
    norm = (email or "").strip().lower()
    st.session_state.is_admin = bool(norm and norm in get_admin_emails())


# ==========================================
# [2] 사주 계산 엔진 + 바이오리듬/생활 지침
# ==========================================
STEMS = list("甲乙丙丁戊己庚辛壬癸")
BRANCHES = list("子丑寅卯辰巳午未申酉戌亥")
STEM_HANGUL = {"甲": "갑", "乙": "을", "丙": "병", "丁": "정", "戊": "무", "己": "기", "庚": "경", "辛": "신", "壬": "임", "癸": "계"}
BRANCH_HANGUL = {"子": "자", "丑": "축", "寅": "인", "卯": "묘", "辰": "진", "巳": "사", "午": "오", "未": "미", "申": "신", "酉": "유", "戌": "술", "亥": "해"}

STEM_COLOR = {"甲": "#2e7d32", "乙": "#2e7d32", "丙": "#c62828", "丁": "#c62828", "戊": "#d99b26", "己": "#d99b26", "庚": "#546e7a", "辛": "#546e7a", "壬": "#1565c0", "癸": "#1565c0"}
BRANCH_BG = {"子": "#1e293b", "丑": "#d99b26", "寅": "#2e7d32", "卯": "#2e7d32", "辰": "#d99b26", "巳": "#c62828", "午": "#c62828", "未": "#d99b26", "申": "#e2e8f0", "酉": "#e2e8f0", "戌": "#d99b26", "亥": "#1e293b"}
BRANCH_FG = {"子": "#fff", "丑": "#111", "寅": "#fff", "卯": "#fff", "辰": "#111", "巳": "#fff", "午": "#fff", "未": "#111", "申": "#111", "酉": "#111", "戌": "#111", "亥": "#fff"}
ELEMENT = {"甲": "목", "乙": "목", "丙": "화", "丁": "화", "戊": "토", "己": "토", "庚": "금", "辛": "금", "壬": "수", "癸": "수", "子": "수", "丑": "토", "寅": "목", "卯": "목", "辰": "토", "巳": "화", "午": "화", "未": "토", "申": "금", "酉": "금", "戌": "토", "亥": "수"}
POLARITY = {"甲": 1, "乙": -1, "丙": 1, "丁": -1, "戊": 1, "己": -1, "庚": 1, "辛": -1, "壬": 1, "癸": -1, "子": 1, "丑": -1, "寅": 1, "卯": -1, "辰": 1, "巳": -1, "午": 1, "未": -1, "申": 1, "酉": -1, "戌": 1, "亥": -1}


def get_sipsung_label(day_stem, target_char):
    if not day_stem or not target_char or day_stem not in ELEMENT or target_char not in ELEMENT:
        return "-"
    order = ["목", "화", "토", "금", "수"]
    d_idx = order.index(ELEMENT[day_stem])
    t_idx = order.index(ELEMENT[target_char])
    diff = (t_idx - d_idx + 5) % 5
    same_pol = (POLARITY.get(day_stem, 1) == POLARITY.get(target_char, 1))
    if diff == 0:
        return "비견" if same_pol else "겁재"
    if diff == 1:
        return "식신" if same_pol else "상관"
    if diff == 2:
        return "편재" if same_pol else "정재"
    if diff == 3:
        return "편관" if same_pol else "정관"
    return "편인" if same_pol else "정인"


def calculate_chart(birth_date, birth_time):
    solar = Solar.fromYmdHms(birth_date.year, birth_date.month, birth_date.day, birth_time.hour, birth_time.minute, 0)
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
        ganzhi_str = STEMS[s] + BRANCHES[b]
        hangul_str = STEM_HANGUL[STEMS[s]] + BRANCH_HANGUL[BRANCHES[b]]
        dayun.append({
            "ganzhi": ganzhi_str,
            "hangul": hangul_str,
            "start_age": int(sa),
            "end_age": int(sa) + 9,
            "start_year": birth_year + int(sa)
        })
    return dayun, forward


def get_daily_fortune(day_master, row=None):
    now = datetime.now()
    today_solar = Solar.fromYmdHms(now.year, now.month, now.day, 12, 0, 0)
    today_ganzhi = today_solar.getLunar().getEightChar().getDay()
    today_stem = today_ganzhi[0]

    dm_elem = ELEMENT.get(day_master, "토")
    if dm_elem == "화":
        theme = "주체·경쟁"
        desc = f"오늘은 {day_master}(화) 일간인 당신에게 비견의 기운이 흐르는 날이에요. 내 주관을 확실히 세우고, 독립적인 결정을 내리기에 참 좋은 날씨랍니다. 다만 주변과의 페이스 조절은 잊지 마세요."
    elif dm_elem == "목":
        theme = "성장·도전"
        desc = f"오늘은 {day_master}(목) 일간에게 식상의 기운이 가득해요. 그동안 마음속에 품어왔던 아이디어를 세상 밖으로 꺼내보기 좋은 날이에요. 작은 시도가 큰 성장을 불러올 수 있어요."
    elif dm_elem == "금":
        theme = "결단·정리"
        desc = f"오늘은 {day_master}(금) 일간에게 재성의 기운이 흐릅니다. 미뤄두었던 일들을 깔끔하게 정리하고, 확실하게 결정을 내리기 좋은 날이에요."
    elif dm_elem == "수":
        theme = "지혜·전략"
        desc = f"오늘은 {day_master}(수) 일간에게 관성의 기운이 찾아왔네요. 책임감 있게 행동하고, 원칙을 지키는 것이 가장 큰 무기가 되는 날이에요."
    else:
        theme = "안정·휴식"
        desc = f"오늘은 {day_master}(토) 일간에게 인성의 기운이 머뭅니다. 조급해하지 말고, 내실을 다지며 차분하게 에너지를 채우기 좋은 날이에요."

    if row and row.get("birth_year"):
        b_date = date(row["birth_year"], row["birth_month"], row["birth_day"])
        elapsed_days = max(1, (now.date() - b_date).days)
    else:
        elapsed_days = 12500

    calc_sin = lambda d, p: round(math.sin((2 * math.pi * d) / p), 2)
    phy = calc_sin(elapsed_days, 23)
    emo = calc_sin(elapsed_days, 28)
    intel = calc_sin(elapsed_days, 33)

    pts_phy, pts_emo, pts_int = [], [], []
    for offset in range(-3, 12):
        d = elapsed_days + offset
        x = ((offset + 3) / 14) * 336 + 12
        to_y = lambda v: 70 - v * 52
        pts_phy.append(f"{x:.1f},{to_y(calc_sin(d, 23)):.1f}")
        pts_emo.append(f"{x:.1f},{to_y(calc_sin(d, 28)):.1f}")
        pts_int.append(f"{x:.1f},{to_y(calc_sin(d, 33)):.1f}")

    order = ["목", "화", "토", "금", "수"]
    rel = (order.index(ELEMENT.get(today_stem, "토")) - order.index(dm_elem) + 5) % 5
    base_score = {4: 91, 1: 87, 2: 84, 0: 80, 3: 75}.get(rel, 80)
    score = min(98, max(65, int(base_score * 0.7 + ((phy + emo + intel + 3) / 6) * 30)))

    weakest_elem = "수"
    if row:
        elems = [ELEMENT[row[k]] for k in ["year_stem", "month_stem", "day_stem", "hour_stem", "year_branch", "month_branch", "day_branch", "hour_branch"] if row.get(k) in ELEMENT]
        cnt = Counter(elems)
        weakest_elem = min(order, key=lambda e: cnt.get(e, 0))

    lucky_map = {
        "목": {"dir": "동방 · 동남방", "color": "청록 · 연두색", "num": "3 · 8", "food": "신선한 잎채소 · 따뜻한 차"},
        "화": {"dir": "남방", "color": "자주 · 와인 · 산호색", "num": "2 · 7", "food": "쓴맛 차 · 따뜻한 곡물차"},
        "토": {"dir": "중앙 · 남서방", "color": "황토 · 베이지 · 골드", "num": "5 · 0", "food": "단호박 · 구수한 누룽지"},
        "금": {"dir": "서방 · 북서방", "color": "순백 · 실버 · 아이보리", "num": "4 · 9", "food": "배 · 무 · 맑은 국물 요리"},
        "수": {"dir": "북방", "color": "딥네이비 · 블랙", "num": "1 · 6", "food": "해조류 · 검은콩 · 충분한 수분"},
    }
    lucky = lucky_map[weakest_elem]

    bio = {"신체": phy, "감정": emo, "지성": intel}
    good = ["내 페이스를 지키며 결정하기", "동료와 역할을 나누기", "작은 시도 시작하기"]
    bad = ["불필요한 감정 싸움", "남과 비교하며 조급해하기"]

    return {
        "theme": theme,
        "desc": desc,
        "score": score,
        "bio": bio,
        "good": good,
        "bad": bad,
        "today": today_ganzhi,
        "weakest_elem": weakest_elem,
        "lucky": lucky,
        "chart_pts": {"phy": " ".join(pts_phy), "emo": " ".join(pts_emo), "int": " ".join(pts_int)}
    }


# ==========================================
# [3] 사주 원국 심층 분석기
# ==========================================
def analyze_saju(row):
    if not row:
        return ""
    elements = []
    for key in ["year_stem", "month_stem", "day_stem", "hour_stem", "year_branch", "month_branch", "day_branch", "hour_branch"]:
        val = row.get(key, "")
        if val in ELEMENT:
            elements.append(ELEMENT[val])

    counts = Counter(elements)
    day_stem = row.get("day_stem", "")
    month_branch = row.get("month_branch", "")
    day_elem = ELEMENT.get(day_stem, "")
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

    analysis = f"당신의 사주 원국은 8글자 중 {strongest_elem}의 기운이 가장 강하고, {weakest_str}의 기운이 상대적으로 약합니다. 일간({day_stem})의 강약은 {strength}으로, {strength_desc} "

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
# [4] RAG + 심리학적 공감 + 원국 분석 답변 생성 엔진
# ==========================================
def get_file_hash(filepaths):
    hasher = hashlib.md5()
    for path in sorted(filepaths):
        if os.path.exists(path):
            hasher.update(path.encode('utf-8'))
            with open(path, 'rb') as f:
                hasher.update(f.read())
    return hasher.hexdigest()


def clean_pdf_text(text):
    if not text:
        return ""
    text = re.sub(r'[^.\n]*\?[^.\n]*', '', text)
    text = re.sub(r'\{[^{}]*\}', '', text)
    text = re.sub(r'\[[^\[\]]*\]', '', text)
    text = re.sub(r'\|.*?\|', '', text)
    text = re.sub(r'Page \d+ of \d+', '', text)
    text = re.sub(r'(classics engine|categories|primary classics|sub_topics|code|name|desc|title)[:\s]*', '', text, flags=re.IGNORECASE)
    text = re.sub(r'[^\w\s\.\,\!]', ' ', text)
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
        with st.spinner("📖 전자책(마스터북 포함)을 감지했습니다. 지식베이스를 완전히 새로 구축합니다..."):
            if os.path.exists("./chroma_db"):
                try:
                    shutil.rmtree("./chroma_db")
                except Exception:
                    pass

            st.cache_resource.clear()
            client = chromadb.PersistentClient(path="./chroma_db")
            collection = client.create_collection(name="nawoon_saju", embedding_function=embedding_functions.DefaultEmbeddingFunction())

            raw_text = ""
            for pdf_path in existing_pdfs:
                reader = PdfReader(pdf_path)
                raw_text += f"\n\n[출처: {pdf_path}]\n" + "".join([p.extract_text() or "" for p in reader.pages])

            cleaned_text = clean_pdf_text(raw_text)
            chunks = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=150).split_text(cleaned_text)

            batch_size = 100
            for i in range(0, len(chunks), batch_size):
                collection.add(
                    documents=chunks[i:i+batch_size],
                    metadatas=[{"source": "통합전자책"} for _ in chunks[i:i+batch_size]],
                    ids=[f"chunk_{i+j}" for j in range(len(chunks[i:i+batch_size]))]
                )

            conn = sqlite3.connect("nawoon_users.db")
            c = conn.cursor()
            c.execute("INSERT OR REPLACE INTO system (key, value) VALUES ('merged_pdf_hash', ?)", (current_hash,))
            conn.commit()
            conn.close()
            st.success(f"✅ 전자책의 {len(chunks)}개 지식이 완벽하게 학습되었습니다!")


def get_chroma_collection():
    client = get_chroma_client()
    return client.get_or_create_collection(name="nawoon_saju", embedding_function=embedding_functions.DefaultEmbeddingFunction())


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


def generate_curated_answer(question, saju_context, row, raw_context):
    if row is None:
        row = {}
    q = question.lower()
    day_master = row.get("day_stem", "")
    day_elem = ELEMENT.get(day_master, "")
    saju_analysis = analyze_saju(row)

    if any(k in q for k in ["이사", "이주", "방향", "집", "주거", "부동산"]):
        base = f"새로운 공간으로의 이동을 고민하고 계시군요. 낯선 환경에 대한 기대와 두려움이 공존하는 건 당연한 마음입니다. 사주를 살펴보면, {saju_analysis} 이사 방향은 당신에게 부족한 오행을 보충해주는 방향이 좋습니다. "
        snippet = find_snippet(raw_context, ["이사", "방향", "용신", "공간"])
        if snippet:
            base += f"전자책에 따르면 \"{snippet}\"라고 조언합니다. "
        base += "심리적으로는 지금의 불안을 인정하고, 새로운 공간에서의 긍정적인 루틴을 미리 그려보세요. 그것이 좋은 기운을 부르는 첫걸음입니다."
        return base

    if any(k in q for k in ["사업", "창업", "동업", "아이템", "자영업", "프랜차이즈", "업종"]):
        industry = {
            "목": "교육, 출판, 디자인, 패션, 식물/원예, 컨설팅",
            "화": "IT, 미디어, 방송, AI, 에너지, 뷰티, 엔터테인먼트",
            "토": "부동산, 건설, 플랫폼, 중개, 요식업, 유통",
            "금": "금융, 기계, 의료, 법무, 정밀기술, 자동차",
            "수": "무역, 유통, 컨설팅, 여행, 수산, 심리상담"
        }.get(day_elem, "자신의 전문성을 살릴 수 있는 분야")
        base = f"새로운 도전을 앞두고 설렘과 불안이 교차하시겠어요. 사업은 용기만으로도, 두려움만으로도 할 수 없는 일이지요. 당신의 원국을 분석해보면, {saju_analysis} {day_elem}의 기운을 살릴 수 있는 분야, 예를 들어 {industry} 쪽이 당신의 강점과 잘 맞습니다. "
        snippet = find_snippet(raw_context, ["사업", "창업", "동업", "아이템", "업종"])
        if snippet:
            base += f"전자책의 기록에 따르면 \"{snippet}\"라고 조언합니다. "
        base += "심리학적으로는 실패에 대한 두려움을 '배움의 과정'으로 재정의해보세요. 지금은 작은 검증을 통해 자신감을 쌓는 시기입니다."
        return base

    if any(k in q for k in ["재물", "돈", "투자", "자산", "재테크", "부자", "금전"]):
        base = f"경제적 안정에 대한 갈망은 누구나 느끼는 자연스러운 감정입니다. 당신이 재물에 관심을 갖는 것은 미래를 준비하려는 건강한 신호입니다. 사주를 살펴보면, {saju_analysis} 올해는 재물의 문이 열려 있지만, 들어오는 만큼 나가는 힘도 강한 해입니다. 적립과 분산의 원칙을 지키세요. "
        snippet = find_snippet(raw_context, ["재물", "재성", "정재", "편재", "적립"])
        if snippet:
            base += f"전자책에서는 \"{snippet}\"라고 조언합니다. "
        base += "심리학적으로는 돈에 대한 불안을 인정하되, 그것이 당신의 삶을 지배하게 두지 마세요. 재물은 서두르지 않을 때 오히려 더 크게 모입니다."
        return base

    if any(k in q for k in ["결혼", "연애", "배우자", "인연", "궁합", "애정", "재회", "짝사랑"]):
        base = f"인연을 기다리고 사랑을 꿈꾸는 당신의 마음이 느껴집니다. 사랑 앞에서 조급함과 외로움이 교차하는 것은 지극히 자연스러운 감정입니다. 사주를 살펴보면, {saju_analysis} 올해는 감정의 파도가 크지만, 그 파도를 넘어 함께하는 사람이 진짜 인연입니다. "
        snippet = find_snippet(raw_context, ["인연", "배우자", "결혼", "도화", "홍염"])
        if snippet:
            base += f"전자책에 따르면 \"{snippet}\"라고 합니다. "
        base += "심리학적으로는 인연을 '찾는 것'이 아니라 '준비하는 것'으로 관점을 바꿔보세요. 자신을 먼저 사랑할 때, 진짜 사랑이 찾아옵니다."
        return base

    if any(k in q for k in ["건강", "몸", "병원", "질병", "수술", "아프"]):
        base = f"몸과 마음의 건강을 걱정하는 당신의 마음이 느껴집니다. 건강에 대한 관심은 삶을 소중히 여기는 첫걸음입니다. 사주를 살펴보면, {saju_analysis} 특히 {day_elem}의 기운을 극하는 계절(환절기)에 컨디션 관리가 중요합니다. "
        snippet = find_snippet(raw_context, ["건강", "질병", "오행", "장부", "수면"])
        if snippet:
            base += f"전자책에서는 \"{snippet}\"라고 강조합니다. "
        base += "심리학적으로는 과로와 스트레스가 면역력을 떨어뜨린다는 사실을 기억하세요. 수면·수분·규칙적 식사, 이 세 가지를 지키는 것만으로도 큰 차이가 납니다."
        return base

    if any(k in q for k in ["성격", "기질", "장점", "단점", "성향", "나는 어떤", "타고난"]):
        base = f"자신의 본질을 이해하고 싶다는 것은 성장의 강력한 신호입니다. 당신은 자신을 더 깊이 알고 싶어 하는 사람입니다. 사주를 살펴보면, {saju_analysis} 당신은 섬세함과 추진력이 공존하는 사람입니다. 장점은 관찰력과 집중력, 단점은 지나친 완벽주의로 인한 자기 소진입니다. "
        snippet = find_snippet(raw_context, ["성정", "기질", "일간", "성격", "완벽"])
        if snippet:
            base += f"전자책에서는 \"{snippet}\"라고 표현합니다. "
        base += "심리학적으로는 자신의 단점을 억누르지 말고, 그것을 장점의 이면으로 바라보는 연습이 필요합니다. 자기 수용이 곧 성장의 시작입니다."
        return base

    if any(k in q for k in ["힘들", "우울", "감정", "기복", "불안", "스트레스", "고민", "포기"]):
        base = f"지금 많이 지쳐 있으시군요. 그 마음 충분히 이해합니다. 힘들 때는 힘들다고 말할 수 있는 용기가 필요합니다. 당신의 사주를 살펴보면, {saju_analysis} 당신은 감수성이 깊어서 기쁨도 슬픔도 크게 느끼는 사람입니다. 그 감수성이야말로 당신의 가장 큰 무기이기도 합니다. "
        snippet = find_snippet(raw_context, ["인성", "편인", "감정", "예술", "상상력", "내면"])
        if snippet:
            base += f"전자책에서는 \"{snippet}\"라고 위로합니다. "
        base += "심리학적으로는 지금의 감정을 판단하지 말고 그저 흘려보내는 연습을 해보세요. 잠시 멈추고 스스로를 돌보는 것이 가장 중요합니다. 반드시 다시 빛나는 순간이 옵니다."
        return base

    if any(k in q for k in ["올해", "운세", "전체", "흐름", "2026", "2027", "신년", "앞으로"]):
        base = f"앞날에 대한 기대와 궁금증이 크시군요. 미래를 준비하려는 당신의 태도는 매우 긍정적입니다. 사주를 살펴보면, {saju_analysis} 2026 병오년은 확산과 열정의 해, 2027 정미년은 수확과 정리의 해입니다. 지금 벌여놓은 일들을 정리하고 진짜 내 것이 되는 것에 집중하세요. "
        snippet = find_snippet(raw_context, ["2027", "정미", "병오", "세운", "대운"])
        if snippet:
            base += f"전자책에 따르면 \"{snippet}\"라고 분석합니다. "
        base += "심리학적으로는 미래에 대한 불안을 '설계의 기회'로 바꿔보세요. 한 걸음씩 나아가는 과정 자체가 의미 있습니다."
        return base

    if any(k in q for k in ["학업", "시험", "공부", "유학", "자격증", "수능", "고시"]):
        base = f"목표를 향해 나아가는 당신의 노력이 대단합니다. 학업과 시험은 인내와 집중력의 싸움이지요. 사주를 살펴보면, {saju_analysis} 올해는 인성(학문)의 기운이 들어오는 해라, 자격증이나 시험 준비에 유리한 시기입니다. "
        snippet = find_snippet(raw_context, ["학업", "시험", "인성", "문창", "학당"])
        if snippet:
            base += f"전자책에서는 \"{snippet}\"라고 조언합니다. "
        base += "심리학적으로는 결과에 대한 집착보다 과정에서의 작은 성취에 집중해보세요. 그 작은 성취들이 모여 큰 결과를 만듭니다."
        return base

    if any(k in q for k in ["인간관계", "대인", "친구", "동료", "상사", "부하", "인덕"]):
        base = f"사람들과의 관계에서 오는 고민이 많으시군요. 인간관계는 삶의 기쁨이자 때로는 가장 큰 상처의 근원이기도 합니다. 사주를 살펴보면, {saju_analysis} 당신은 상대방의 감정을 잘 읽는 편이라, 그만큼 상처도 깊게 받을 수 있습니다. "
        snippet = find_snippet(raw_context, ["인간관계", "귀인", "비견", "겁재", "인덕"])
        if snippet:
            base += f"전자책에 따르면 \"{snippet}\"라고 합니다. "
        base += "심리학적으로는 모든 관계를 '완벽하게' 유지하려는 부담을 내려놓으세요. 진짜 인연은 당신이 애쓰지 않아도 곁에 남는 사람들입니다."
        return base

    base_templates = [
        f"'{question}'에 대해 고민이 많으시군요. 그 마음 충분히 이해합니다. 당신의 사주 원국을 분석해보면, {saju_analysis} ",
        f"당신이 '{question}'을 고민하시는군요. 사주는 정해진 운명이 아니라 가능성의 지도입니다. {saju_analysis} ",
        f"'{question}'에 대한 답을 찾고 계시군요. {saju_analysis} "
    ]
    base = random.choice(base_templates)
    snippet = find_snippet(raw_context, ["사주", "운명", "기질", "흐름", "인생", "선택"])
    if snippet:
        base += f"전자책의 기록에 따르면 \"{snippet}\"라고 전합니다. "
    base += "심리학적으로는 지금의 고민을 '문제'가 아닌 '성장의 기회'로 바라보세요. 자신의 기질을 이해하고 받아들일 때, 비로소 운명의 주인이 될 수 있습니다."
    return base


def chat_like_human(question, saju_context, mode="chat", row=None):
    collection = get_chroma_collection()
    raw_context = ""
    if collection.count() > 0:
        search_query = f"{saju_context} {question}"
        results = collection.query(query_texts=[search_query], n_results=3)
        raw_context = "\n\n".join(results['documents'][0]) if results['documents'] else ""

    api_key = st.session_state.get("api_key", "")
    saju_analysis = analyze_saju(row)

    if not api_key:
        if mode == "report" and row:
            return generate_offline_ganmyeongji(row, raw_context), True
        else:
            return generate_curated_answer(question, saju_context, row, raw_context), True

    if mode == "report":
        prompt = f"""
        당신은 30년 경력의 노련한 철학관 원장님입니다.
        사용자의 사주를 풀이한 '전통 간명지(看命紙)'를 작성해 주세요.
        절대 번호나 기호를 쓰지 말고, '명국(命局)의 대요', '성정(性情)', '직업(職業)', '재물(財物)', '대운(大運)' 5가지 소제목으로 줄글 형태의 문어체(~이다)로 작성하세요.
        
        [사주 정보]: {saju_context}
        [사주 원국 분석]: {saju_analysis}
        [참고 지식베이스]: {raw_context}
        """
    else:
        prompt = f"""
        당신은 심리학적 통찰력과 명리학을 겸비한 최고의 상담가입니다.
        [상담 원칙]
        1. 먼저 내담자의 감정에 깊이 공감하고 위로하세요. (심리학적 공감)
        2. 내담자의 사주 원국({saju_analysis})을 분석하여 구체적인 근거를 제시하세요.
        3. 실질적이고 현실적인 대안(행동 지침)을 1~2가지 제시하세요.
        4. 절대 지식베이스의 문장을 그대로 복사하지 말고, 자연스러운 대화체로 풀어내세요.
        5. 번호나 목록 기호를 쓰지 말고 줄글로 작성하세요.
        
        [사주 정보]: {saju_context}
        [사주 원국 분석]: {saju_analysis}
        [내담자의 고민]: {question}
        """

    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-1.5-flash-latest')
        response = model.generate_content(prompt)
        result = response.text
        result = re.sub(r'\{[^{}]*\}', '', result)
        result = re.sub(r'\[[^\[\]]*\]', '', result)
        return result, False
    except Exception:
        if mode == "report" and row:
            return generate_offline_ganmyeongji(row, raw_context), True
        else:
            return generate_curated_answer(question, saju_context, row, raw_context), True


def generate_offline_ganmyeongji(row, raw_context):
    if row is None:
        row = {}
    day_master = row.get("day_stem", "甲")
    day_elem = ELEMENT.get(day_master, "")
    month_branch = row.get("month_branch", "子")
    saju_analysis = analyze_saju(row)

    def find_snip(keywords, max_len=100):
        cleaned = clean_pdf_text(raw_context) if raw_context else ""
        for s in re.split(r'[.。!]', cleaned):
            s = s.strip()
            if 15 <= len(s) <= max_len and any(k in s for k in keywords):
                if any(bad in s for bad in ['?', 'Page', '{', '}']):
                    continue
                return s
        return None

    myeongguk = f"당신의 일간은 {day_master}({day_elem})이며, 월지는 {month_branch}입니다. {saju_analysis} "
    s = find_snip(["일간", "명국", "기질"])
    if s:
        myeongguk += f"전자책에서는 \"{s}\"라고 전합니다. "

    seongjeong = f"{day_master}({day_elem}) 일간의 성정은 섬세함과 추진력이 공존하는 구조입니다. 겉으로는 차분해 보이지만, 내면에는 강한 의지와 자존심이 자리하고 있습니다. "
    s = find_snip(["성정", "성격", "기질", "완벽"])
    if s:
        seongjeong += f"\"{s}\"라는 기록이 이를 뒷받침합니다. "
    seongjeong += "자신의 기질을 이해할 때, 인간관계와 커리어 모두에서 더 나은 선택을 할 수 있습니다."

    job_wealth = f"직업과 재물에 관해서는 {day_master}의 {day_elem} 기운이 발현되는 분야에서 성취가 큽니다. 급격한 확장보다 '내실 있는 성장'이 당신의 재물 구조에 맞습니다. "
    s = find_snip(["직업", "재물", "적성", "커리어", "재성"])
    if s:
        job_wealth += f"전자책의 기록에 따르면 \"{s}\"이라고 조언합니다. "
    job_wealth += "돈은 서두르지 않을 때 오히려 더 크게 모입니다."

    daeun = f"앞으로 3년간의 흐름은 '내실 다지기 → 결실 맺기'의 구조입니다. 2026 병오년은 확산의 해, 2027 정미년은 수확의 해입니다. "
    s = find_snip(["2027", "정미", "병오", "대운", "세운"])
    if s:
        daeun += f"\"{s}\"라는 기록이 있습니다. "
    daeun += "지금의 노력이 곧 단단한 결실로 이어질 것입니다. 흔들리지 말고 나아가세요."

    return (
        f"<div class='ganmyeongji-section-title'>명국(命局)의 대요</div><div class='ganmyeongji-text'>{myeongguk}</div>"
        f"<div class='ganmyeongji-section-title'>타고난 성정(性情)</div><div class='ganmyeongji-text'>{seongjeong}</div>"
        f"<div class='ganmyeongji-section-title'>직업과 재물(財物)</div><div class='ganmyeongji-text'>{job_wealth}</div>"
        f"<div class='ganmyeongji-section-title'>대운(大運)과 조언</div><div class='ganmyeongji-text'>{daeun}</div>"
    )


def format_to_ganmyeongji(text):
    if not text:
        return text
    text = re.sub(r'^\s*\d+\.\s*', '', text, flags=re.MULTILINE)
    text = re.sub(r'^\s*[-*]\s*', '', text, flags=re.MULTILINE)
    paragraphs = text.split('\n')
    formatted_html = ""
    for p in paragraphs:
        p = p.strip()
        if not p:
            continue
        if len(p) < 30 and (":" in p or p.endswith("다.") == False and p.endswith("요.") == False):
            clean_title = re.sub(r'[\[\]\(\)0-9.]', '', p).strip()
            if clean_title:
                formatted_html += f"<div class='ganmyeongji-section-title'>{clean_title}</div>"
        else:
            formatted_html += f"<div class='ganmyeongji-text'>{p}</div>"
    return formatted_html


# ==========================================
# [5] UI 렌더링
# ==========================================
def nav_bar():
    cur = st.session_state.page
    email = st.session_state.get("email", "")
    rec = get_user_record(email)
    unlocked = is_user_unlocked(email)
    effective_tier = rec["plan_tier"] if unlocked else "FREE"
    effective_limit = rec["chat_limit"] if unlocked else FREE_CHAT_LIMIT
    used = rec["usage_count"]

    if effective_tier == "PRO":
        rem_text = "플랜 <b>PRO</b> · 채팅 무제한"
    elif not unlocked and rec["plan_tier"] != "FREE":
        rem_text = f"잠금 <b>{rec['plan_tier']}</b> · 비밀번호 인증 필요"
    else:
        rem_text = f"플랜 <b>{effective_tier}</b> · 채팅 {max(0, effective_limit - used)}회"

    pillars_badge = f" · {st.session_state.profile_pillars}" if st.session_state.profile_pillars else ""
    topbar_html = (
        f'<div class="nawoon-topbar">'
        f'<div class="nawoon-brand"><span>☯ 나운명리</span><span class="nawoon-badge">사주 AI 챗봇{pillars_badge}</span></div>'
        f'<div class="plan-status-pill">{rem_text}</div>'
        f'</div>'
    )
    st.markdown(topbar_html, unsafe_allow_html=True)

    nav_items = [
        ("home", "홈", '<path d="M3 10.5L12 3l9 7.5"/><path d="M5 9.5V20h14V9.5"/><path d="M9.5 20v-6h5v6"/>'),
        ("chat", "상담", '<path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/>'),
        ("result", "명식", '<rect x="4" y="3" width="16" height="18" rx="2"/><line x1="8" y1="8" x2="16" y2="8"/><line x1="8" y1="12" x2="16" y2="12"/><line x1="8" y1="16" x2="12" y2="16"/>'),
        ("daily", "오늘", '<circle cx="12" cy="12" r="4.5"/><line x1="12" y1="2.5" x2="12" y2="5"/><line x1="12" y1="19" x2="12" y2="21.5"/><line x1="2.5" y1="12" x2="5" y2="12"/><line x1="19" y1="12" x2="21.5" y2="12"/><line x1="5.2" y1="5.2" x2="7" y2="7"/><line x1="17" y1="17" x2="18.8" y2="18.8"/><line x1="18.8" y1="5.2" x2="17" y2="7"/><line x1="7" y1="17" x2="5.2" y2="18.8"/>'),
        ("premium", "플랜", '<circle cx="12" cy="12" r="9"/><polygon points="15.5 8.5 13.8 13.8 8.5 15.5 10.2 10.2 15.5 8.5"/>'),
        ("ebook", "전자책", '<path d="M2 4h6a4 4 0 0 1 4 4v12a3 3 0 0 0-3-3H2z"/><path d="M22 4h-6a4 4 0 0 0-4 4v12a3 3 0 0 1 3-3h7z"/>')
    ]

    links_html = "".join(
        f'<a class="nawoon-nav-link {"active" if (cur == key or (key == "home" and cur == "birth") or (key == "result" and cur == "timeline")) else ""}" href="?tab={key}" target="_self"><svg viewBox="0 0 24 24">{svg_path}</svg><span>{label}</span></a>'
        for key, label, svg_path in nav_items
    )
    st.markdown(f'<nav class="nawoon-bottom-nav">{links_html}</nav>', unsafe_allow_html=True)


def render_myeongshik_simple(row):
    day_stem = row.get("day_stem", "甲")
    order = [
        ("時 (말년)", row.get("hour_stem"), row.get("hour_branch")),
        ("日 (본원)", row.get("day_stem"), row.get("day_branch")),
        ("月 (청년)", row.get("month_stem"), row.get("month_branch")),
        ("年 (초년)", row.get("year_stem"), row.get("year_branch"))
    ]
    heads = "".join(f"<th>{lab}</th>" for lab, _, _ in order)
    row_sip_st, row_st, row_br, row_sip_br = [], [], [], []

    for idx, (_, stem, branch) in enumerate(order):
        stem, branch = stem or "?", branch or "?"
        sip_s = "일간(나)" if idx == 1 else get_sipsung_label(day_stem, stem)
        sip_b = get_sipsung_label(day_stem, branch)
        row_sip_st.append(f"<td style='font-size:11.5px; color:#f7dc9c; font-weight:700; padding:6px 2px;'>{sip_s}</td>")
        row_st.append(f"<td style='background:{STEM_COLOR.get(stem,'#444')};color:#fff;font-family:var(--font-serif);font-size:1.55rem;font-weight:800;padding:11px 4px;'>{stem}<div style='font-size:10.5px;font-weight:500;opacity:0.9;'>{STEM_HANGUL.get(stem,'')}({ELEMENT.get(stem,'')})</div></td>")
        row_br.append(f"<td style='background:{BRANCH_BG.get(branch,'#333')};color:{BRANCH_FG.get(branch,'#fff')};font-family:var(--font-serif);font-size:1.55rem;font-weight:800;padding:11px 4px;'>{branch}<div style='font-size:10.5px;font-weight:500;opacity:0.9;'>{BRANCH_HANGUL.get(branch,'')}({ELEMENT.get(branch,'')})</div></td>")
        row_sip_br.append(f"<td style='font-size:11.5px; color:#e6c17a; font-weight:600; padding:6px 2px;'>{sip_b}</td>")

    elems = [ELEMENT[row[k]] for k in ["year_stem", "month_stem", "day_stem", "hour_stem", "year_branch", "month_branch", "day_branch", "hour_branch"] if row.get(k) in ELEMENT]
    counts = Counter(elems)
    el_colors = {"목": "#6ee7b7", "화": "#fca5a5", "토": "#fcd34d", "금": "#e2e8f0", "수": "#93c5fd"}
    el_hanja = {"목": "목(木)", "화": "화(火)", "토": "토(土)", "금": "금(金)", "수": "수(水)"}
    bars_html = "".join(
        f"<div class='ohaeng-bar-row'><span class='ohaeng-label' style='color:{el_colors[e]};'>{el_hanja[e]}</span><div class='ohaeng-track'><div class='ohaeng-fill' style='width:{max(6, int(round((counts.get(e, 0) / 8) * 100)))}%; background:{el_colors[e]};'></div></div><span class='ohaeng-pct'>{counts.get(e, 0)}개 ({int(round((counts.get(e, 0) / 8) * 100))}%)</span></div>"
        for e in ["목", "화", "토", "금", "수"]
    )

    html = (
        f"<div class='saju-card'>"
        f"<div class='saju-title'><span>四柱八字 (사주 원국 명식표)</span><span style='font-size:12px;color:#f7dc9c;'>{STEM_HANGUL.get(day_stem,'')}{BRANCH_HANGUL.get(row.get('day_branch',''),'')}일주</span></div>"
        f"<table class='saju-table'><tr>{heads}</tr><tr>{''.join(row_sip_st)}</tr><tr>{''.join(row_st)}</tr><tr>{''.join(row_br)}</tr><tr>{''.join(row_sip_br)}</tr></table>"
        f"<div style='margin-top:14px; padding-top:12px; border-top:1px solid rgba(230,193,122,0.2);'>"
        f"<div style='font-size:12.5px; font-weight:700; color:#e6c17a; margin-bottom:8px;'>五行 에너지 분포</div>{bars_html}</div></div>"
    )
    st.markdown(html, unsafe_allow_html=True)


def render_dayun_simple(dayun, forward=True, show_detail=False):
    cells = []
    detail_rows = []
    cur_year = datetime.now().year
    for d in dayun:
        gz = d.get("ganzhi") or "??"
        hg = d.get("hangul") or gz
        stem, br = (gz[0], gz[1]) if len(gz) >= 2 else ("?", "?")
        st_yr = d.get("start_year", cur_year)
        is_cur = (st_yr <= cur_year < st_yr + 10)
        border_style = "border: 1.5px solid #f7dc9c; background: rgba(118,35,30,0.35);" if is_cur else ""
        cells.append(
            f"<td style='padding:6px 3px;{border_style}'>"
            f"<div style='font-size:10.5px;color:#f7dc9c;font-weight:700;'>{d.get('start_age')}-{d.get('end_age')}</div>"
            f"<div style='background:{STEM_COLOR.get(stem,'#444')};color:#fff;font-family:var(--font-serif);font-weight:800;padding:7px 2px;border-radius:4px 4px 0 0'>{stem}</div>"
            f"<div style='background:{BRANCH_BG.get(br,'#333')};color:{BRANCH_FG.get(br,'#fff')};font-family:var(--font-serif);font-weight:800;padding:7px 2px;border-radius:0 0 4px 4px'>{br}</div>"
            f"</td>"
        )
        badge_txt = " <span class='nawoon-badge'>현재 대운</span>" if is_cur else ""
        el_pair = f"{ELEMENT.get(stem, '')}·{ELEMENT.get(br, '')}"
        detail_rows.append(
            f"<div class='dayun-item-row {'active-dayun' if is_cur else ''}'>"
            f"<div><b>{d.get('start_age')}~{d.get('end_age')}세</b> ({st_yr}~{st_yr+9}년){badge_txt}</div>"
            f"<div style='font-family:var(--font-serif);color:#f7dc9c;font-weight:700;'>{gz} ({hg}) · {el_pair}</div>"
            f"</div>"
        )

    direction = "순행" if forward else "역행"
    detail_html = ""
    if show_detail and detail_rows:
        detail_html = (
            f"<div style='margin-top:14px; padding-top:12px; border-top:1px solid rgba(230,193,122,0.22);'>"
            f"<div style='font-size:12.5px; font-weight:700; color:#e6c17a; margin-bottom:8px;'>📌 연도·연령대별 대운 상세 흐름</div>"
            f"{''.join(detail_rows)}</div>"
        )

    html = (
        f"<div class='saju-card'>"
        f"<div class='saju-title'><span>🌊 10년 대운 흐름 ({direction})</span><span style='font-size:11.5px;color:#b5bfd3;'>현재 대운 강조</span></div>"
        f"<table class='saju-table'><tr>{''.join(cells)}</tr></table>{detail_html}</div>"
    )
    st.markdown(html, unsafe_allow_html=True)


def render_daily_hero(fort):
    today_str = datetime.now().strftime("%Y년 %m월 %d일")
    phy, emo, intel = fort['bio']['신체'], fort['bio']['감정'], fort['bio']['지성']

    def state_txt(v):
        if v >= 0.5:
            return "최상승 구간"
        if v >= 0.1:
            return "안정 활력기"
        if v > -0.1:
            return "전환 주의일"
        if v > -0.5:
            return "충전 완만기"
        return "휴식 권장기"

    lucky = fort.get("lucky", {"dir": "동남방", "color": "청록 · 금색", "num": "3 · 8", "food": "신선한 잎채소"})
    weak_el = fort.get("weakest_elem", "수")
    today_x = f"{12 + (3 / 14) * 336:.1f}"

    hero_html = (
        f"<div class='hero-daily'>"
        f"<div class='hero-date'>{today_str} · 오늘 일진 {fort['today']}</div>"
        f"<div class='hero-title'>오늘은 「{fort['theme']}」의 날</div>"
        f"<div class='hero-desc'>{fort['desc']}</div>"
        f"<div class='hero-score'>{fort['score']}점</div></div>"
    )

    bio_card_html = (
        f"<div class='saju-card'>"
        f"<div class='saju-title'><span>📈 오늘의 바이오리듬 & 명리 운기</span><span style='font-size:12px;color:#f7dc9c;'>종합 {fort['score']}점</span></div>"
        f"<div class='bio-metrics-grid'>"
        f"<div class='bio-stat-box'><div class='bio-stat-label'>신체 리듬</div><div class='bio-stat-val' style='color:#6ee7b7;'>{int(phy*100):+d}%</div><div class='bio-stat-state'>{state_txt(phy)}</div></div>"
        f"<div class='bio-stat-box'><div class='bio-stat-label'>감성 리듬</div><div class='bio-stat-val' style='color:#fca5a5;'>{int(emo*100):+d}%</div><div class='bio-stat-state'>{state_txt(emo)}</div></div>"
        f"<div class='bio-stat-box'><div class='bio-stat-label'>지성 리듬</div><div class='bio-stat-val' style='color:#93c5fd;'>{int(intel*100):+d}%</div><div class='bio-stat-state'>{state_txt(intel)}</div></div>"
        f"<div class='bio-stat-box'><div class='bio-stat-label'>일진 운기</div><div class='bio-stat-val' style='color:#f7dc9c;'>{fort['score']}점</div><div class='bio-stat-state'>{fort['theme']}</div></div>"
        f"</div>"
        f"<div class='bio-chart-wrap'>"
        f'<svg viewBox="0 0 360 140" width="100%" height="135" xmlns="http://www.w3.org/2000/svg">'
        f'<line x1="12" y1="70" x2="348" y2="70" stroke="rgba(230,193,122,0.28)" stroke-dasharray="3,3" stroke-width="1" />'
        f'<line x1="{today_x}" y1="12" x2="{today_x}" y2="130" stroke="#f7dc9c" stroke-width="1.4" stroke-dasharray="2,2" />'
        f'<text x="{today_x}" y="11" fill="#f7dc9c" font-size="9.5" text-anchor="middle">오늘</text>'
        f'<polyline fill="none" stroke="#6ee7b7" stroke-width="2.2" points="{fort["chart_pts"]["phy"]}" />'
        f'<polyline fill="none" stroke="#fca5a5" stroke-width="2.2" points="{fort["chart_pts"]["emo"]}" />'
        f'<polyline fill="none" stroke="#93c5fd" stroke-width="2.2" points="{fort["chart_pts"]["int"]}" />'
        f"</svg>"
        f"<div class='bio-legend'><span>● 신체(23일)</span><span>● 감성(28일)</span><span>● 지성(33일)</span><span style='color:#f7dc9c;'>│ 오늘 기준선</span></div>"
        f"</div></div>"
    )

    rhythm_tip = (
        f"지성 리듬({int(intel*100):+d}%)이 신체 리듬({int(phy*100):+d}%)보다 높습니다. 기획·문서 작성·중요한 의사결정에 에너지를 집중하세요."
        if intel >= phy else
        f"신체 리듬({int(phy*100):+d}%)이 활발한 날입니다. 가벼운 산책이나 현장 미팅, 정리 정돈처럼 몸을 움직이는 활동에서 행운이 따릅니다."
    )
    caution_tip = (
        f"감성 리듬({int(emo*100):+d}%)이 완만한 구간이므로 사소한 말에 예민해질 수 있습니다. 늦은 밤 감정적 연락이나 충동 지출은 미루세요."
        if emo < 0 else
        "운기가 상승할수록 주변의 부탁이 늘어날 수 있습니다. 본인의 핵심 일정이 흔들리지 않도록 우선순위를 명확히 지키세요."
    )

    guideline_html = (
        f"<div class='saju-card'>"
        f"<div class='saju-title'><span>🧭 오늘의 생활 지침 (開運 가이드)</span><span style='font-size:11.5px;color:#f7dc9c;'>보완 오행: {weak_el}</span></div>"
        f"<div class='lucky-grid'>"
        f"<div class='lucky-item'><div class='lucky-label'>오늘의 길방위</div><div class='lucky-val'>{lucky['dir']}</div></div>"
        f"<div class='lucky-item'><div class='lucky-label'>행운의 색상</div><div class='lucky-val'>{lucky['color']}</div></div>"
        f"<div class='lucky-item'><div class='lucky-label'>행운의 숫자</div><div class='lucky-val'>{lucky['num']}</div></div>"
        f"</div>"
        f"<div class='guideline-box'><div class='guideline-head'>1. 오행 보완 개운 액션 ({weak_el} 기운 보충)</div><div class='guideline-body'>원국에서 보완이 필요한 <b>{weak_el}</b> 기운을 채우기 위해 <b>{lucky['color']}</b> 계열 소품이나 의상을 활용하고, 식사 시 <b>{lucky['food']}</b>을 챙기시면 기운 순환이 한결 부드러워집니다.</div></div>"
        f"<div class='guideline-box'><div class='guideline-head'>2. 바이오리듬 맞춤 일과 배분</div><div class='guideline-body'>{rhythm_tip}</div></div>"
        f"<div class='guideline-box caution'><div class='guideline-head'>3. 오늘 피해야 할 주의사항</div><div class='guideline-body'>{caution_tip}</div></div>"
        f"<div style='margin-top:12px;'><div style='font-size:12.5px; font-weight:700; color:#e6c17a; margin-bottom:8px;'>⏳ 시간대별 생활 리듬</div>"
        f"<div class='time-slot-grid'>"
        f"<div class='time-slot'><div class='time-slot-period'>오전 (巳·午시)</div><div class='time-slot-desc'>판단력이 맑아 핵심 업무·계획 수립에 최적</div></div>"
        f"<div class='time-slot'><div class='time-slot-period'>오후 (未·申시)</div><div class='time-slot-desc'>{lucky['dir']} 방향 이동 및 대인 협의 길함</div></div>"
        f"<div class='time-slot'><div class='time-slot-period'>저녁 (酉·戌시)</div><div class='time-slot-desc'>하루 기운을 정돈하고 충분한 수면으로 충전</div></div>"
        f"</div></div></div>"
    )

    st.markdown(hero_html + bio_card_html + guideline_html, unsafe_allow_html=True)


# ==========================================
# [6] 페이지별 로직
# ==========================================
def page_home():
    nav_bar()

    hero_svg_html = (
        '<div class="home-hero-frame">'
        '<div class="royal-seal-wrap">'
        '<div class="royal-seal"><div class="royal-seal-text">나운<br/>명리</div><div class="royal-seal-sub">NAUN MYUNGRI</div></div>'
        '</div>'
        '<div class="celestial-wheel-wrap">'
        '<svg class="celestial-wheel-svg" viewBox="0 0 300 300" xmlns="http://www.w3.org/2000/svg">'
        '<defs><radialGradient id="goldGlow" cx="50%" cy="50%" r="50%"><stop offset="0%" stop-color="#f7dc9c" stop-opacity="0.38" /><stop offset="70%" stop-color="#e6c17a" stop-opacity="0.08" /><stop offset="100%" stop-color="#070d1c" stop-opacity="0" /></radialGradient></defs>'
        '<circle cx="150" cy="150" r="142" fill="url(#goldGlow)" />'
        '<g class="spin-slow">'
        '<circle cx="150" cy="150" r="134" fill="none" stroke="#e6c17a" stroke-width="1.2" stroke-opacity="0.7" />'
        '<circle cx="150" cy="150" r="118" fill="none" stroke="#e6c17a" stroke-width="0.9" stroke-opacity="0.45" />'
        '<circle cx="150" cy="150" r="96" fill="none" stroke="#e6c17a" stroke-width="1" stroke-opacity="0.55" />'
        '<g fill="#f7dc9c" font-family="Noto Serif KR, serif" font-size="11" text-anchor="middle">'
        '<text x="150" y="29">子</text><text x="210" y="45">丑</text><text x="255" y="90">寅</text>'
        '<text x="272" y="154">卯</text><text x="255" y="216">辰</text><text x="210" y="261">巳</text>'
        '<text x="150" y="278">午</text><text x="90" y="261">未</text><text x="45" y="216">申</text>'
        '<text x="28" y="154">酉</text><text x="45" y="90">戌</text><text x="90" y="45">亥</text>'
        '</g>'
        '<g stroke="#e6c17a" stroke-width="0.7" stroke-opacity="0.35">'
        '<line x1="150" y1="16" x2="150" y2="32" /><line x1="150" y1="268" x2="150" y2="284" />'
        '<line x1="16" y1="150" x2="32" y2="150" /><line x1="268" y1="150" x2="284" y2="150" />'
        '<line x1="55" y1="55" x2="67" y2="67" /><line x1="233" y1="233" x2="245" y2="245" />'
        '<line x1="245" y1="55" x2="233" y2="67" /><line x1="67" y1="233" x2="55" y2="245" />'
        '</g>'
        '</g>'
        '<g class="spin-reverse">'
        '<polygon points="150,58 230,196 70,196" fill="none" stroke="#e6c17a" stroke-width="0.85" stroke-opacity="0.45" />'
        '<polygon points="150,242 230,104 70,104" fill="none" stroke="#e6c17a" stroke-width="0.85" stroke-opacity="0.45" />'
        '<circle cx="150" cy="58" r="2.5" fill="#f7dc9c" /><circle cx="230" cy="196" r="2.5" fill="#f7dc9c" />'
        '<circle cx="70" cy="196" r="2.5" fill="#f7dc9c" /><circle cx="150" cy="242" r="2.5" fill="#f7dc9c" />'
        '<circle cx="230" cy="104" r="2.5" fill="#f7dc9c" /><circle cx="70" cy="104" r="2.5" fill="#f7dc9c" />'
        '</g>'
        '<circle cx="150" cy="150" r="42" fill="#091226" stroke="#f7dc9c" stroke-width="2" />'
        '<path d="M150,112 A38,38 0 0,1 150,188 A19,19 0 0,1 150,150 A19,19 0 0,0 150,112 Z" fill="#e6c17a" />'
        '<circle cx="150" cy="131" r="5.5" fill="#091226" />'
        '<circle cx="150" cy="169" r="5.5" fill="#e6c17a" />'
        '</svg>'
        '</div>'
        '<h1 class="hero-headline">사주를 넣는 순간<br/>운명의 지도가 열립니다</h1>'
        '<div class="hero-sub-pill">✦ 전자책 지식베이스 · AI 상담 · 대운 분석 ✦</div>'
        '</div>'
    )
    st.markdown(hero_svg_html, unsafe_allow_html=True)

    email = st.session_state.get("email", "")
    rec = get_user_record(email)
    unlocked = is_user_unlocked(email)
    disp_tier = rec["plan_tier"] if unlocked else f"{rec['plan_tier']}(잠금)"

    if st.session_state.profile_pillars:
        banner_html = (
            f"<div class='profile-banner'>"
            f"<div style='color:#e6c17a; font-size:12px;'>등록된 사주 명식 (보관됨)</div>"
            f"<div class='profile-pillars'>{st.session_state.profile_pillars}</div>"
            f"<div style='color:#b5bfd3; font-size:12px;'>오늘도 내 흐름을 확인하세요 <span class='nawoon-badge'>{disp_tier}</span></div></div>"
        )
        st.markdown(banner_html, unsafe_allow_html=True)

        if st.button("☀ 오늘 운세 · 바이오리듬 바로보기", type="primary", use_container_width=True):
            go("daily")

        c1, c2, c3 = st.columns(3)
        if c1.button("📜 명식·간명지", use_container_width=True):
            go("result")
        if c2.button("💬 AI 상담", use_container_width=True):
            go("chat")
        if c3.button("🔄 사주 변경", use_container_width=True):
            go("birth")
    else:
        if st.button("+ 사주 등록하고 오늘 운세 보기", type="primary", use_container_width=True):
            go("birth")

    st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
    q1, q2 = st.columns(2)
    if q1.button("🌊 대운 기록 타임라인", use_container_width=True):
        go("timeline")
    if q2.button("📖 나운명리 전자책 열람", use_container_width=True):
        go("ebook")

    with st.expander("🛠️ 연구소 관리자 메뉴"):
        if st.button("관리자 설정 및 구독 파이프라인 열기", use_container_width=True):
            go("admin")


def page_daily():
    nav_bar()
    if not st.session_state.profile_pillars:
        st.warning("사주를 먼저 등록해주세요.")
        if st.button("+ 사주 등록하기", type="primary", use_container_width=True):
            go("birth")
        return
    row = st.session_state.profile_row
    fort = get_daily_fortune(row["day_stem"], row=row)
    render_daily_hero(fort)


def page_birth():
    nav_bar()
    st.markdown(
        "<div class='saju-card'><div class='saju-title'><span>☯ 사주 명식 등록</span><span style='font-size:12px;color:#b5bfd3;'>만세력 정밀 산출</span></div>"
        "<div style='font-size:12.5px; color:#b5bfd3;'>생년월일시를 입력하시면 사주팔자 원국과 대운 타임라인·오늘의 운세를 즉시 분석하며 창을 닫기 전까지 보관됩니다.</div></div>",
        unsafe_allow_html=True
    )

    cur_row = st.session_state.get("profile_row", {})
    cur_meta = st.session_state.get("profile_meta", {})

    default_gender_idx = 1 if cur_row.get("gender") == "여" else 0
    default_date = date(
        cur_row.get("birth_year", 1990),
        cur_row.get("birth_month", 5),
        cur_row.get("birth_day", 15)
    ) if cur_row.get("birth_year") else date(1990, 5, 15)
    default_hour = int(cur_meta.get("birth_hour", 12))
    default_minute = int(cur_meta.get("birth_minute", 0))

    gender = st.radio("성별", ["남", "여"], index=default_gender_idx, horizontal=True)
    birth = st.date_input("생년월일 (양력)", default_date, date(1920, 1, 1), date(2026, 12, 31))
    h1, h2 = st.columns(2)
    hour = h1.number_input("출생 시 (0~23시)", 0, 23, default_hour)
    minute = h2.number_input("출생 분 (0~59분)", 0, 59, default_minute)

    if st.button("사주 저장하고 오늘 운세 보기", type="primary", use_container_width=True):
        row, pillars = calculate_chart(birth, datetime.strptime(f"{hour}:{minute}", "%H:%M").time())
        row["gender"] = gender
        dayun, forward = compute_dayun(row, birth.year, gender)
        st.session_state.profile_pillars = pillars
        st.session_state.profile_row = row
        st.session_state.profile_meta = {
            "dayun": dayun,
            "forward": forward,
            "birth_year": birth.year,
            "birth_hour": int(hour),
            "birth_minute": int(minute)
        }
        _save_saju_persistence()
        go("daily")


def page_result():
    nav_bar()
    if not st.session_state.profile_pillars:
        st.warning("사주를 먼저 등록해주세요.")
        if st.button("+ 사주 등록하기", type="primary", use_container_width=True):
            go("birth")
        return

    row = st.session_state.profile_row
    meta = st.session_state.profile_meta
    pillars = st.session_state.profile_pillars

    result_banner = (
        f"<div class='profile-banner'><div style='color:#e6c17a; font-size:12px;'>사주 원국 명식</div>"
        f"<div class='profile-pillars'>{pillars}</div>"
        f"<p style='margin:6px 0 0; color:#b5bfd3; font-size:12.5px;'>지금은 기반을 다지는 구간입니다. 서두르지 마세요.</p></div>"
    )
    st.markdown(result_banner, unsafe_allow_html=True)

    render_myeongshik_simple(row)
    render_dayun_simple(meta.get("dayun", []), meta.get("forward", True), show_detail=False)

    st.markdown(
        "<div class='saju-card'><div class='saju-title'><span>📅 세운 (연도별 흐름)</span></div><div>"
        "<span class='chip'>2025 乙巳</span>"
        "<span class='chip' style='border-color:#f7dc9c; background:rgba(118,35,30,0.45);'>2026 丙午 ★올해</span>"
        "<span class='chip'>2027 丁未</span>"
        "<span class='chip'>2028 戊申</span>"
        "<span class='chip'>2029 己酉</span></div></div>",
        unsafe_allow_html=True
    )

    st.markdown("### 📜 전통 간명지(看命紙) 리포트")

    if st.button("간명지 받기", type="primary", use_container_width=True):
        with st.spinner("붓을 들어 간명지를 작성하고 계십니다..."):
            saju_context = f"사주팔자: {pillars}, 일간: {row['day_stem']}, 월지: {row['month_branch']}"
            result_text, is_fallback = chat_like_human("사주 종합 분석", saju_context, mode="report", row=row)

            ganmyeongji_html = result_text if is_fallback else format_to_ganmyeongji(result_text)
            full_html = f"<div class='ganmyeongji-card'><div class='ganmyeongji-title'>看命紙 (간명지)</div>{ganmyeongji_html}<div class='ganmyeongji-footer'>나운명리 연구소 · 당신의 빛나는 내일을 응원합니다</div></div>"
            st.markdown(full_html, unsafe_allow_html=True)

    st.divider()
    if st.button("💬 이 사주로 고민 상담하기", type="primary", use_container_width=True):
        go("chat")


def page_timeline():
    nav_bar()
    st.markdown("### 🌊 대운 기록 타임라인")
    if not st.session_state.profile_pillars:
        st.info("사주명식을 먼저 입력하시면 대운 기록 타임라인 결과가 표시됩니다.")
        if st.button("+ 사주 등록하기", type="primary", use_container_width=True):
            go("birth")
        return

    row = st.session_state.profile_row
    meta = st.session_state.profile_meta
    pillars = st.session_state.profile_pillars
    dayun = meta.get("dayun", [])
    forward = meta.get("forward", True)

    if not dayun and row.get("birth_year"):
        dayun, forward = compute_dayun(row, row["birth_year"], row.get("gender", "남"))
        st.session_state.profile_meta["dayun"] = dayun
        st.session_state.profile_meta["forward"] = forward
        _save_saju_persistence()

    st.markdown(
        f"<div class='profile-banner'>"
        f"<div style='color:#e6c17a; font-size:12px;'>등록된 사주명식 대운 분석</div>"
        f"<div class='profile-pillars'>{pillars}</div>"
        f"<div style='color:#b5bfd3; font-size:12.5px;'>대운 진행 방향: <b>{'순행(順行)' if forward else '역행(逆行)'}</b> · {analyze_saju(row)}</div>"
        f"</div>",
        unsafe_allow_html=True
    )

    render_dayun_simple(dayun, forward, show_detail=True)

    st.markdown(
        "<div class='saju-card'><div class='saju-title'><span>📅 주요 세운(歲運) 연계 흐름</span></div>"
        "<div style='font-size:13px; color:#b5bfd3; line-height:1.65; margin-bottom:10px;'>"
        "현재 10년 대운의 기운 위에 매년 세운이 더해지며 구체적인 사건과 기회가 형성됩니다."
        "</div><div>"
        "<span class='chip'>2025 乙巳</span>"
        "<span class='chip' style='border-color:#f7dc9c; background:rgba(118,35,30,0.45);'>2026 丙午 ★올해</span>"
        "<span class='chip'>2027 丁未</span>"
        "<span class='chip'>2028 戊申</span>"
        "<span class='chip'>2029 己酉</span>"
        "</div></div>",
        unsafe_allow_html=True
    )


def page_chat():
    nav_bar()
    st.markdown("### 💬 나운명리 사주 AI 상담")
    if not st.session_state.profile_pillars:
        st.info("먼저 사주를 등록해주세요.")
        if st.button("+ 사주 등록하기", type="primary", use_container_width=True):
            go("birth")
        return

    email = st.session_state.get("email", "")
    rec = get_user_record(email)
    unlocked = is_user_unlocked(email)
    usage = rec["usage_count"]
    tier = rec["plan_tier"] if unlocked else "FREE"
    limit = rec["chat_limit"] if unlocked else FREE_CHAT_LIMIT

    if not unlocked and rec["plan_tier"] != "FREE":
        st.session_state.redirect_reason = f"구독 중인 {rec['plan_tier']} 플랜의 비밀번호 인증이 필요합니다. 비밀번호를 입력해 잠금을 해제해 주세요."
        go("premium")

    if tier == "FREE" and usage >= FREE_CHAT_LIMIT:
        st.session_state.redirect_reason = f"무료 상담 {FREE_CHAT_LIMIT}회를 모두 사용하셨습니다. 구독 플랜을 확인해 주세요."
        go("premium")

    if tier != "PRO" and usage >= limit:
        st.session_state.redirect_reason = f"현재 {tier} 플랜의 상담 한도({limit}회)를 모두 사용하셨습니다."
        go("premium")

    pillars = st.session_state.profile_pillars
    row = st.session_state.profile_row
    rem_display = "무제한" if tier == "PRO" else f"{max(0, limit - usage)}회 (사용 {usage}/{limit}회 · {tier})"
    st.caption(f"등록 사주: {pillars} · 오늘 남은 채팅 {rem_display}")

    fort = get_daily_fortune(row["day_stem"], row=row)
    st.info(f"오늘 · **{fort['theme']}** — {fort['desc']}")

    if not st.session_state.chat:
        st.session_state.chat = [{
            "role": "assistant",
            "text": f"안녕하세요! 사주 **{pillars}**를 가진 당신의 이야기를 들려주는 상담가입니다.\n\n오늘은 **{fort['theme']}**의 기운이 흐르는 날이네요. 어떤 고민이 있으신가요? 편하게 말씀해 주세요."
        }]

    for msg in st.session_state.chat:
        with st.chat_message(msg["role"]):
            st.markdown(msg["text"])

    fcols = st.columns(2)
    for i, q in enumerate(["결혼 시기", "재물·투자", "이직·승진", "올해 건강"]):
        if fcols[i % 2].button(q, key=f"cq_{i}", use_container_width=True):
            st.session_state["_chat_q"] = q

    q = st.session_state.pop("_chat_q", None) or st.chat_input("예: 요즘 너무 힘든데, 제 사주에 희망이 있을까요?")
    if q:
        if not check_user(email, "use"):
            st.session_state.redirect_reason = "상담 이용 한도를 모두 사용하여 플랜 페이지로 이동했습니다."
            go("premium")

        st.session_state.chat.append({"role": "user", "text": q})
        saju_context = f"사주팔자: {pillars}, 일간: {row['day_stem']}, 월지: {row['month_branch']}"
        with st.spinner("답변을 준비하고 계세요..."):
            reply, is_fallback = chat_like_human(q, saju_context, mode="chat", row=row)
        st.session_state.chat.append({"role": "assistant", "text": reply})
        st.rerun()


def _render_purchase_notice_card(notice_info):
    if not notice_info:
        return
    title = notice_info.get("title", "")
    price = notice_info.get("price", "")
    desc = notice_info.get("desc", "")
    item_type = notice_info.get("type", "플랜")

    card_html = (
        f"<div class='purchase-notice-card'>"
        f"<div style='font-size:11.5px; color:#f7dc9c; font-weight:700; margin-bottom:4px;'>💳 {item_type} 결제 및 구매 안내</div>"
        f"<div style='font-family:var(--font-serif); font-size:1.15rem; font-weight:800; color:#fff; margin-bottom:6px;'>{title} · {price}</div>"
        f"<div style='font-size:13px; color:#f3efe6; line-height:1.6;'>{desc}</div>"
        f"<div class='purchase-email-box'>📩 구매 의사 발송 메일: {PURCHASE_CONTACT_EMAIL}</div>"
        f"<div style='font-size:12px; color:#b5bfd3; line-height:1.55;'>"
        f"• 메일 제목에 <b>[{title}]</b> 구매 의사를 적어 <b>{PURCHASE_CONTACT_EMAIL}</b>으로 보내주시면 결제 및 이용 안내를 드립니다.<br/>"
        f"• 본문에 원하시는 플랜/전자책명과 회신받으실 연락처 또는 이메일을 함께 남겨주세요."
        f"</div></div>"
    )
    st.markdown(card_html, unsafe_allow_html=True)


def page_premium():
    nav_bar()

    if st.session_state.get("redirect_reason"):
        st.warning(st.session_state.redirect_reason)
        st.session_state.redirect_reason = None

    st.markdown("#### ✉️ 구독 회원 인증 · 잠금 해제 / 구독 해지")
    user_email_in = st.text_input(
        "구독 등록된 이메일 주소",
        value=st.session_state.get("email", ""),
        placeholder="예: customer@example.com",
        key="premium_user_email"
    )
    if user_email_in.strip().lower() != st.session_state.get("email", ""):
        st.session_state.email = user_email_in.strip().lower()
        check_admin(st.session_state.email)
        st.rerun()

    email = st.session_state.get("email", "")
    rec = get_user_record(email)
    unlocked = is_user_unlocked(email)
    usage = rec["usage_count"]
    limit = rec["chat_limit"]
    plan_label = rec["plan_tier"]

    if email:
        if rec["has_password"]:
            if unlocked:
                st.success(f"🔓 인증 완료된 계정입니다. ({email} · 등급: {plan_label})")
            else:
                st.warning(f"🔒 비밀번호 보호가 설정된 계정입니다. 등록된 비밀번호를 입력해 구독/전자책 잠금을 해제하세요.")
        else:
            st.info("💡 아직 고객 비밀번호가 설정되지 않았습니다. 아래에서 비밀번호를 등록하시면 구독 잠금 해제 및 구독 해지 시 본인 확인에 사용됩니다.")

        pw_col1, pw_col2 = st.columns([2, 1])
        cust_pw_in = pw_col1.text_input(
            "고객 비밀번호 입력",
            type="password",
            placeholder="비밀번호 입력 (4자 이상 권장)",
            key="premium_cust_pw"
        )
        with pw_col2:
            st.markdown("<div style='height:27px;'></div>", unsafe_allow_html=True)
            if rec["has_password"]:
                if st.button("🔓 잠금 해제 인증", type="primary", use_container_width=True, key="btn_unlock_pw"):
                    ok, msg = verify_user_password(email, cust_pw_in)
                    if ok:
                        mark_user_unlocked(email, True)
                        st.success(f"✅ {msg} 구독 및 전자책 잠금이 해제되었습니다.")
                        st.rerun()
                    else:
                        st.error(f"❌ {msg}")
            else:
                if st.button("🔐 비밀번호 등록", type="primary", use_container_width=True, key="btn_set_pw"):
                    if len((cust_pw_in or "").strip()) < 4:
                        st.error("비밀번호는 4자 이상으로 입력해주세요.")
                    else:
                        set_user_password(email, cust_pw_in)
                        mark_user_unlocked(email, True)
                        st.success("✅ 고객 비밀번호가 안전하게 등록되고 잠금이 해제되었습니다.")
                        st.rerun()

        if rec["has_password"] and unlocked:
            with st.expander("🔑 고객 비밀번호 변경"):
                old_pw_in = st.text_input("현재 비밀번호", type="password", key="chg_old_pw")
                new_pw_in = st.text_input("새 비밀번호 (4자 이상)", type="password", key="chg_new_pw")
                if st.button("비밀번호 변경 저장", use_container_width=True, key="btn_chg_pw"):
                    ok, msg = verify_user_password(email, old_pw_in)
                    if not ok:
                        st.error(msg)
                    elif len((new_pw_in or "").strip()) < 4:
                        st.error("새 비밀번호는 4자 이상으로 입력해주세요.")
                    else:
                        set_user_password(email, new_pw_in)
                        st.success("✅ 비밀번호가 새 비밀번호로 변경되었습니다.")

    st.markdown(f"### 🧭 플랜·구독 <span class='nawoon-badge'>{plan_label}</span>", unsafe_allow_html=True)

    limit_display = "무제한" if plan_label == "PRO" else f"{limit}"
    st.markdown(
        f"<div class='profile-banner'><div style='color: #f7dc9c; font-size: 1.1rem; font-weight: 700; margin-bottom: 6px;'>오늘 사용량 ({plan_label})</div>"
        f"<div style='color: #b5bfd3; font-size: 0.95rem;'>채팅 {usage}/{limit_display} · 데일리 {usage}/1 · 심층 0/0</div></div>",
        unsafe_allow_html=True
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("<div class='plan-card'><div class='plan-title'>FREE · 0원</div><div class='plan-desc'>데일리 1회<br/>채팅 3회<br/>사례 3건<br/>타임라인 5</div></div>", unsafe_allow_html=True)
        if st.button("이용 중" if plan_label == "FREE" else "FREE 전환", use_container_width=True, key="btn_free", disabled=(plan_label == "FREE")):
            if rec["has_password"] and not unlocked:
                st.warning("비밀번호 잠금 해제 후 또는 아래 [구독 해지하기]에서 비밀번호를 입력해 해지해 주세요.")
            else:
                set_user_subscription(email, "FREE")
                st.success("✅ FREE 등급으로 전환(구독 해지)되었습니다.")
                st.rerun()
    with c2:
        st.markdown("<div class='plan-card'><div class='plan-title'>PLUS · 월 9,900</div><div class='plan-desc'>데일리 무제한<br/>채팅 30회<br/>심층 5회<br/>사례 15건</div></div>", unsafe_allow_html=True)
        if st.button("Plus 신청", use_container_width=True, type="primary", key="btn_plus"):
            st.session_state.selected_plan_notice = {
                "type": "구독 플랜",
                "title": "PLUS 플랜",
                "price": "월 9,900원",
                "desc": "PLUS 플랜(채팅 30회/일, 데일리 무제한) 구독을 원하시면 아래 메일로 구매 의사를 보내주세요. 입금 확인 즉시 구독 락이 자동/관리자 승인 해제됩니다."
            }
            st.rerun()
    with c3:
        st.markdown("<div class='plan-card'><div class='plan-title'>PRO · 연 79,000</div><div class='plan-desc'>모든 기능 무제한<br/>전자책 전권 열람<br/>우선 업데이트</div></div>", unsafe_allow_html=True)
        if st.button("Pro 신청", use_container_width=True, type="primary", key="btn_pro"):
            st.session_state.selected_plan_notice = {
                "type": "구독 플랜",
                "title": "PRO 플랜",
                "price": "연 79,000원",
                "desc": "PRO 플랜(모든 기능 무제한 + 전자책 전권 열람) 구독을 원하시면 아래 메일로 구매 의사를 보내주세요. 입금 확인 즉시 구독 락이 해제됩니다."
            }
            st.rerun()

    if plan_label in ("PLUS", "PRO"):
        st.markdown(
            "<div class='saju-card'><div class='saju-title'><span>🛑 구독 해지 (비밀번호 본인 확인)</span><span style='font-size:11.5px;color:#fca5a5;'>즉시 FREE 등급 전환</span></div>"
            "<div style='font-size:12.5px; color:#b5bfd3; line-height:1.55; margin-bottom:8px;'>"
            "구독 신청 시 설정한 고객 비밀번호를 입력하시면 구매한 구독(<b>PLUS / PRO</b>)이 즉시 해제되어 <b>FREE</b> 등급으로 전환됩니다."
            "</div></div>",
            unsafe_allow_html=True
        )
        cancel_pw = st.text_input(
            "해지 확인용 고객 비밀번호",
            type="password",
            placeholder="구독 비밀번호를 입력하세요",
            key="cancel_sub_pw"
        )
        also_revoke_eb = st.checkbox("구매/부여된 전자책 열람 권한도 함께 해제", value=False, key="cancel_revoke_eb")
        if st.button("구독 해지하기 (비밀번호 확인 후 해제)", use_container_width=True, key="btn_cancel_subscription"):
            if not email:
                st.error("구독 등록된 이메일 주소를 먼저 입력해주세요.")
            else:
                ok, msg = cancel_user_subscription_with_password(email, cancel_pw, revoke_ebooks=also_revoke_eb)
                if ok:
                    st.session_state.selected_plan_notice = None
                    st.success(f"✅ {msg}")
                    st.rerun()
                else:
                    st.error(f"❌ {msg}")

    if st.session_state.get("selected_plan_notice"):
        _render_purchase_notice_card(st.session_state.selected_plan_notice)

    st.info(f"결제 및 구매 문의는 {PURCHASE_CONTACT_EMAIL} 로 구매 의사를 보내주시면 안내해 드립니다.")


def page_ebook():
    nav_bar()
    st.markdown("### 📖 나운명리 비전 전자책")
    st.caption("AI 상담의 지식베이스가 되는 실전 명리학 강의록 및 PDF 열람실")

    email = st.session_state.get("email", "")
    rec = get_user_record(email)
    if email and rec["has_password"] and not is_user_unlocked(email):
        st.warning(f"🔒 [{email}] 계정은 비밀번호 보호 중입니다. '플랜' 탭에서 고객 비밀번호를 입력해 잠금을 해제하시면 구매한 전자책 전페이지를 열람하실 수 있습니다.")

    st.markdown(
        f"<div class='saju-card'>"
        f"<div class='saju-title'><span>🛒 전자책 구매 안내</span><span class='nawoon-badge'>미구매 시 최대 3쪽</span></div>"
        f"<div style='font-size:13px; color:#f3efe6; line-height:1.65; margin-bottom:10px;'>"
        f"• <b>전자책.pdf</b> : <b>1,000원</b><br/>"
        f"• <b>전자책-1 (2026년말 2027년 타고난 사주팔자 내편으로 만드는 개운법)</b> : <b>5,000원</b><br/>"
        f"미구매 상태에서는 <b>최대 3페이지</b>까지만 열람됩니다. 전체 페이지 열람을 원하시면 <b>{PURCHASE_CONTACT_EMAIL}</b> 로 구매 의사를 보내주세요."
        f"</div></div>",
        unsafe_allow_html=True
    )

    eb1, eb2 = st.columns(2)
    if eb1.button("전자책 구매 (1,000원)", type="primary", use_container_width=True, key="buy_ebook_1"):
        st.session_state.selected_ebook_notice = {
            "type": "전자책 구매",
            "title": "전자책.pdf",
            "price": "1,000원",
            "desc": "전자책.pdf (1,000원) 구매를 원하시면 아래 메일로 구매 의사를 보내주세요."
        }
        st.rerun()

    if eb2.button("전자책-1 구매 (5,000원)", type="primary", use_container_width=True, key="buy_ebook_2"):
        st.session_state.selected_ebook_notice = {
            "type": "전자책 구매",
            "title": "전자책-1(2026년말 2027년 타고난 사주팔자 내편으로 만드는 개운법)",
            "price": "5,000원",
            "desc": "전자책-1(2026년말 2027년 타고난 사주팔자 내편으로 만드는 개운법) (5,000원) 구매를 원하시면 아래 메일로 구매 의사를 보내주세요."
        }
        st.rerun()

    if st.session_state.get("selected_ebook_notice"):
        _render_purchase_notice_card(st.session_state.selected_ebook_notice)

    existing_pdfs = [f for f in PDF_FILES if os.path.exists(f)]
    if existing_pdfs:
        selected_pdf = st.selectbox("열람할 전자책 선택", existing_pdfs)
        reader = PdfReader(selected_pdf)
        total_pages = len(reader.pages)
        purchased = is_ebook_purchased(email, selected_pdf)

        if purchased:
            max_viewable_page = total_pages
            status_badge = "전체 열람 가능 (구매/구독 확인됨)"
        else:
            max_viewable_page = min(3, total_pages)
            status_badge = f"미구매 미리보기 (최대 {max_viewable_page}쪽)"

        page_num = st.number_input(
            f"페이지 선택 (열람 가능: 1 ~ {max_viewable_page}페이지 / 전체 {total_pages}쪽)",
            min_value=1,
            max_value=max(1, max_viewable_page),
            value=1,
            key=f"ebook_page_{selected_pdf}"
        )

        safe_page_num = min(int(page_num), max_viewable_page)
        page_text = reader.pages[safe_page_num - 1].extract_text() or "해당 페이지에서 추출된 텍스트가 없습니다."
        st.markdown(
            f"<div class='saju-card'><div class='saju-title'><span>{selected_pdf}</span><span style='font-size:12px;color:#f7dc9c;'>{safe_page_num} / {total_pages} 쪽 · {status_badge}</span></div>"
            f"<div style='font-size:13.5px; line-height:1.8; color:#f3efe6; white-space:pre-wrap;'>{page_text}</div></div>",
            unsafe_allow_html=True
        )

        if not purchased and total_pages > 3:
            st.warning(f"🔒 미구매 상태에서는 최대 3페이지까지만 표시됩니다. 전체 {total_pages}쪽 열람을 원하시면 {PURCHASE_CONTACT_EMAIL} 로 구매 의사를 보내주세요.")
    else:
        chapters = [
            ("CHAPTER 01 · 陰陽五行", "천간과 지지의 생극제화 원리", "목·화·토·금·수 오행의 순환 구조와 내 사주에서 가장 필요한 용신(用神)을 찾는 실전 기준을 다룹니다."),
            ("CHAPTER 02 · 十星論", "십성(十星)으로 읽는 재능과 재물 그릇", "비겁·식상·재성·관성·인성의 균형을 통해 조직 생활과 사업 중 유리한 길을 판별하는 법을 정리했습니다."),
            ("CHAPTER 03 · 調候와 開運", "계절의 한난조습과 일상 개운법", "태어난 월지(月支)의 계절적 온도와 습도를 조절하여 운의 막힘을 뚫는 생활 습관과 방위 활용법입니다."),
            ("CHAPTER 04 · 大運과 歲運", "운이 들어올 때와 지킬 때의 처세술", "원국(차)과 대운(길)의 관계를 이해하고, 상승운에는 확장하며 조후가 흔들릴 때는 내실을 다지는 지혜입니다.")
        ]
        for ch_num, ch_title, ch_desc in chapters[:3]:
            st.markdown(
                f"<div class='saju-card'><div style='font-size:11px; font-weight:700; color:#e6c17a; margin-bottom:4px;'>{ch_num}</div>"
                f"<div style='font-family:var(--font-serif); font-size:16px; font-weight:700; color:#f7dc9c; margin-bottom:6px;'>{ch_title}</div>"
                f"<div style='font-size:13px; color:#b5bfd3; line-height:1.55;'>{ch_desc}</div></div>",
                unsafe_allow_html=True
            )


def page_admin():
    nav_bar()
    st.markdown("### 🛠️ 관리자 설정 · 구독 자동화 파이프라인")
    st.caption("Render 영구 동기화(subscribers.json ↔ GitHub API), Gmail 결제 메일 자동 파싱, 관리자 PIN 보안, 고객 락 해제 및 지식베이스를 통합 관리합니다.")

    st.markdown("#### 🔐 관리자 2단계 인증 (이메일 + PIN)")
    c_em, c_pin = st.columns([2, 1])
    email = c_em.text_input("관리자 이메일", value=st.session_state.get("email", ""), placeholder=PURCHASE_CONTACT_EMAIL, key="adm_email_in")
    pin_in = c_pin.text_input("관리자 PIN", type="password", placeholder="PIN 입력", key="adm_pin_in")

    if email:
        st.session_state.email = email.strip().lower()
        check_admin(st.session_state.email)

    if st.button("관리자 잠금 해제", type="primary", use_container_width=True, key="btn_adm_unlock"):
        if not st.session_state.get("is_admin"):
            st.error("등록된 관리자 이메일이 아닙니다.")
        elif not verify_admin_pin(pin_in):
            st.error("관리자 PIN 번호가 일치하지 않습니다.")
        else:
            st.session_state.admin_pin_verified = True
            st.success("✅ 관리자 이메일 및 PIN 인증이 완료되었습니다.")
            st.rerun()

    if not (st.session_state.get("is_admin") and st.session_state.get("admin_pin_verified")):
        st.warning(f"⚠️ 관리자 이메일({', '.join(get_admin_emails())})과 PIN 번호를 입력 후 [관리자 잠금 해제]를 눌러주세요.")
        st.stop()

    if st.session_state.get("last_github_sync_status"):
        st.info(st.session_state["last_github_sync_status"])

    # 1. GitHub subscribers.json 영구 동기화 파이프라인
    st.divider()
    st.markdown("#### 🔄 GitHub `subscribers.json` 영구 동기화 (Render 휘발성 방지)")
    gh1, gh2 = st.columns([2, 1])
    gh_repo_in = gh1.text_input("GitHub 저장소 (owner/repo)", value=st.session_state.get("github_repo", DEFAULT_GITHUB_REPO), key="cfg_gh_repo")
    gh_branch_in = gh2.text_input("브랜치", value=st.session_state.get("github_branch", DEFAULT_GITHUB_BRANCH), key="cfg_gh_branch")
    gh_token_in = st.text_input("GitHub Personal Access Token (repo 권한)", value=st.session_state.get("github_token", ""), type="password", key="cfg_gh_token")

    st.session_state.github_repo = gh_repo_in.strip()
    st.session_state.github_branch = gh_branch_in.strip() or DEFAULT_GITHUB_BRANCH
    st.session_state.github_token = gh_token_in.strip()

    s1, s2 = st.columns(2)
    if s1.button("⬆️ 현재 명부 GitHub에 즉시 푸시", use_container_width=True, key="btn_gh_push"):
        ok, msg = sync_sqlite_to_json(auto_push=True, commit_msg="chore: manual push subscribers.json from admin panel")
        if ok:
            st.success(f"✅ {msg}")
        else:
            st.warning(f"⚠️ {msg}")

    if s2.button("⬇️ GitHub에서 최신 명부 불러오기", use_container_width=True, key="btn_gh_pull"):
        ok, msg = pull_subscribers_from_github()
        if ok:
            st.success(f"✅ {msg}")
            st.rerun()
        else:
            st.error(f"❌ {msg}")

    # 2. Gmail 결제/구매 메일 자동 파싱 파이프라인
    st.divider()
    st.markdown("#### 📩 Gmail 결제·구매 메일 자동 파싱 & 승인")
    gm1, gm2 = st.columns([2, 1])
    gm_user_in = gm1.text_input("수신 Gmail 계정", value=PURCHASE_CONTACT_EMAIL, key="cfg_gm_user")
    gm_days_in = gm2.number_input("조회 기간(일)", min_value=1, max_value=60, value=7, key="cfg_gm_days")
    gm_pw_in = st.text_input("Gmail 앱 비밀번호 (16자리)", value=st.session_state.get("gmail_app_password", ""), type="password", key="cfg_gm_pw")
    st.session_state.gmail_app_password = gm_pw_in.strip()

    if st.button("🚀 Gmail 결제 메일 스캔 및 자동 구독/전자책 승인 실행", type="primary", use_container_width=True, key="btn_run_gmail_parser"):
        with st.spinner("Gmail 받은편지함에서 결제·구매 메일을 분석하고 있습니다..."):
            ok, msg, logs = poll_gmail_and_process_payments(gm_user_in, gm_pw_in, lookback_days=gm_days_in)
        if ok:
            st.success(f"✅ {msg}")
            for item in logs:
                st.markdown(
                    f"<div class='sub-row-card'><b>승인 완료:</b> {item['email']} → 등급 <b>{item['plan_tier']}</b> · 전자책 {item['ebooks'] or '없음'}<br/><span style='color:#b5bfd3;'>메일 제목: {item['subject']}</span></div>",
                    unsafe_allow_html=True
                )
        else:
            st.error(f"❌ {msg}")

    # 3. 수동 고객 구독/전자책 락 해제 및 해지 관리
    st.divider()
    st.markdown("#### 🔓 고객 구독/전자책 수동 락 해제 · 비밀번호 · 구독 해지")
    target_cust_email = st.text_input("고객 이메일 주소", placeholder="customer@example.com", key="admin_cust_email")
    target_tier = st.selectbox("부여할 구독 등급 (FREE 선택 시 구독 해지)", ["FREE", "PLUS", "PRO"], index=1, key="admin_cust_tier")
    cust_init_pw = st.text_input(
        "고객 전용 비밀번호 설정/변경 (비워두면 기존 비밀번호 유지)",
        type="password",
        placeholder="예: 1234 또는 고객에게 안내할 비밀번호",
        key="admin_cust_pw"
    )
    clear_cust_pw = st.checkbox("고객 비밀번호 초기화(삭제)", value=False, key="admin_clear_pw")
    unlock_eb1 = st.checkbox("전자책.pdf (1,000원) 전페이지 열람 허용", value=True, key="admin_eb1")
    unlock_eb2 = st.checkbox("전자책-1.pdf (5,000원) 전페이지 열람 허용", value=True, key="admin_eb2")
    reset_cnt = st.checkbox("오늘 채팅 사용 횟수 0으로 초기화", value=True, key="admin_reset_cnt")

    if st.button("고객 설정 적용 및 GitHub 자동 동기화", type="primary", use_container_width=True, key="btn_apply_cust"):
        if not target_cust_email.strip():
            st.error("대상 고객 이메일 주소를 입력해주세요.")
        else:
            norm_c = target_cust_email.strip().lower()
            _ensure_user_row(norm_c)
            eb_list = []
            if unlock_eb1:
                eb_list.append("전자책.pdf")
            if unlock_eb2:
                eb_list.append("전자책-1.pdf")
            set_user_subscription(norm_c, target_tier, unlock_ebooks=eb_list, clear_ebooks=(len(eb_list) == 0), auto_sync=False)

            if clear_cust_pw:
                set_user_password(norm_c, "", auto_sync=False)
            elif (cust_init_pw or "").strip():
                set_user_password(norm_c, cust_init_pw, auto_sync=False)

            if reset_cnt:
                conn = sqlite3.connect("nawoon_users.db")
                c = conn.cursor()
                c.execute("UPDATE users SET usage_count=0 WHERE email=?", (norm_c,))
                conn.commit()
                conn.close()

            gh_ok, gh_msg = sync_sqlite_to_json(auto_push=True, commit_msg=f"chore: admin updated {norm_c} -> {target_tier}")
            pw_status_msg = "비밀번호 초기화됨" if clear_cust_pw else ("비밀번호 설정됨" if (cust_init_pw or "").strip() else "기존 비밀번호 유지")
            st.success(f"✅ {norm_c} 계정에 [{target_tier}] 등급, 전자책 권한({', '.join(eb_list) if eb_list else '없음'}), {pw_status_msg}이 적용되었습니다. ({gh_msg})")

    # 4. 등록된 전체 구독자 명부 현황
    with st.expander("📋 등록된 구독자 및 전자책 구매자 명부 보기"):
        json_snapshot = load_subscribers_json()
        subs_dict = json_snapshot.get("subscribers", {})
        if not subs_dict:
            st.caption("아직 등록된 구독자 데이터가 없습니다.")
        else:
            for em, info in sorted(subs_dict.items()):
                eb_txt = ", ".join(info.get("purchased_ebooks", [])) or "없음"
                exp_txt = info.get("expires_at") or "-"
                st.markdown(
                    f"<div class='sub-row-card'><b>{em}</b> · <span class='nawoon-badge'>{info.get('plan_tier', 'FREE')}</span> · 사용 {info.get('usage_count', 0)}회<br/>"
                    f"전자책: <b>{eb_txt}</b> · 만료일: {exp_txt} · 출처: {info.get('payment_source', '-')}</div>",
                    unsafe_allow_html=True
                )

    # 5. 관리자 이메일 및 PIN 관리
    st.divider()
    st.markdown("#### 🛡️ 관리자 메일 및 PIN 설정")
    current_admins_str = ", ".join(get_admin_emails())
    new_admin_str = st.text_area(
        "관리자 이메일 목록 (쉼표 또는 줄바꿈으로 구분)",
        value=current_admins_str,
        height=70
    )
    if st.button("관리자 메일 설정 저장", use_container_width=True, key="btn_save_admin_emails"):
        updated = set_admin_emails(new_admin_str)
        check_admin(st.session_state.email)
        st.success(f"✅ 관리자 메일이 저장되었습니다: {', '.join(updated)}")
        st.rerun()

    new_pin_in = st.text_input("새 관리자 PIN 번호 (4자리 이상)", type="password", key="new_admin_pin_in")
    if st.button("관리자 PIN 변경", use_container_width=True, key="btn_change_admin_pin"):
        ok, msg = update_admin_pin(new_pin_in)
        if ok:
            st.success(f"✅ {msg}")
        else:
            st.error(f"❌ {msg}")

    # 6. API 및 지식베이스 설정
    st.divider()
    st.markdown("#### 🔑 Gemini API 및 지식베이스 설정")
    saved_key = st.session_state.get("api_key", "")
    api_key_input = st.text_input("Google Gemini API Key", value=saved_key, type="password", help="없으면 전자책 직접 참조 모드로 작동합니다.")
    if api_key_input:
        st.session_state.api_key = api_key_input

    uploaded_pdf = st.file_uploader("전자책 PDF 업로드 (파일 변경 시 자동 재학습)", type=["pdf"], accept_multiple_files=True)
    if uploaded_pdf:
        for i, pdf in enumerate(uploaded_pdf):
            target_name = "전자책.pdf" if i == 0 else "전자책-1.pdf"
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

routes = {
    "home": page_home,
    "daily": page_daily,
    "birth": page_birth,
    "result": page_result,
    "timeline": page_timeline,
    "chat": page_chat,
    "premium": page_premium,
    "ebook": page_ebook,
    "admin": page_admin
}
routes.get(st.session_state.page, page_home)()
