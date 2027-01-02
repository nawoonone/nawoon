import hashlib
import json
import math
import os
import random
import re
import shutil
import sqlite3
import smtplib
import ssl
import hmac
import base64
import urllib.request
import urllib.parse
import time as _epoch_time
import uuid
from email.message import EmailMessage
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
KST = ZoneInfo("Asia/Seoul")
def _now_kst():
    return datetime.now(KST)

from lunar_python import Solar, Lunar
from pypdf import PdfReader
import streamlit as st
import streamlit.components.v1 as components
import nawoon_lounge as _lounge
import nawoon_engine_5way as _eng5

try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except Exception:
    RecursiveCharacterTextSplitter = None

try:
    import chromadb
    from chromadb.utils import embedding_functions
    HAS_CHROMA = True
except Exception:
    chromadb = None
    embedding_functions = None
    HAS_CHROMA = False

try:
    from google import genai as genai_new
    HAS_GENAI_NEW = True
except Exception:
    genai_new = None
    HAS_GENAI_NEW = False

try:
    import google.generativeai as genai_legacy
    HAS_GENAI_LEGACY = True
except Exception:
    genai_legacy = None
    HAS_GENAI_LEGACY = False


# ==========================================
# [0] 앱 기본 상수 및 스타일 설정
# ==========================================
st.set_page_config(
    page_title="나운명리 | 29년 사주·명리 상담과 2027 운세",
    page_icon="☯",
    layout="centered",
    initial_sidebar_state="collapsed",
)

DB_FILE = "nawoon_users.db"
SUBSCRIBERS_FILE = "subscribers.json"
SAVED_SAJU_FILE = "nawoon_saved_saju.json"
SESSION_SAJU_FILE = "nawoon_saju_session.json"
PDF_FILES = ["전자책.pdf", "전자책-1.pdf"]

DEFAULT_ADMIN_EMAILS = ["kss01022654242@gmail.com", "admin@nawoon.com"]
# 관리자 2단계 비밀번호(6자리) — 평문 없이 PBKDF2 해시만 저장
ADMIN_PIN_SALT_B64 = "j49e7sBKPpVsuQR17ub0Ag=="
ADMIN_PIN_HASH_B64 = "bKjjxWFjFJ4tNng55Zu0rrMOpMvW/UElfan0yX7MVzw="
ADMIN_PIN_ITERATIONS = 200000
# 관리자 PIN 해시 레코드의 영구 저장소(가입 없는 무료 KV, MantleDB).
# namespace는 추측 불가능한 무작위 값으로 claim해 두었고, 읽기·쓰기에는
# X-Mantle-Key가 필요하다. 키는 공개 저장소 코드에 넣지 않고 Render 환경변수
# MANTLE_KEY로만 주입한다. 환경변수가 없으면 로컬 SQLite로 fallback한다.
ADMIN_PIN_KV_NAMESPACE = "nawoon-8407e46619a07742ad7b1e0d9f8cd00d"
ADMIN_PIN_KV_PATH = "admin/pin"
# 가입 완료 회원 레코드도 같은 MantleDB namespace에 영구 저장한다.
# 이메일 원문은 경로에 넣지 않고 SHA-256 해시 경로를 쓰며, 전체 목록 복원을
# 위해 인덱스(회원 이메일 목록)를 별도 키에 둔다. 접근에는 MANTLE_KEY가 필요하다.
MEMBER_KV_INDEX_PATH = "members/index"
PURCHASE_CONTACT_EMAIL = "kss01022654242@gmail.com"

FREE_CHAT_LIMIT = 3
PLUS_CHAT_LIMIT = 30
PRO_CHAT_LIMIT = 9999

VALID_TABS = {"home", "chat", "result", "daily", "birth", "timeline", "premium", "member", "ebook", "admin", "reserve", "pdf", "top7",
              "5way", "games", "theater", "diary", "tti2027", "coupang", "pro", "newsletter"}

# 방문자 분석: 페이지 이름과 유입 출처 분류 (개인정보·IP 원문은 저장하지 않는다)
PAGE_LABELS = {
    "home": "홈", "chat": "AI상담", "result": "명식", "birth": "명식 등록",
    "timeline": "대운 흐름", "daily": "오늘운세", "premium": "플랜", "member": "회원",
    "ebook": "전자책", "reserve": "상담예약", "pdf": "총운PDF", "admin": "관리자", "top7": "후반전 돈복 TOP7",
    "5way": "5대 통합 풀이", "games": "운세 놀이터", "theater": "유튜브 극장", "diary": "운명 일기",
    "tti2027": "띠별 2027 운세", "pro": "AI PRO 분석 엔진", "coupang": "실시간 최저가 제품", "newsletter": "주간 운세 뉴스레터",
}
SOURCE_ALIASES = {
    "instagram": "인스타그램", "insta": "인스타그램", "ig": "인스타그램",
    "threads": "스레드", "thread": "스레드",
    "tiktok": "틱톡", "youtube": "유튜브", "yt": "유튜브", "shorts": "유튜브",
    "facebook": "페이스북", "fb": "페이스북",
    "kakao": "카카오", "kakaotalk": "카카오", "kakaochannel": "카카오",
    "google": "구글", "blogspot": "구글 블로그", "googleblog": "구글 블로그",
    "naver": "네이버", "naverblog": "네이버 블로그", "expert": "네이버 엑스퍼트",
    "kmong": "크몽", "latpeed": "래피드", "upaper": "유페이퍼",
    "soomgo": "숨고", "direct": "직접 방문", "qr": "QR코드",
}

# 상담 예약 (입금 순 확정)
RESERVATION_PHONE = "010-3929-6465"
RESERVATION_TYPES = {
    "10분 집중상담 (12,000원)": {"price": 12000, "minutes": 10},
    "30분 기본상담 (30,000원)": {"price": 30000, "minutes": 30},
    "60분 심층상담 (50,000원)": {"price": 50000, "minutes": 60},
    "총운 PDF (20,000원)": {"price": 20000, "minutes": 60},
}
RESERVATION_STATUSES = ["입금대기", "입금확인", "예약확정", "완료", "취소"]
PDF_PRODUCT_NAME = "나운명리 총운 PDF"
PDF_PRICE = 20000
PDF_ORDER_STATUSES = ["입금대기", "입금확인", "발송완료", "취소"]
# 고객 안내용 공식 채널 (코드 내 기존 값 그대로 사용)
KAKAO_CHANNEL_URL = "https://pf.kakao.com/_wDjDX"
KAKAO_CHANNEL_ID = "nawoon"
# 확정된 입금 계좌 (모든 입금 안내 카드에 큰 글씨로 표시)
BANK_NAME = "카카오뱅크"
BANK_ACCOUNT_NUMBER = "3333-20-5619090"
BANK_ACCOUNT_HOLDER = "김순자"
# 상담 종류 드롭다운에는 상담 상품만 노출한다.
# RESERVATION_TYPES 사전은 기존 예약 조회·저장 호환을 위해 총운 PDF 항목까지 그대로 두고,
# 화면의 선택지 목록만 상담 상품으로 거른다.
RESERVATION_CONSULT_CHOICES = [k for k in RESERVATION_TYPES if not k.startswith("총운 PDF")]

# 회원 기준: 이메일·비밀번호 등록과 개인정보 수집·이용 필수 동의를 모두 마친 계정만 회원이다.
# 단순 이메일 조회, 구독 요청, 예약·주문 기록만으로는 회원으로 세지 않는다.
MEMBER_CONSENT_VERSION = "2026-12-23-v2"
TERMS_VERSION = "2026-12-23-v2"
SUBSCRIPTION_CONSENT_VERSION = "2026-12-23-v2"
# 법적 고지: 동의는 목적별로 분리한다. 필수 동의와 선택 마케팅 동의를 묶지 않으며,
# 체크박스는 기본 해제 상태로 두고 동의 시각·문안 버전을 함께 저장한다.
PRIVACY_NOTICE_MD = """**개인정보 처리 안내 (필수 동의 대상)**
- **수집 항목:** 이메일, 비밀번호(해시로만 저장), 이름·연락처(입력한 경우), 생년월일시로 산출한 명식 정보, 이용·구독·구매 기록
- **이용 목적:** 회원 식별·로그인, 명식 저장·불러오기, 오늘운세 개인화, 상담예약 할인·우선 확인, 전자책 맛보기, 유료 구독·구매 이행과 고객 문의 응대
- **보유·이용 기간:** 회원 탈퇴 또는 삭제 요청 시까지. 다만 관계 법령에서 보존을 요구하는 거래·계약 기록은 해당 기간 동안 분리 보관 후 파기합니다.
- **동의 거부 권리:** 필수 동의를 거부하면 회원가입과 회원 혜택은 이용할 수 없지만, 비회원 기본 이용은 가능합니다.
- **제3자 제공:** 법령상 의무가 있거나 별도 동의를 받은 경우를 제외하고 개인정보를 제3자에게 제공하지 않습니다. 서비스 운영에 필요한 처리 위탁이 생기면 수탁자와 업무 내용을 이 안내에 공개합니다.
- **권리 행사:** 열람·정정·삭제·처리정지·동의 철회·회원 탈퇴는 회원 페이지 또는 문의 이메일로 요청할 수 있습니다.
"""
TERMS_NOTICE_MD = """**이용약관 핵심 안내**
- 회원가입은 무료이며, PLUS·PRO는 회원가입과 별개인 유료 구독입니다.
- 유료 구독은 결제 또는 입금 확인 후 적용되며, 표시 가격은 부가세 포함, 자동 갱신되지 않습니다.
- 사주 해석은 경향과 구조를 읽는 참고 자료이며 특정 결과를 보장하지 않습니다.
- 이용자는 타인의 정보를 무단으로 입력하거나 계정을 양도·공유해서는 안 됩니다.
"""
MARKETING_NOTICE_MD = """**선택 마케팅 동의**
- 이메일과 문자(휴대폰)는 각각 따로 동의합니다. 동의한 채널로만 상담·전자책·이벤트·혜택 안내를 보냅니다.
- 동의하지 않아도 회원가입·회원 혜택·유료 구독 이용에 불이익이 없습니다.
- 동의는 회원 페이지에서 채널별로 언제든 철회할 수 있고, 철회 후에는 해당 채널 마케팅 대상에서 제외됩니다.
- 광고성 안내에는 발신자와 수신 거부 방법을 표시합니다.
"""
MEMBER_CONSULT_DISCOUNT_RATE = 0.10  # 가입 완료 회원 상담예약 10% 할인
MEMBER_EBOOK_PREVIEW_PAGES = 10      # 미구매 회원 전자책 맛보기 최대 10쪽

st.markdown(
    """<style>
  :root {
    --bg-deep: #070d1c;
    --bg-card: rgba(14, 24, 48, 0.92);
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

  html, body, .stApp, div[data-testid="stAppViewContainer"], div[data-testid="stMain"] {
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
    padding: 0.9rem 1rem 11rem 1rem !important;
  }

  .nawoon-topbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 6px 2px 12px;
    border-bottom: 1px solid var(--border-gold);
    margin-bottom: 14px;
    gap: 8px;
  }
  .nawoon-brand {
    font-family: var(--font-serif);
    font-size: 16px;
    font-weight: 700;
    color: var(--gold-bright);
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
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
    white-space: nowrap;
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

  /* Primary 버튼 스타일 (신·구 버전 버튼 셀렉터 모두 대응) */
  div[data-testid="stHorizontalBlock"] { gap: 8px; }
  .stButton > button[kind="primary"],
  div[data-testid="stButton"] > button[kind="primary"],
  div[data-testid="stFormSubmitButton"] > button[kind="primary"],
  button[data-testid="baseButton-primary"],
  button[data-testid="stBaseButton-primary"],
  button[kind="primary"] {
    background: linear-gradient(180deg, #822620 0%, #5c1814 100%) !important;
    background-color: #6d1d18 !important;
    color: #f7dc9c !important;
    -webkit-text-fill-color: #f7dc9c !important;
    border: 1.5px solid #e6c17a !important;
    border-radius: 11px !important;
    font-family: var(--font-serif) !important;
    font-size: 15px !important;
    font-weight: 700 !important;
    min-height: 46px !important;
    opacity: 1 !important;
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.55), inset 0 0 0 1.5px rgba(230, 193, 122, 0.22) !important;
    transition: all 0.2s ease !important;
  }
  .stButton > button[kind="primary"] *,
  div[data-testid="stButton"] > button[kind="primary"] *,
  div[data-testid="stFormSubmitButton"] > button[kind="primary"] *,
  button[data-testid="baseButton-primary"] *,
  button[data-testid="stBaseButton-primary"] *,
  button[kind="primary"] * {
    color: #f7dc9c !important;
    -webkit-text-fill-color: #f7dc9c !important;
    opacity: 1 !important;
  }
  .stButton > button[kind="primary"]:hover,
  div[data-testid="stButton"] > button[kind="primary"]:hover,
  div[data-testid="stFormSubmitButton"] > button[kind="primary"]:hover,
  button[data-testid="baseButton-primary"]:hover,
  button[data-testid="stBaseButton-primary"]:hover,
  button[kind="primary"]:hover {
    background: linear-gradient(180deg, #962c25 0%, #6d1d18 100%) !important;
    background-color: #822620 !important;
    border-color: #f7dc9c !important;
    color: #fff3d1 !important;
    -webkit-text-fill-color: #fff3d1 !important;
    transform: translateY(-1px);
  }

  /* Secondary 및 일반 버튼 스타일 - 흰색 배경 완전 차단 및 선명한 골드 텍스트 */
  .stButton > button,
  .stButton > button[kind="secondary"],
  div[data-testid="stButton"] > button,
  div[data-testid="stButton"] > button[kind="secondary"],
  div[data-testid="stFormSubmitButton"] > button,
  button[data-testid="baseButton-secondary"],
  button[data-testid="stBaseButton-secondary"],
  button[kind="secondary"] {
    background: linear-gradient(180deg, #132242 0%, #0b1428 100%) !important;
    background-color: #101d38 !important;
    color: #f7dc9c !important;
    -webkit-text-fill-color: #f7dc9c !important;
    border: 1px solid rgba(230, 193, 122, 0.55) !important;
    border-radius: 10px !important;
    font-family: var(--font-sans) !important;
    font-size: 13px !important;
    font-weight: 700 !important;
    min-height: 44px !important;
    opacity: 1 !important;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.35) !important;
    transition: all 0.2s ease !important;
  }
  .stButton > button *,
  .stButton > button[kind="secondary"] *,
  div[data-testid="stButton"] > button *,
  div[data-testid="stButton"] > button[kind="secondary"] *,
  div[data-testid="stFormSubmitButton"] > button *,
  button[data-testid="baseButton-secondary"] *,
  button[data-testid="stBaseButton-secondary"] *,
  button[kind="secondary"] * {
    color: #f7dc9c !important;
    -webkit-text-fill-color: #f7dc9c !important;
    opacity: 1 !important;
  }
  .stButton > button:hover,
  .stButton > button[kind="secondary"]:hover,
  div[data-testid="stButton"] > button:hover,
  div[data-testid="stButton"] > button[kind="secondary"]:hover,
  div[data-testid="stFormSubmitButton"] > button:hover,
  button[data-testid="baseButton-secondary"]:hover,
  button[data-testid="stBaseButton-secondary"]:hover,
  button[kind="secondary"]:hover {
    border-color: #f7dc9c !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    background: linear-gradient(180deg, #1c3261 0%, #112040 100%) !important;
    background-color: #182b52 !important;
  }
  .stButton > button:hover *,
  .stButton > button[kind="secondary"]:hover *,
  div[data-testid="stButton"] > button:hover *,
  div[data-testid="stButton"] > button[kind="secondary"]:hover *,
  div[data-testid="stFormSubmitButton"] > button:hover *,
  button[data-testid="baseButton-secondary"]:hover *,
  button[data-testid="stBaseButton-secondary"]:hover *,
  button[kind="secondary"]:hover * {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
  }
  .stButton > button:disabled,
  div[data-testid="stButton"] > button:disabled,
  button[data-testid="baseButton-secondary"]:disabled,
  button[data-testid="stBaseButton-secondary"]:disabled {
    background: #0a1224 !important;
    background-color: #0a1224 !important;
    color: #a8b6d1 !important;
    -webkit-text-fill-color: #a8b6d1 !important;
    border-color: rgba(230, 193, 122, 0.25) !important;
    opacity: 0.85 !important;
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
    gap: 8px;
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
    gap: 8px;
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
    font-size: 1.6rem;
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
    flex-wrap: wrap;
    gap: 10px;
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
  .lucky-val { font-family: var(--font-serif); font-size: 13px; font-weight: 700; color: var(--gold-bright); }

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
  .ohaeng-pct { width: 64px; text-align: right; font-size: 11.5px; color: var(--text-sub); }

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
    padding: 28px 22px;
    border-radius: 8px;
    border: 1.5px solid #c9b38c;
    box-shadow: 0 20px 50px rgba(0,0,0,0.65), inset 0 0 20px rgba(0,0,0,0.03);
    font-family: 'Noto Serif KR', 'Batang', serif;
    line-height: 2.05;
    letter-spacing: -0.02em;
    font-size: 1.0rem;
    margin-top: 14px;
  }
  .ganmyeongji-title {
    text-align: center;
    font-size: 1.6rem;
    font-weight: 900;
    color: #3e2723;
    letter-spacing: 0.25em;
    border-bottom: 2px solid #d4c4a8;
    padding-bottom: 12px;
    margin-bottom: 22px;
  }
  .ganmyeongji-section-title {
    font-size: 1.15rem;
    font-weight: 700;
    color: #5d4037;
    margin-top: 22px;
    margin-bottom: 8px;
    border-left: 4px solid #8d6e63;
    padding-left: 10px;
    letter-spacing: 0.04em;
  }
  .ganmyeongji-text {
    text-indent: 1.1em;
    margin-bottom: 12px;
    text-align: justify;
    word-break: keep-all;
    color: #2c2c2c;
  }
  .ganmyeongji-footer {
    text-align: center;
    margin-top: 28px;
    font-size: 0.86rem;
    color: #8d6e63;
    border-top: 1px dashed #d4c4a8;
    padding-top: 12px;
    letter-spacing: 0.06em;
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
  html, body, #root, .stApp, div[data-testid="stAppViewContainer"], div[data-testid="stMain"],
  section.main, section[data-testid="stBottom"], div[data-testid="stBottom"],
  div[data-testid="stBottomBlockContainer"],
  div:has(> div[data-testid="stChatInput"]) {
    background: #070d1c !important;
    background-color: #070d1c !important;
    box-shadow: none !important;
  }
  :root {
    --background-color: #070d1c !important;
    --secondary-background-color: #070d1c !important;
  }
  [data-testid="stBottom"], [data-testid="stBottom"] > div,
  [class*="stBottom"], body *:has(> [data-testid="stBottomBlockContainer"]) {
    background: #070d1c !important;
    background-color: #070d1c !important;
  }
  body::after {
    content: "";
    position: fixed;
    left: 0;
    right: 0;
    bottom: 0;
    height: calc(92px + env(safe-area-inset-bottom, 0px));
    background: #070d1c;
    z-index: 0;
    pointer-events: none;
  }
  div[data-testid="stChatInput"], .nawoon-bottom-nav { z-index: 9999 !important; }
  div[data-testid="stForm"] {
    background: var(--bg-card-solid) !important;
    border: 1px solid var(--border-gold) !important;
    border-radius: 14px !important;
    padding: 18px 16px !important;
  }
  div[data-testid="stDateInput"] input, div[data-testid="stNumberInput"] input,
  div[data-testid="stTextInput"] input, div[data-testid="stTextArea"] textarea,
  div[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
    background-color: #101a30 !important;
    color: var(--text-main) !important;
    border: 1px solid var(--border-gold) !important;
    border-radius: 10px !important;
  }
  div[data-testid="stNumberInput"] button {
    background-color: #101a30 !important;
    color: var(--gold-bright) !important;
  }
  div[data-testid="stDateInput"] div[data-baseweb="input"],
  div[data-testid="stDateInput"] div[data-baseweb="base-input"],
  div[data-testid="stTextInput"] div[data-baseweb="input"],
  div[data-testid="stNumberInput"] div[data-baseweb="input"] {
    background-color: #101a30 !important;
  }
  div[data-testid="stDateInput"] svg { fill: var(--gold-bright) !important; }
  :root { color-scheme: dark !important; }
  div[data-testid="stDateInput"] > div {
    background-color: #101a30 !important;
    border: 1px solid var(--border-gold) !important;
    border-radius: 10px !important;
  }
  div[data-testid="stDateInput"] * { background-color: transparent !important; }
  div[data-testid="stDateInput"] > div * {
    color: #ffffff !important;
    opacity: 1 !important;
  }
  div[data-testid="stDateInput"] input {
    color: #f5ecd7 !important;
    -webkit-text-fill-color: #ffffff !important;
    color: #ffffff !important;
    opacity: 1 !important;
    font-weight: 700 !important;
  }
  div[data-testid="stChatInput"] {
    background-color: transparent !important;
    bottom: calc(78px + env(safe-area-inset-bottom, 0px)) !important;
    width: calc(100% - 2rem) !important;
    max-width: 488px !important;
    margin-left: auto !important;
    margin-right: auto !important;
  }
  div[data-testid="stChatInput"] > div {
    background-color: #101a30 !important;
    border: 1px solid var(--border-gold) !important;
    border-radius: 14px !important;
  }
  div[data-testid="stChatInput"] textarea {
    background-color: transparent !important;
    color: var(--text-main) !important;
  }
  div[data-testid="stChatInput"] textarea::placeholder { color: var(--text-muted) !important; }

  .stRadio label, .stDateInput label, .stTimeInput label, .stNumberInput label, .stSelectbox label, .stTextInput label, .stTextArea label, .stCheckbox label {
    color: var(--gold-primary) !important;
    font-weight: 600 !important;
  }
  /* 2026-12-20 전 화면 점검 수정: 선택칸·시간 입력칸·안내 상자 다크 통일 */
  div[data-testid="stSelectbox"] div[data-baseweb="select"],
  div[data-testid="stSelectbox"] div[data-baseweb="select"] > div,
  div[data-testid="stSelectbox"] div[data-baseweb="select"] > div > div {
    background-color: #101a30 !important;
    color: var(--text-main) !important;
  }
  div[data-testid="stSelectbox"] input {
    background-color: transparent !important;
    color: var(--text-main) !important;
    -webkit-text-fill-color: var(--text-main) !important;
  }
  div[data-testid="stSelectbox"] svg { fill: var(--gold-bright) !important; }
  div[data-testid="stSelectbox"] > div {
    background-color: #101a30 !important;
    border: 1px solid var(--border-gold) !important;
    border-radius: 10px !important;
  }
  div[data-testid="stSelectbox"] > div * {
    background-color: transparent !important;
    color: #ffffff !important;
    opacity: 1 !important;
  }
  div[data-baseweb="popover"] ul, div[data-baseweb="menu"], ul[data-baseweb="menu"] {
    background-color: #101a30 !important;
    color: var(--text-main) !important;
  }
  [role="listbox"], ul[role="listbox"], div[data-baseweb="menu"] {
    background-color: #101a30 !important;
    border: 1px solid var(--border-gold) !important;
    border-radius: 10px !important;
  }
  [role="listbox"] *, [role="option"], div[data-baseweb="menu"] * {
    background-color: transparent !important;
    color: #ffffff !important;
    opacity: 1 !important;
  }
  [role="option"]:hover { background-color: rgba(230, 193, 122, 0.18) !important; }
  div[data-baseweb="popover"] {
    background-color: #101a30 !important;
    border: 1px solid var(--border-gold) !important;
    border-radius: 10px !important;
  }
  div[data-baseweb="popover"] * {
    background-color: transparent !important;
    color: #ffffff !important;
    opacity: 1 !important;
  }
  div[data-baseweb="popover"] li:hover, ul[data-baseweb="menu"] li:hover {
    background-color: rgba(230, 193, 122, 0.18) !important;
  }
  div[data-baseweb="popover"] li, ul[data-baseweb="menu"] li {
    background-color: #101a30 !important;
    color: var(--text-main) !important;
  }
  div[data-testid="stTimeInput"] > div {
    background-color: #101a30 !important;
    border: 1px solid var(--border-gold) !important;
    border-radius: 10px !important;
  }
  div[data-testid="stTimeInput"] * { background-color: transparent !important; }
  div[data-testid="stTimeInput"] > div * {
    color: #ffffff !important;
    opacity: 1 !important;
  }
  div[data-testid="stTimeInput"] input {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    opacity: 1 !important;
    font-weight: 700 !important;
  }
  div[data-testid="stTimeInput"] svg { fill: var(--gold-bright) !important; }
  div[data-testid="stAlert"], div[data-testid="stAlert"] > div {
    background-color: rgba(230, 193, 122, 0.10) !important;
    border: 1px solid var(--border-gold) !important;
    border-radius: 12px !important;
    color: var(--text-main) !important;
  }
  div[data-testid="stAlert"] p, div[data-testid="stAlert"] span,
  div[data-testid="stAlert"] div[data-testid="stMarkdownContainer"] * {
    color: var(--text-main) !important;
  }
  div[data-testid="stTextInput"] input::placeholder,
  div[data-testid="stTextArea"] textarea::placeholder,
  div[data-testid="stNumberInput"] input::placeholder {
    color: #b8c2d9 !important;
    -webkit-text-fill-color: #b8c2d9 !important;
    opacity: 1 !important;
  }
  .plan-card{min-height:132px;overflow:hidden}
  .plan-title{white-space:normal!important;word-break:keep-all;overflow-wrap:anywhere;line-height:1.35;font-size:clamp(.92rem,3.6vw,1.08rem)!important}
  .plan-desc{word-break:keep-all}

  .nawoon-bottom-nav {
    position: fixed;
    bottom: 0;
    left: 50%;
    transform: translateX(-50%);
    width: 100%;
    max-width: 520px;
    min-height: 76px;
    background: rgba(7, 13, 28, 0.98);
    backdrop-filter: blur(16px);
    border-top: 1px solid var(--border-gold-strong);
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    z-index: 9999;
    padding: 8px 4px calc(10px + env(safe-area-inset-bottom, 0px));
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
    width: 25px;
    height: 25px;
    stroke: currentColor;
    fill: none;
    stroke-width: 1.75;
  }
  .nawoon-nav-link span {
    font-family: var(--font-serif);
    font-size: 14px;
    font-weight: 600;
    white-space: nowrap;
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

  /* === 2026-12-23 다이나믹·아름다움 전면 개선 === */
  @keyframes auroraMove{0%{background-position:0% 50%}50%{background-position:100% 50%}100%{background-position:0% 50%}}
  @keyframes fadeUp{from{opacity:0;transform:translateY(18px)}to{opacity:1;transform:none}}
  @keyframes shimmer{0%{background-position:-200% center}100%{background-position:200% center}}
  @keyframes floaty{0%,100%{transform:translateY(0)}50%{transform:translateY(-8px)}}
  @keyframes pulseRing{0%{box-shadow:0 0 0 0 rgba(247,220,156,.45)}70%{box-shadow:0 0 0 14px rgba(247,220,156,0)}100%{box-shadow:0 0 0 0 rgba(247,220,156,0)}}
  .stApp{background:linear-gradient(125deg,#070d1c,#12245e,#3b115e,#063b4d,#4d1030,#070d1c)!important;background-size:320% 320%!important;animation:auroraMove 20s ease infinite}
  /* transform 애니메이션을 전체 자식에 걸면 fixed 하단바가 겹치므로 히어로에만 적용 */
  .home-hero-frame{animation:fadeUp .7s ease both;position:relative;border:2px solid transparent!important;background:linear-gradient(#0d1730,#0d1730) padding-box,conic-gradient(from var(--a,0deg),#ff4d6d,#ffb703,#06d6a0,#118ab2,#9d4edd,#ff4d6d) border-box!important;box-shadow:0 0 34px rgba(157,78,221,.45),0 18px 42px rgba(0,0,0,.55)!important}
  @property --a{syntax:'<angle>';initial-value:0deg;inherits:false}
  @keyframes spinBorder{to{--a:360deg}}
  .home-hero-frame{animation:fadeUp .7s ease both,spinBorder 7s linear infinite}
  .block-container{padding-bottom:calc(210px + env(safe-area-inset-bottom,0px))!important}
  .nawoon-bottom-nav{background:linear-gradient(90deg,rgba(59,17,94,.97),rgba(7,13,28,.98),rgba(6,59,77,.97))!important}
  .saju-card{border-top:3px solid #ff4d6d!important}
  .plan-card{border-top:3px solid #06d6a0!important}
  .stButton>button{background:linear-gradient(90deg,#7b1020,#c9184a,#ff7b00)!important;color:#fff7d6!important;border:1px solid #ffd166!important}
  .hero-headline{background:linear-gradient(90deg,#f7ead0,#f7dc9c,#fff,#e6c17a,#f7ead0);background-size:200% auto;-webkit-background-clip:text;background-clip:text;color:transparent!important;animation:shimmer 5s linear infinite}
  .celestial-wheel-wrap{animation:floaty 6s ease-in-out infinite}
  .royal-seal{animation:pulseRing 3s ease-out infinite}
  .home-hero-frame,.saju-card,.plan-card{transition:transform .35s ease,box-shadow .35s ease}
  .home-hero-frame:hover,.saju-card:hover,.plan-card:hover{transform:translateY(-3px);box-shadow:0 18px 42px rgba(0,0,0,.55),0 0 24px rgba(230,193,122,.22)}
  .stButton>button{transition:transform .2s ease,box-shadow .2s ease!important}
  .stButton>button:hover{transform:translateY(-2px) scale(1.02);box-shadow:0 10px 24px rgba(0,0,0,.45),0 0 16px rgba(230,193,122,.35)!important}
  .stButton>button:active{transform:scale(.97)}

  /* === 2026-12-26 상단 전광판 · 하단 고정 CTA === */
  .nawoon-top-ticker{
    display:block;position:relative;overflow:hidden;margin:6px 0 8px;padding:9px 0;
    border-radius:12px;border:1px solid rgba(247,220,156,.72);
    background:linear-gradient(90deg,#0b1530,#14224a 46%,#3b1428);
    color:#ffe9b8 !important;text-decoration:none !important;
    box-shadow:0 4px 16px rgba(0,0,0,.35);
  }
  .nawoon-top-ticker:focus-visible{outline:3px solid #f4d998;outline-offset:2px}
  .nawoon-ticker-track{
    display:inline-block;white-space:nowrap;padding-left:100%;
    font-weight:900;font-size:16px;line-height:1.45;letter-spacing:-.01em;
    animation:nawoonSiteTicker 22s linear infinite;
  }
  .nawoon-ticker-track b{color:#ffd166}
  .nawoon-ticker-track span{margin:0 22px}
  @keyframes nawoonSiteTicker{0%{transform:translateX(0)}100%{transform:translateX(-100%)}}
  @media (prefers-reduced-motion:reduce){
    .nawoon-ticker-track{animation:none;padding-left:10px;white-space:normal;display:block}
    .nawoon-ticker-track span{margin:0 6px}
  }
  .nawoon-sticky-cta{
    position:fixed;left:50%;transform:translateX(-50%);
    bottom:calc(84px + env(safe-area-inset-bottom,0px));
    width:calc(100% - 16px);max-width:504px;z-index:9998;
    display:flex;align-items:center;gap:8px;min-height:62px;
    padding:8px 48px 8px 12px;border-radius:16px;
    background:linear-gradient(90deg,#0d1e42,#182f5c 55%,#3a1428);
    border:1.5px solid rgba(247,220,156,.9);
    box-shadow:0 10px 28px rgba(0,0,0,.55),0 0 18px rgba(230,193,122,.22);
    color:#fff8e8;
  }
  .nawoon-sticky-cta-copy{flex:1 1 auto;min-width:0;line-height:1.3}
  .nawoon-sticky-cta-copy small{display:block;color:#ffd166;font-size:12.5px;font-weight:800}
  .nawoon-sticky-cta-copy strong{display:block;color:#fff;font-size:15.5px;font-weight:900;word-break:keep-all}
  .nawoon-sticky-cta-main{
    flex:0 0 auto;display:inline-flex;align-items:center;justify-content:center;
    min-height:46px;padding:0 13px;border-radius:12px;text-decoration:none !important;
    background:linear-gradient(180deg,#f8e0a6,#e3bd6a);color:#1a2338 !important;
    font-size:15.5px;font-weight:900;white-space:nowrap;border:1px solid #fbe9bd;
  }
  .st-key-nawoon_cta_close{
    position:fixed !important;z-index:10000 !important;
    right:max(10px,calc((100vw - 504px)/2 + 8px)) !important;
    bottom:calc(92px + env(safe-area-inset-bottom,0px)) !important;
    width:42px !important;margin:0 !important;padding:0 !important;
  }
  .st-key-nawoon_cta_close button{
    width:42px !important;height:42px !important;min-height:42px !important;padding:0 !important;
    border-radius:999px !important;background:rgba(7,13,28,.92) !important;
    color:#ffe9b8 !important;border:1.5px solid rgba(247,220,156,.8) !important;
    font-size:18px !important;font-weight:900 !important;line-height:1 !important;
  }
  @media (max-width:359px){
    .nawoon-sticky-cta-copy small{display:none}
    .nawoon-sticky-cta-copy strong{font-size:14px}
    .nawoon-sticky-cta-main{padding:0 10px;font-size:14px}
  }

  /* === 2026-12-24 55세 이상 가독성 · 입금 안내 카드 · 공통 푸터 === */
  /* 주요 버튼을 더 크게 (기존 다크네이비/금빛·붉은 강조 색은 그대로 둠) */
  .stButton>button, div[data-testid="stButton"]>button, div[data-testid="stFormSubmitButton"]>button {
    min-height: 52px !important;
    font-size: 15.5px !important;
    padding: 12px 14px !important;
  }
  .stButton>button[kind="primary"], div[data-testid="stButton"]>button[kind="primary"],
  div[data-testid="stFormSubmitButton"]>button[kind="primary"],
  button[data-testid="baseButton-primary"], button[data-testid="stBaseButton-primary"],
  button[kind="primary"] {
    min-height: 56px !important;
    font-size: 17px !important;
    padding: 14px 16px !important;
  }
  /* 카드·안내 상자 안의 작은 인라인 글씨(11~14px)를 읽기 편한 크기로 */
  div[style*="font-size:11.5px"], div[style*="font-size: 11.5px"],
  div[style*="font-size:12px"], div[style*="font-size: 12px"],
  div[style*="font-size:12.5px"], div[style*="font-size: 12.5px"],
  div[style*="font-size:12.8px"], div[style*="font-size: 12.8px"],
  div[style*="font-size:13px"], div[style*="font-size: 13px"],
  div[style*="font-size:13.5px"], div[style*="font-size: 13.5px"],
  div[style*="font-size:14px"], div[style*="font-size: 14px"] {
    font-size: 15.5px !important;
    line-height: 1.7 !important;
  }
  .hero-date { font-size: 13.5px !important; }
  .hero-desc { font-size: 16px !important; line-height: 1.75 !important; }
  .bio-stat-label { font-size: 13px !important; }
  .bio-stat-val { font-size: 17px !important; }
  .bio-stat-state { font-size: 12.5px !important; }
  .bio-legend { font-size: 12.5px !important; }
  .lucky-label { font-size: 13px !important; }
  .lucky-val { font-size: 16px !important; }
  .guideline-head { font-size: 15.5px !important; }
  .guideline-body { font-size: 15px !important; line-height: 1.7 !important; }
  .time-slot-period { font-size: 13.5px !important; }
  .time-slot-desc { font-size: 13.5px !important; line-height: 1.5 !important; }
  .plan-desc { font-size: 14.5px !important; line-height: 1.6 !important; }
  .dayun-item-row { font-size: 14.5px !important; }
  .purchase-email-box { font-size: 15.5px !important; }
  .profile-banner p { font-size: 15px !important; line-height: 1.7 !important; }
  div[data-testid="stCaptionContainer"] { font-size: 14.5px !important; line-height: 1.6 !important; }
  div[data-testid="stAlert"] p { font-size: 15.5px !important; line-height: 1.7 !important; }
  .stRadio label, .stDateInput label, .stTimeInput label, .stNumberInput label,
  .stSelectbox label, .stTextInput label, .stTextArea label, .stCheckbox label {
    font-size: 15.5px !important;
  }
  /* 입금·결제 안내 카드 (큰 카톡/문자 버튼 58px) */
  .pay-guide-card {
    background: linear-gradient(145deg, rgba(126, 39, 34, 0.42), rgba(14, 24, 48, 0.96));
    border: 1.5px solid var(--gold-bright);
    border-radius: 16px;
    padding: 18px 16px;
    margin: 12px 0 16px;
    box-shadow: 0 10px 26px rgba(0, 0, 0, 0.45);
    color: var(--text-main);
  }
  .pay-guide-title {
    font-family: var(--font-serif);
    font-size: 19px;
    font-weight: 800;
    color: var(--gold-bright);
    text-align: center;
    margin-bottom: 8px;
  }
  .pay-guide-note {
    font-size: 16px;
    font-weight: 700;
    color: #ffe9b8;
    text-align: center;
    margin-bottom: 8px;
    word-break: keep-all;
  }
  .pay-guide-body {
    font-size: 16px;
    line-height: 1.75;
    color: var(--text-main);
    text-align: center;
    word-break: keep-all;
    margin-bottom: 14px;
  }
  .pay-guide-body b { color: var(--gold-bright); }
  /* 큰 글씨 입금 계좌 박스 (아이보리 바탕 · 딥네이비 글씨 · 금빛 테두리) */
  .pay-account-box {
    background: linear-gradient(180deg, #fffaf0 0%, #f7ead0 100%);
    border: 3px solid var(--gold-primary);
    border-radius: 16px;
    padding: 14px 12px 12px;
    margin: 10px 0 12px;
    text-align: center;
    color: #14213d;
    box-shadow: 0 8px 22px rgba(0, 0, 0, 0.4);
    user-select: text;
    -webkit-user-select: text;
  }
  .pay-account-label {
    display: inline-block;
    background: #14213d;
    color: var(--gold-bright);
    font-size: 15px;
    font-weight: 800;
    padding: 4px 12px;
    border-radius: 999px;
    margin-bottom: 8px;
  }
  .pay-account-bank {
    font-size: 22px;
    font-weight: 800;
    letter-spacing: 0.02em;
    margin-bottom: 2px;
  }
  .pay-account-number {
    font-size: clamp(27px, 8.5vw, 34px);
    font-weight: 900;
    letter-spacing: 0.02em;
    line-height: 1.3;
    white-space: nowrap;
    color: #0b1c36;
    margin: 2px 0 4px;
    user-select: text;
    -webkit-user-select: text;
    -webkit-touch-callout: default;
  }
  .pay-account-holder {
    font-size: 21px;
    font-weight: 700;
  }
  .pay-account-holder b { font-weight: 900; }
  .pay-account-hint {
    margin-top: 4px;
    font-size: 14.5px;
    color: #4a5874;
    line-height: 1.5;
  }
  .pay-guide-after {
    font-size: 17px;
    font-weight: 700;
    line-height: 1.65;
    color: #fff6df;
    text-align: center;
    word-break: keep-all;
    margin-bottom: 14px;
  }
  .pay-guide-after b { color: var(--gold-bright); }
  .pay-btn-row { display: flex; flex-direction: column; gap: 10px; }
  .pay-btn {
    display: flex;
    align-items: center;
    justify-content: center;
    min-height: 58px;
    border-radius: 12px;
    font-size: 17px;
    font-weight: 800;
    text-decoration: none !important;
    text-align: center;
    padding: 10px 14px;
    box-sizing: border-box;
    word-break: keep-all;
  }
  .pay-btn-kakao { background: #fee500; color: #191919 !important; border: 1.5px solid #191919; }
  .pay-btn-sms {
    background: linear-gradient(180deg, #132242 0%, #0b1428 100%);
    color: #f7dc9c !important;
    border: 1.5px solid rgba(230, 193, 122, 0.7);
  }
  /* 공통 고지 푸터 */
  .nawoon-footer {
    margin: 26px 0 8px;
    padding: 16px 12px 6px;
    border-top: 1px solid var(--border-gold);
    color: #aab4c8;
    font-size: 13.5px;
    line-height: 1.7;
    text-align: center;
    word-break: keep-all;
  }
  .nawoon-footer b { color: var(--gold-primary); }
  .nawoon-footer .footer-line { margin-bottom: 6px; }
  @media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style>""",
    unsafe_allow_html=True,
)

# 2026-12-24 전면 개편: 프리미엄 딥네이비 + 금빛 + 따뜻한 아이보리 라운지 스타일 (기존 테마 위에 얹음)
st.markdown(_lounge.ACCENT_CSS, unsafe_allow_html=True)

# 2026-12-26 긴급 가독성·가림 수정: 5대 통합 탭(비활성 탭이 어두운 글씨로 사라지던 문제) +
# 하단 고정 배너 슬림화(46px) · 하단 내비 대비 상향 · 본문 가림 방지 자동 숨김.
# ACCENT_CSS 뒤에 와야 같은 !important 규칙에서 우선한다.
FIX_CSS_20261226 = """<style>
  /* ===== 5대 통합 풀이 탭: 비활성도 초고대비 크림색, 줄바꿈으로 6개 탭이 한눈에 (가로 스크롤 > 화살표 제거) ===== */
  div[data-testid="stTabs"] [role="tablist"]{
    flex-wrap:wrap !important; overflow:visible !important; height:auto !important;
    gap:8px !important; padding:0 0 4px !important; border-bottom:none !important;
  }
  div[data-testid="stTabs"] [role="tab"]{
    flex:1 1 calc(33.333% - 8px) !important; width:auto !important; min-width:0 !important;
    height:auto !important; min-height:52px !important;
    align-items:center !important; justify-content:center !important;
    margin:0 !important; padding:7px 6px !important; border-radius:13px !important;
    border:1.5px solid rgba(244,217,152,.70) !important;
    background:linear-gradient(180deg,#17294f 0%,#0e1a34 100%) !important;
    color:#f7efdc !important; white-space:normal !important; text-align:center !important;
    box-shadow:0 2px 8px rgba(0,0,0,.35) !important; opacity:1 !important;
  }
  div[data-testid="stTabs"] [role="tab"] [data-testid="stMarkdownContainer"],
  div[data-testid="stTabs"] [role="tab"] [data-testid="stMarkdownContainer"] p{
    color:#f7efdc !important; font-size:15.5px !important; font-weight:800 !important;
    line-height:1.3 !important; margin:0 !important; white-space:normal !important; word-break:keep-all;
  }
  div[data-testid="stTabs"] [role="tab"][aria-selected="true"]{
    background:linear-gradient(180deg,#ffe9b8 0%,#e6c17a 100%) !important;
    border-color:#fbe9bd !important; color:#14213d !important;
    box-shadow:0 4px 14px rgba(230,193,122,.40) !important;
  }
  div[data-testid="stTabs"] [role="tab"][aria-selected="true"] [data-testid="stMarkdownContainer"],
  div[data-testid="stTabs"] [role="tab"][aria-selected="true"] [data-testid="stMarkdownContainer"] p{
    color:#14213d !important;
  }
  div[data-testid="stTabs"] [role="tab"]:hover{ border-color:#ffe9b8 !important; }
  div[data-testid="stTabs"] .react-aria-SelectionIndicator{ display:none !important; }
  div[data-testid="stTabs"] [data-testid="stTabPanel"]{ padding-top:12px !important; }
  @media (max-width:520px){
    div[data-testid="stTabs"] [role="tab"]{ flex:1 1 calc(50% - 8px) !important; }
  }

  /* ===== 하단 내비게이션: 비활성 라벨도 4.5:1 이상(연한 크림), 높이 슬림 ===== */
  .nawoon-bottom-nav{ min-height:66px !important; padding:4px 2px calc(4px + env(safe-area-inset-bottom,0px)) !important; }
  .nawoon-nav-link{ color:#d6dfef !important; }
  .nawoon-nav-link span{ font-size:13px !important; font-weight:700 !important; }
  .nawoon-nav-link svg{ width:21px !important; height:21px !important; }
  .nawoon-nav-link.active{ color:#ffe9b8 !important; }

  /* ===== 하단 고정 CTA: 64px → 46px 슬림 바 ===== */
  .nawoon-sticky-cta{
    min-height:46px !important; height:46px !important;
    bottom:calc(70px + env(safe-area-inset-bottom,0px)) !important;
    padding:3px 46px 3px 12px !important; border-radius:13px !important; gap:6px !important;
    transition:transform .22s ease, opacity .22s ease !important;
  }
  .nawoon-sticky-cta-copy small{ display:none !important; }
  .nawoon-sticky-cta-copy strong{
    font-size:14.5px !important; line-height:1.25 !important;
    white-space:nowrap !important; overflow:hidden !important; text-overflow:ellipsis !important;
  }
  .nawoon-sticky-cta-main{
    min-height:36px !important; height:36px !important; padding:0 11px !important;
    font-size:14.5px !important; border-radius:10px !important;
  }
  .st-key-nawoon_cta_close{ bottom:calc(76px + env(safe-area-inset-bottom,0px)) !important; width:38px !important; }
  .st-key-nawoon_cta_close button{
    width:34px !important; height:34px !important; min-height:34px !important;
    font-size:15px !important; padding:0 !important;
  }
  /* 본문을 내려 읽는 동안에는 배너가 텍스트를 덮지 않도록 아래로 숨긴다 */
  html.nw-cta-hidden .nawoon-sticky-cta{
    opacity:0 !important; pointer-events:none !important;
    transform:translateX(-50%) translateY(26px) !important;
  }
  html.nw-cta-hidden .st-key-nawoon_cta_close{ opacity:0 !important; pointer-events:none !important; }
  /* 본문 끝이 배너·내비에 가리지 않도록 넉넉한 하단 여백 */
  .block-container{ padding-bottom:calc(196px + env(safe-area-inset-bottom,0px)) !important; }

  /* ===== 2027-01-02 하단 정적 추천(쿠팡 트래블): 페이지 맨 아래·고지 푸터 바로 위, 본문 비간섭 ===== */
  .nw-travel{
    margin:26px 0 4px; padding:18px 14px 16px; border-radius:22px;
    background-color:#0e1a34;
    background-image:radial-gradient(circle at 50% 0%,rgba(230,193,122,.18),transparent 58%),linear-gradient(168deg,#16265a 0%,#0b1530 100%);
    border:1.5px solid rgba(247,220,156,.62); box-shadow:0 14px 34px rgba(0,0,0,.48);
    color:#f3efe6; text-align:left; word-break:keep-all;
  }
  .nw-travel *{ box-sizing:border-box; }
  .nw-travel-head{ text-align:center; margin-bottom:10px; }
  .nw-travel-kicker{ display:inline-block; font-size:14px; font-weight:900; color:#14213d; background:linear-gradient(180deg,#ffe9b8,#e6c17a); border-radius:999px; padding:5px 14px; letter-spacing:.01em; }
  .nw-travel-title{ font-family:var(--font-serif); font-size:22px; font-weight:900; line-height:1.4; color:#ffffff; margin:10px 0 4px; }
  .nw-travel-title b{ color:#ffe9b8; }
  .nw-travel p.nw-travel-sub{ font-size:15px; line-height:1.65; color:#dbe4f5; margin:0; }
  .nw-travel p.nw-travel-disc{
    margin:10px 0 12px; padding:10px 12px; border-radius:12px; background:rgba(230,193,122,.16);
    border:1px solid rgba(230,193,122,.6); border-left:5px solid #e6c17a;
    color:#ffe9b8; font-size:14.5px; font-weight:800; line-height:1.6;
  }
  .nw-travel-list{ display:flex; flex-direction:column; gap:10px; }
  .nw-travel a.nw-travel-item{
    display:flex; align-items:flex-start; gap:11px; min-height:96px; padding:13px 12px; border-radius:16px;
    background-color:#14264f; background-image:linear-gradient(165deg,#1c3168 0%,#101d3c 100%);
    border:1.5px solid rgba(230,193,122,.45); color:#f3efe6 !important; text-decoration:none !important;
    box-shadow:0 6px 16px rgba(0,0,0,.32); transition:border-color .18s ease, transform .18s ease;
  }
  .nw-travel a.nw-travel-item:hover, .nw-travel a.nw-travel-item:focus-visible{ border-color:#ffe9b8 !important; transform:translateY(-2px); outline:2px solid #ffe9b8; outline-offset:2px; }
  .nw-travel-num{ flex:0 0 38px; width:38px; height:38px; border-radius:50%; display:flex; align-items:center; justify-content:center; font-size:17px; font-weight:900; color:#14213d; background:linear-gradient(180deg,#ffe9b8,#e6c17a); margin-top:2px; }
  .nw-travel-body{ flex:1 1 auto; min-width:0; display:flex; flex-direction:column; gap:3px; }
  .nw-travel strong.nw-travel-name{ display:block; font-family:var(--font-serif); font-size:18px; font-weight:900; line-height:1.4; color:#ffffff; }
  .nw-travel-desc{ display:block; font-size:15px; line-height:1.55; color:#dbe4f5; }
  .nw-travel-foot{ display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:8px; margin-top:5px; }
  .nw-travel-price{ font-size:16px; font-weight:900; color:#ffe9b8; line-height:1.4; }
  .nw-travel-go{ display:inline-flex; align-items:center; justify-content:center; min-height:44px; padding:8px 14px; border-radius:12px; font-size:15px; font-weight:900; color:#14213d; background:linear-gradient(180deg,#ffe9b8,#e6c17a); border:1px solid #f7dc9c; white-space:nowrap; }
  .nw-travel p.nw-travel-note{ margin:12px 2px 0; font-size:14px; line-height:1.65; color:#c9d4ea; }

  /* ===== 2027-01-02 상단 쿠팡파트너스 제품 배너 (홈 첫 화면) ===== */
  .nw-cp-top{ margin:6px 0 14px; padding:12px 12px 10px; border-radius:18px; background:linear-gradient(165deg,#1c3168,#0b1530); border:1.5px solid rgba(247,220,156,.62); color:#f3efe6; word-break:keep-all; }
  .nw-cp-top *{ box-sizing:border-box; }
  .nw-cp-top-head{ display:flex; flex-wrap:wrap; align-items:center; gap:8px; margin-bottom:6px; }
  .nw-cp-top-kicker{ font-size:13px; font-weight:900; color:#14213d; background:linear-gradient(180deg,#ffe9b8,#e6c17a); border-radius:999px; padding:4px 12px; }
  .nw-cp-top-title{ font-size:16px; font-weight:900; color:#fff; }
  .nw-cp-top p.nw-cp-disc{ margin:0 0 10px; font-size:13px; font-weight:700; line-height:1.55; color:#ffe9b8; }
  .nw-cp-row{ display:flex; gap:8px; overflow-x:auto; padding-bottom:4px; -webkit-overflow-scrolling:touch; }
  .nw-cp-row a{ flex:0 0 auto; min-width:132px; max-width:160px; padding:10px; border-radius:14px; background:#14264f; border:1.5px solid rgba(230,193,122,.45); color:#f3efe6 !important; text-decoration:none !important; }
  .nw-cp-row a:hover,.nw-cp-row a:focus-visible{ border-color:#ffe9b8 !important; outline:2px solid #ffe9b8; outline-offset:2px; }
  .nw-cp-name{ display:block; font-size:14px; font-weight:900; line-height:1.4; color:#fff; }
  .nw-cp-price{ display:block; margin-top:4px; font-size:15px; font-weight:900; color:#ffe9b8; }
  .nw-cp-go{ display:block; margin-top:6px; font-size:13px; font-weight:900; color:#14213d; background:linear-gradient(180deg,#ffe9b8,#e6c17a); border-radius:9px; padding:6px 8px; text-align:center; }
</style>"""
st.markdown(FIX_CSS_20261226, unsafe_allow_html=True)

# 하단 CTA 자동 숨김 컨트롤러 (같은 출처 srcdoc iframe → 부모 문서의 스크롤을 감시)
# - 아래로 내려 읽을 때: 숨김 / 위로 올릴 때: 잠시 표시(2.5초 뒤 자동 숨김) / 페이지 끝 근처: 표시
CTA_SCROLL_JS = """<!DOCTYPE html><html><head><meta charset="utf-8"></head><body style="margin:0"><script>
(function(){
  try{
    var doc = window.parent.document;
    var root = doc.documentElement;
  }catch(e){ return; }
  var lastY = 0, bound = null, upTimer = null;
  function scroller(){
    return doc.querySelector('section.stMain') || doc.querySelector('[data-testid="stMain"]') || doc.scrollingElement || doc.documentElement;
  }
  function setHidden(h){
    if (root.classList.contains('nw-cta-hidden') !== h) root.classList.toggle('nw-cta-hidden', h);
  }
  function clearUp(){ if (upTimer) { clearTimeout(upTimer); upTimer = null; } }
  function onScroll(){
    var sc = scroller(); if (!sc) return;
    var y = sc.scrollTop || 0;
    var max = (sc.scrollHeight || 0) - (sc.clientHeight || 0);
    var nearEnd = max > 0 && (max - y) < 420;
    if (nearEnd) { clearUp(); setHidden(false); lastY = y; return; }
    if (y <= 24) { clearUp(); setHidden(true); lastY = y; return; }
    if (y > lastY + 8) { clearUp(); setHidden(true); }
    else if (y < lastY - 8) {
      setHidden(false); clearUp();
      upTimer = setTimeout(function(){ setHidden(true); }, 2500);
    }
    lastY = y;
  }
  function bind(){
    var sc = scroller();
    if (sc && sc !== bound){
      if (bound) { try{ bound.removeEventListener('scroll', onScroll); }catch(e){} }
      bound = sc;
      bound.addEventListener('scroll', onScroll, {passive:true});
      lastY = bound.scrollTop || 0;
      onScroll();
    }
  }
  bind();
  setInterval(function(){ bind(); onScroll(); }, 800);
})();
</script></body></html>"""


def _render_html_frame(html_str, height=1200, auto=True):
    """순수 HTML5/CSS/JS 컴포넌트를 iframe으로 렌더링한다.
    Streamlit 신버전의 st.iframe(내용 높이 자동 맞춤 height="content")을 우선 사용하고,
    구버전이거나 고정 높이가 필요할 때는 지정한 높이 / components.html로 대체한다."""
    try:
        if hasattr(st, "iframe"):
            st.iframe(html_str, height=("content" if auto else height))
            return
    except Exception:
        pass
    try:
        components.html(html_str, height=height, scrolling=True)
    except Exception:
        pass



# ==========================================
# [1] 상태 관리, 구독자 동기화, DB 및 인증
# ==========================================
def _today_str():
    return _now_kst().date().isoformat()


def _get_conn():
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


# --- 외부 무료 DB(Turso/libSQL) 연동: system 테이블 영구 저장 ---
# 환경변수 TURSO_DATABASE_URL·TURSO_AUTH_TOKEN 이 둘 다 있으면 system 테이블을
# Turso에 저장/조회해 재배포에도 유지한다. 없거나 호출이 실패하면 기존 SQLite로 fallback.
# PIN은 해시 레코드만 저장하며 평문은 어디에도 남기지 않는다.
def _turso_config():
    url = (os.environ.get("TURSO_DATABASE_URL") or "").strip().rstrip("/")
    token = (os.environ.get("TURSO_AUTH_TOKEN") or "").strip()
    if not url or not token:
        return None
    if url.startswith("libsql://"):
        url = "https://" + url[len("libsql://"):]
    elif url.startswith("wss://"):
        url = "https://" + url[len("wss://"):]
    elif url.startswith("ws://"):
        url = "http://" + url[len("ws://"):]
    return url, token


def _turso_pipeline(statements):
    """Turso HTTP API(/v2/pipeline)로 SQL 문장들을 실행한다.

    statements: [(sql, [args...]), ...] — args는 문자열/숫자/None.
    성공 시 각 문장의 result dict 목록을, 실패 시 None을 돌려준다.
    """
    cfg = _turso_config()
    if not cfg:
        return None
    url, token = cfg

    def _arg(v):
        if v is None:
            return {"type": "null"}
        if isinstance(v, bool):
            return {"type": "integer", "value": str(int(v))}
        if isinstance(v, int):
            return {"type": "integer", "value": str(v)}
        if isinstance(v, float):
            return {"type": "float", "value": v}
        return {"type": "text", "value": str(v)}

    payload = {
        "requests": [
            {"type": "execute", "stmt": {"sql": sql, "args": [_arg(a) for a in args]}}
            for sql, args in statements
        ] + [{"type": "close"}]
    }
    req = urllib.request.Request(
        url + "/v2/pipeline",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None
    results = []
    for item in data.get("results") or []:
        if item.get("type") == "error":
            return None
        results.append(item.get("response", {}).get("result") or {})
    # 마지막 close 응답 제외
    return results[: len(statements)]


def _turso_cell(cell):
    if not isinstance(cell, dict):
        return cell
    t = cell.get("type")
    if t == "null":
        return None
    if t == "integer":
        try:
            return int(cell.get("value"))
        except Exception:
            return cell.get("value")
    return cell.get("value")


def _system_get(key):
    """system 테이블 값 조회. Turso 설정 시 Turso 우선, 실패/미설정 시 SQLite."""
    if _turso_config():
        results = _turso_pipeline([
            ("CREATE TABLE IF NOT EXISTS system (key TEXT PRIMARY KEY, value TEXT)", []),
            ("SELECT value FROM system WHERE key = ?", [key]),
        ])
        if results is not None:
            rows = (results[1].get("rows") or []) if len(results) > 1 else []
            if rows and rows[0]:
                return _turso_cell(rows[0][0])
            # Turso에 아직 없으면 로컬 SQLite 값을 찾아 Turso로 자동 이전한다
            try:
                conn = _get_conn()
                conn.execute("CREATE TABLE IF NOT EXISTS system (key TEXT PRIMARY KEY, value TEXT)")
                row = conn.execute("SELECT value FROM system WHERE key = ?", (key,)).fetchone()
                conn.close()
                if row and row[0] is not None:
                    _system_set(key, row[0])
                    return row[0]
            except Exception:
                pass
            return None
    try:
        conn = _get_conn()
        conn.execute("CREATE TABLE IF NOT EXISTS system (key TEXT PRIMARY KEY, value TEXT)")
        row = conn.execute("SELECT value FROM system WHERE key = ?", (key,)).fetchone()
        conn.close()
        return row[0] if row else None
    except Exception:
        return None


def _system_set(key, value):
    """system 테이블 값 저장. Turso 설정 시 Turso에 저장하고 SQLite에도 미러링한다.

    Turso 저장이 성공하면 True. Turso 미설정/실패 시 SQLite 저장 결과로 판단한다.
    """
    turso_ok = False
    if _turso_config():
        results = _turso_pipeline([
            ("CREATE TABLE IF NOT EXISTS system (key TEXT PRIMARY KEY, value TEXT)", []),
            ("INSERT OR REPLACE INTO system (key, value) VALUES (?, ?)", [key, value]),
        ])
        turso_ok = results is not None
    sqlite_ok = False
    try:
        conn = _get_conn()
        conn.execute("CREATE TABLE IF NOT EXISTS system (key TEXT PRIMARY KEY, value TEXT)")
        conn.execute(
            "INSERT OR REPLACE INTO system (key, value) VALUES (?, ?)", (key, value)
        )
        conn.commit()
        conn.close()
        sqlite_ok = True
    except Exception:
        pass
    return turso_ok or sqlite_ok


def _system_delete(key):
    if _turso_config():
        _turso_pipeline([
            ("CREATE TABLE IF NOT EXISTS system (key TEXT PRIMARY KEY, value TEXT)", []),
            ("DELETE FROM system WHERE key = ?", [key]),
        ])
    try:
        conn = _get_conn()
        conn.execute("CREATE TABLE IF NOT EXISTS system (key TEXT PRIMARY KEY, value TEXT)")
        conn.execute("DELETE FROM system WHERE key = ?", (key,))
        conn.commit()
        conn.close()
    except Exception:
        pass


# --- 관리자 PIN 해시 영구 저장: 가입 없는 무료 KV(MantleDB) ---
# 재배포로 로컬 SQLite가 초기화돼도 PIN 변경이 유지되도록 해시 레코드만
# 외부 KV에 저장한다. 평문 PIN은 어디에도 저장하지 않는다.
# 키(MANTLE_KEY)는 환경변수로만 주입하며, 없거나 호출이 실패하면
# 기존 로컬 저장으로 fallback하고 다음 조회 때 자동 이전을 다시 시도한다.
_PIN_REMOTE_CACHE = {"ts": 0.0, "rec": None}


def _pin_kv_config():
    namespace = (os.environ.get("MANTLE_NAMESPACE") or ADMIN_PIN_KV_NAMESPACE).strip()
    key = (os.environ.get("MANTLE_KEY") or "").strip()
    if not namespace or not key:
        return None
    return namespace, key


def _pin_kv_request(method, payload=None, path=ADMIN_PIN_KV_PATH):
    """MantleDB 엔트리 요청. (상태코드, 본문) 반환, 네트워크 실패 시 (None, None)."""
    cfg = _pin_kv_config()
    if not cfg:
        return None, None
    namespace, key = cfg
    url = "https://mantledb.sh/v2/{}/{}".format(
        urllib.parse.quote(namespace, safe=""), path
    )
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    for attempt in range(3):
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Content-Type", "application/json")
        req.add_header("Accept", "application/json")
        req.add_header("User-Agent", "nawoon-admin/1.0")
        req.add_header("Connection", "close")
        req.add_header("X-Mantle-Key", key)
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                return resp.status, resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            try:
                return e.code, e.read().decode("utf-8", "replace")
            except Exception:
                return e.code, None
        except Exception:
            if attempt < 2:
                _epoch_time.sleep(0.5 * (attempt + 1))
    return None, None


def _pin_remote_get():
    """외부 KV의 PIN 해시 레코드. 없으면 None, 조회 실패 시 False."""
    if not _pin_kv_config():
        return False
    now = _epoch_time.time()
    if _PIN_REMOTE_CACHE["rec"] is not None and now - _PIN_REMOTE_CACHE["ts"] < 60:
        return _PIN_REMOTE_CACHE["rec"]
    status, body = _pin_kv_request("GET")
    if status == 404:
        return None
    if status != 200 or not body:
        return False
    try:
        rec = json.loads(body)
    except Exception:
        return False
    if not (isinstance(rec, dict) and rec.get("salt") and rec.get("hash")):
        return False
    _PIN_REMOTE_CACHE["ts"] = now
    _PIN_REMOTE_CACHE["rec"] = rec
    return rec


def _pin_remote_set(rec):
    """PIN 해시 레코드를 외부 KV에 저장한다. 성공 시 True."""
    if not _pin_kv_config():
        return False
    payload = {
        "salt": rec["salt"],
        "hash": rec["hash"],
        "iterations": int(rec.get("iterations") or ADMIN_PIN_ITERATIONS),
    }
    status, _body = _pin_kv_request("POST", payload)
    if status == 200:
        _PIN_REMOTE_CACHE["ts"] = _epoch_time.time()
        _PIN_REMOTE_CACHE["rec"] = payload
        return True
    return False


# --- 가입 완료 회원 영구 저장: MantleDB 회원별 레코드 + 인덱스 ---
# 로컬 SQLite(users)는 작업용 캐시로 두고, 가입·명식 저장·동의 변경·구독 변경
# 때마다 회원 레코드를 MantleDB에 미러링한다. 재배포로 SQLite가 초기화되면
# 로그인/조회 시점과 init_db에서 MantleDB 레코드를 로컬로 복원한다.
# MANTLE_KEY가 없으면 기존 로컬 동작만 유지한다(영구 저장 안 됨).
_MEMBER_FIELDS = (
    "email", "usage_count", "is_subscribed", "last_active", "last_usage_date",
    "ebook1", "ebook2", "plan_tier", "chat_limit", "purchased_ebooks",
    "password_hash", "subscription_start", "subscription_end",
    "member_name", "member_phone", "joined_at", "privacy_consent_at",
    "privacy_consent_version", "marketing_consent", "marketing_consent_at",
    "marketing_withdrawn_at", "saved_profile_json",
    "terms_consent_at", "terms_consent_version", "age14_confirmed_at",
    "marketing_email_consent", "marketing_email_consent_at",
    "marketing_sms_consent", "marketing_sms_consent_at",
    "marketing_consent_version",
)
_MEMBER_RESTORE_CACHE = {"ts": 0.0}


def _member_kv_path(email):
    digest = hashlib.sha256((email or "").strip().lower().encode("utf-8")).hexdigest()
    return "members/" + digest


def _mantle_get_json(path):
    """MantleDB JSON 조회. 없으면 None, 미설정/실패/형식 오류면 False."""
    if not _pin_kv_config():
        return False
    status, body = _pin_kv_request("GET", path=path)
    if status == 404:
        return None
    if status != 200 or not body:
        return False
    try:
        data = json.loads(body)
    except Exception:
        return False
    return data if isinstance(data, dict) else False


def _mantle_set_json(path, payload):
    if not _pin_kv_config():
        return False
    status, _body = _pin_kv_request("POST", payload, path=path)
    return status == 200


def _ensure_users_table(conn):
    conn.execute(
        """CREATE TABLE IF NOT EXISTS users (
            email TEXT PRIMARY KEY, usage_count INTEGER DEFAULT 0,
            is_subscribed INTEGER DEFAULT 0,
            last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_usage_date TEXT DEFAULT '', ebook1 INTEGER DEFAULT 0,
            ebook2 INTEGER DEFAULT 0, plan_tier TEXT DEFAULT 'FREE',
            chat_limit INTEGER DEFAULT 3, purchased_ebooks TEXT DEFAULT '',
            password_hash TEXT DEFAULT '', subscription_start TEXT DEFAULT '',
            subscription_end TEXT DEFAULT '', member_name TEXT DEFAULT '',
            member_phone TEXT DEFAULT '', joined_at TEXT DEFAULT '',
            privacy_consent_at TEXT DEFAULT '',
            privacy_consent_version TEXT DEFAULT '',
            marketing_consent INTEGER DEFAULT 0,
            marketing_consent_at TEXT DEFAULT '',
            marketing_withdrawn_at TEXT DEFAULT '',
            saved_profile_json TEXT DEFAULT '',
            terms_consent_at TEXT DEFAULT '', terms_consent_version TEXT DEFAULT '',
            age14_confirmed_at TEXT DEFAULT '',
            marketing_email_consent INTEGER DEFAULT 0,
            marketing_email_consent_at TEXT DEFAULT '',
            marketing_sms_consent INTEGER DEFAULT 0,
            marketing_sms_consent_at TEXT DEFAULT '',
            marketing_consent_version TEXT DEFAULT ''
        )"""
    )
    cols = {info[1] for info in conn.execute("PRAGMA table_info(users)").fetchall()}
    for field in _MEMBER_FIELDS:
        if field not in cols:
            kind = "INTEGER DEFAULT 0" if field in (
                "usage_count", "is_subscribed", "ebook1", "ebook2",
                "chat_limit", "marketing_consent", "marketing_email_consent", "marketing_sms_consent",
            ) else "TEXT DEFAULT ''"
            conn.execute(f"ALTER TABLE users ADD COLUMN {field} {kind}")


def _is_member_record(rec):
    return bool(
        isinstance(rec, dict)
        and (rec.get("email") or "")
        and (rec.get("joined_at") or "")
        and (rec.get("privacy_consent_at") or "")
        and (rec.get("password_hash") or "")
    )


def _local_member_record(email):
    norm_email = (email or "").strip().lower()
    if not norm_email:
        return None
    try:
        conn = _get_conn()
        _ensure_users_table(conn)
        row = conn.execute("SELECT * FROM users WHERE email=?", (norm_email,)).fetchone()
        conn.close()
        return dict(row) if row else None
    except Exception:
        return None


def _upsert_member_record(rec):
    """MantleDB 회원 레코드를 로컬 users에 복원한다. 로컬 가입 회원은 덮지 않는다."""
    if not _is_member_record(rec):
        return False
    norm_email = str(rec["email"]).strip().lower()
    local = _local_member_record(norm_email)
    if _is_member_record(local):
        return True
    values = []
    for field in _MEMBER_FIELDS:
        value = rec.get(field)
        if field == "email":
            value = norm_email
        elif value is None:
            value = 0 if field in (
                "usage_count", "is_subscribed", "ebook1", "ebook2",
                "chat_limit", "marketing_consent", "marketing_email_consent", "marketing_sms_consent",
            ) else ""
        values.append(value)
    # 재배포 전 로컬 사용량은 원격 스냅샷보다 최신일 수 있어 보존한다.
    if local:
        for field in ("usage_count", "last_usage_date"):
            if local.get(field) not in (None, "", 0):
                values[_MEMBER_FIELDS.index(field)] = local[field]
    placeholders = ",".join("?" for _ in _MEMBER_FIELDS)
    updates = ",".join(f"{f}=excluded.{f}" for f in _MEMBER_FIELDS if f != "email")
    try:
        conn = _get_conn()
        _ensure_users_table(conn)
        conn.execute(
            f"INSERT INTO users ({','.join(_MEMBER_FIELDS)}) VALUES ({placeholders}) "
            f"ON CONFLICT(email) DO UPDATE SET {updates}",
            values,
        )
        conn.commit(); conn.close()
        return True
    except Exception:
        return False


def _restore_member_from_remote(email):
    """로컬에 가입 회원이 없을 때 MantleDB에서 해당 회원을 복원한다."""
    norm_email = (email or "").strip().lower()
    if not norm_email or not _pin_kv_config():
        return False
    if _is_member_record(_local_member_record(norm_email)):
        return True
    rec = _mantle_get_json(_member_kv_path(norm_email))
    if not _is_member_record(rec) or str(rec.get("email", "")).strip().lower() != norm_email:
        return False
    return _upsert_member_record(rec)


def _sync_member_to_remote(email):
    """가입 완료 회원 레코드와 인덱스를 MantleDB에 저장한다.

    MantleDB 미설정이면 True(로컬 전용 모드), 설정됐는데 저장 실패면 False.
    """
    norm_email = (email or "").strip().lower()
    if not norm_email:
        return False
    if not _pin_kv_config():
        return True
    rec = _local_member_record(norm_email)
    if not _is_member_record(rec):
        return True  # 가입 완료 회원이 아니면 영구 저장 대상이 아니다.
    payload = {field: rec.get(field) for field in _MEMBER_FIELDS}
    payload["email"] = norm_email
    payload["updated_at"] = _now_kst().strftime("%Y-%m-%d %H:%M:%S")
    if not _mantle_set_json(_member_kv_path(norm_email), payload):
        return False
    index = _mantle_get_json(MEMBER_KV_INDEX_PATH)
    if index is False:
        return False
    emails = []
    if isinstance(index, dict):
        emails = [str(e).strip().lower() for e in (index.get("emails") or []) if str(e).strip()]
    if norm_email not in emails:
        emails.append(norm_email)
        if not _mantle_set_json(MEMBER_KV_INDEX_PATH, {"emails": sorted(set(emails))}):
            return False
    return True


def _restore_all_members_from_remote(force=False):
    """인덱스의 모든 회원을 로컬로 복원하고, 로컬 회원은 원격으로 이전한다."""
    if not _pin_kv_config():
        return False
    now = _epoch_time.time()
    if not force and now - _MEMBER_RESTORE_CACHE["ts"] < 300:
        return True
    _MEMBER_RESTORE_CACHE["ts"] = now
    # 기존 로컬 가입 회원을 먼저 이전해 재배포 전에 영구 저장한다.
    try:
        conn = _get_conn()
        _ensure_users_table(conn)
        local_emails = [
            r[0] for r in conn.execute(
                "SELECT email FROM users WHERE COALESCE(joined_at,'')<>'' "
                "AND COALESCE(privacy_consent_at,'')<>'' AND COALESCE(password_hash,'')<>''"
            ).fetchall()
        ]
        conn.close()
    except Exception:
        local_emails = []
    for local_email in local_emails:
        _sync_member_to_remote(local_email)
    index = _mantle_get_json(MEMBER_KV_INDEX_PATH)
    if not isinstance(index, dict):
        return False
    ok = True
    for raw_email in index.get("emails") or []:
        email = str(raw_email).strip().lower()
        if email and not _restore_member_from_remote(email):
            ok = False
    return ok


def classify_visit_source(utm_source="", referrer=""):
    """유입 출처를 분류한다. utm_source가 있으면 우선하고, 없으면 referrer 도메인으로 본다.

    전체 URL·IP·개인정보는 저장하지 않고 출처 이름만 돌려준다.
    """
    utm = re.sub(r"[^0-9a-zA-Z가-힣_-]", "", str(utm_source or "").strip().lower())[:30]
    if utm:
        return SOURCE_ALIASES.get(utm, utm)
    ref = str(referrer or "").strip().lower()
    if not ref:
        return "직접 방문"
    try:
        host = urllib.parse.urlparse(ref).netloc or ref
    except Exception:
        host = ref
    host = host.split(":")[0]
    if "nawoon.onrender.com" in host:
        return "사이트 내부"
    domain_map = [
        ("instagram", "인스타그램"), ("threads", "스레드"), ("tiktok", "틱톡"),
        ("youtube", "유튜브"), ("youtu.be", "유튜브"),
        ("facebook", "페이스북"), ("fb.com", "페이스북"), ("fb.watch", "페이스북"),
        ("kakao", "카카오"), ("blogspot", "구글 블로그"), ("google", "구글"),
        ("expert.naver", "네이버 엑스퍼트"), ("blog.naver", "네이버 블로그"),
        ("naver", "네이버"), ("kmong", "크몽"), ("latpeed", "래피드"),
        ("upaper", "유페이퍼"), ("soomgo", "숨고"),
    ]
    for needle, label in domain_map:
        if needle in host:
            return label
    return "기타 사이트"


def _analytics_session_hash():
    if not st.session_state.get("_analytics_session_hash"):
        raw = uuid.uuid4().hex
        st.session_state["_analytics_session_hash"] = hashlib.sha256(raw.encode()).hexdigest()[:32]
    return st.session_state["_analytics_session_hash"]


def _ensure_analytics_tables(conn):
    conn.execute(
        """CREATE TABLE IF NOT EXISTS page_views (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            visit_date TEXT, tab TEXT DEFAULT '', source TEXT DEFAULT '',
            session_hash TEXT DEFAULT '', entered_at REAL DEFAULT 0,
            duration_sec REAL DEFAULT 0, created_at TEXT DEFAULT ''
        )"""
    )
    cols = {info[1] for info in conn.execute("PRAGMA table_info(visits)").fetchall()}
    if cols and "source" not in cols:
        conn.execute("ALTER TABLE visits ADD COLUMN source TEXT DEFAULT ''")
    if cols and "session_hash" not in cols:
        conn.execute("ALTER TABLE visits ADD COLUMN session_hash TEXT DEFAULT ''")


def track_page_view(tab):
    """페이지 진입을 기록하고, 이전 페이지 체류 시간을 추정해 저장한다.

    같은 페이지에서 다시 그려질 때마다 체류 시간을 갱신하므로, 창을 닫아도
    마지막 상호작용까지의 시간이 남는다. 관리자 페이지는 통계에서 제외한다.
    """
    try:
        now = _epoch_time.time()
        current = st.session_state.get("_analytics_tab", "")
        row_id = st.session_state.get("_analytics_row_id")
        entered = float(st.session_state.get("_analytics_entered_at") or now)
        conn = _get_conn()
        _ensure_analytics_tables(conn)
        if current == tab and row_id:
            conn.execute(
                "UPDATE page_views SET duration_sec=? WHERE id=?",
                (min(max(now - entered, 0), 3600), row_id),
            )
            conn.commit(); conn.close()
            return
        if row_id:
            conn.execute(
                "UPDATE page_views SET duration_sec=? WHERE id=?",
                (min(max(now - entered, 0), 3600), row_id),
            )
        if tab == "admin" or tab not in VALID_TABS:
            st.session_state["_analytics_tab"] = tab
            st.session_state["_analytics_row_id"] = None
            st.session_state["_analytics_entered_at"] = now
            conn.commit(); conn.close()
            return
        cur = conn.execute(
            "INSERT INTO page_views (visit_date, tab, source, session_hash, entered_at, duration_sec, created_at)"
            " VALUES (?, ?, ?, ?, ?, 0, ?)",
            (_today_str(), tab, st.session_state.get("_visit_source", "직접 방문"),
             _analytics_session_hash(), now, _now_kst().strftime("%Y-%m-%d %H:%M:%S")),
        )
        st.session_state["_analytics_tab"] = tab
        st.session_state["_analytics_row_id"] = cur.lastrowid
        st.session_state["_analytics_entered_at"] = now
        conn.commit(); conn.close()
    except Exception:
        pass


def hash_password(raw_password):
    pw = (raw_password or "").strip()
    if not pw:
        return ""
    return hashlib.sha256(pw.encode("utf-8")).hexdigest()


def _tier_defaults(tier):
    t = (tier or "FREE").upper()
    if t == "PRO":
        return "PRO", PRO_CHAT_LIMIT, 1
    if t == "PLUS":
        return "PLUS", PLUS_CHAT_LIMIT, 1
    return "FREE", FREE_CHAT_LIMIT, 0


def sync_subscribers_json_to_db():
    if not os.path.exists(SUBSCRIBERS_FILE):
        return
    try:
        with open(SUBSCRIBERS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        subs = data.get("subscribers") or {}
        if not isinstance(subs, dict):
            return
        conn = _get_conn()
        c = conn.cursor()
        for raw_email, info in subs.items():
            if not isinstance(info, dict):
                continue
            email = (info.get("email") or raw_email or "").strip().lower()
            if not email:
                continue
            tier, default_lim, default_sub = _tier_defaults(info.get("plan_tier", "FREE"))
            chat_limit = int(info.get("chat_limit", default_lim) or default_lim)
            is_sub = int(info.get("is_subscribed", default_sub) or 0)
            usage = int(info.get("usage_count", 0) or 0)
            ebooks_raw = info.get("purchased_ebooks") or []
            if isinstance(ebooks_raw, list):
                ebooks_str = ",".join([str(x).strip() for x in ebooks_raw if str(x).strip()])
            else:
                ebooks_str = str(ebooks_raw or "").strip()
            pw_hash = str(info.get("password_hash") or "").strip()

            c.execute("SELECT email, password_hash, purchased_ebooks, plan_tier FROM users WHERE email=?", (email,))
            existing = c.fetchone()
            if not existing:
                c.execute(
                    """INSERT INTO users
                       (email, usage_count, is_subscribed, last_usage_date, plan_tier, chat_limit, purchased_ebooks, password_hash)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (email, usage, is_sub, _today_str(), tier, chat_limit, ebooks_str, pw_hash),
                )
            else:
                merged_pw = existing["password_hash"] or pw_hash
                existing_eb = {x.strip() for x in (existing["purchased_ebooks"] or "").split(",") if x.strip()}
                new_eb = {x.strip() for x in ebooks_str.split(",") if x.strip()}
                merged_eb = ",".join(sorted(existing_eb | new_eb))
                use_tier = existing["plan_tier"] if existing["plan_tier"] in ("PLUS", "PRO") else tier
                use_tier, use_lim, use_sub = _tier_defaults(use_tier)
                c.execute(
                    """UPDATE users
                       SET is_subscribed=?, plan_tier=?, chat_limit=?, purchased_ebooks=?, password_hash=?
                       WHERE email=?""",
                    (max(int(existing["plan_tier"] in ("PLUS", "PRO")), use_sub), use_tier, max(chat_limit, use_lim), merged_eb, merged_pw, email),
                )
        conn.commit()
        conn.close()
    except Exception:
        pass


def init_db():
    conn = _get_conn()
    c = conn.cursor()
    c.execute(
        """CREATE TABLE IF NOT EXISTS users (
            email TEXT PRIMARY KEY,
            usage_count INTEGER DEFAULT 0,
            is_subscribed INTEGER DEFAULT 0,
            last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_usage_date TEXT DEFAULT '',
            ebook1 INTEGER DEFAULT 0,
            ebook2 INTEGER DEFAULT 0,
            plan_tier TEXT DEFAULT 'FREE',
            chat_limit INTEGER DEFAULT 3,
            purchased_ebooks TEXT DEFAULT '',
            password_hash TEXT DEFAULT '',
            subscription_start TEXT DEFAULT '',
            subscription_end TEXT DEFAULT ''
        )"""
    )
    c.execute("""CREATE TABLE IF NOT EXISTS system (key TEXT PRIMARY KEY, value TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS visits (
        id INTEGER PRIMARY KEY AUTOINCREMENT, visit_date TEXT, tab TEXT DEFAULT '', created_at TEXT DEFAULT '',
        source TEXT DEFAULT '', session_hash TEXT DEFAULT ''
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS page_views (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        visit_date TEXT, tab TEXT DEFAULT '', source TEXT DEFAULT '',
        session_hash TEXT DEFAULT '', entered_at REAL DEFAULT 0,
        duration_sec REAL DEFAULT 0, created_at TEXT DEFAULT ''
    )""")
    _visit_cols = {info[1] for info in c.execute("PRAGMA table_info(visits)").fetchall()}
    if "source" not in _visit_cols:
        c.execute("ALTER TABLE visits ADD COLUMN source TEXT DEFAULT ''")
    if "session_hash" not in _visit_cols:
        c.execute("ALTER TABLE visits ADD COLUMN session_hash TEXT DEFAULT ''")
    c.execute("""CREATE TABLE IF NOT EXISTS subscription_requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT, plan TEXT, name TEXT, phone TEXT, memo TEXT,
        status TEXT DEFAULT '대기', created_at TEXT DEFAULT '',
        privacy_consent_at TEXT DEFAULT '', privacy_consent_version TEXT DEFAULT '',
        terms_consent_at TEXT DEFAULT '', terms_consent_version TEXT DEFAULT '',
        marketing_email_consent INTEGER DEFAULT 0,
        marketing_sms_consent INTEGER DEFAULT 0,
        marketing_consent_version TEXT DEFAULT ''
    )""")
    _sub_cols = {info[1] for info in c.execute("PRAGMA table_info(subscription_requests)").fetchall()}
    for _col, _ddl in {
        "privacy_consent_at": "ALTER TABLE subscription_requests ADD COLUMN privacy_consent_at TEXT DEFAULT ''",
        "privacy_consent_version": "ALTER TABLE subscription_requests ADD COLUMN privacy_consent_version TEXT DEFAULT ''",
        "terms_consent_at": "ALTER TABLE subscription_requests ADD COLUMN terms_consent_at TEXT DEFAULT ''",
        "terms_consent_version": "ALTER TABLE subscription_requests ADD COLUMN terms_consent_version TEXT DEFAULT ''",
        "marketing_email_consent": "ALTER TABLE subscription_requests ADD COLUMN marketing_email_consent INTEGER DEFAULT 0",
        "marketing_sms_consent": "ALTER TABLE subscription_requests ADD COLUMN marketing_sms_consent INTEGER DEFAULT 0",
        "marketing_consent_version": "ALTER TABLE subscription_requests ADD COLUMN marketing_consent_version TEXT DEFAULT ''",
    }.items():
        if _col not in _sub_cols:
            c.execute(_ddl)
    c.execute("""CREATE TABLE IF NOT EXISTS reservations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT, phone TEXT, email TEXT, consult_type TEXT,
        price INTEGER DEFAULT 0, duration_min INTEGER DEFAULT 30,
        reserve_date TEXT, reserve_time TEXT, memo TEXT,
        status TEXT DEFAULT '입금대기',
        order_id TEXT DEFAULT '', paid_at TEXT DEFAULT '',
        confirmed_at TEXT DEFAULT '', created_at TEXT DEFAULT ''
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS pdf_orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT, phone TEXT, email TEXT,
        birth_date TEXT, birth_time TEXT, gender TEXT, concern TEXT,
        price INTEGER DEFAULT 20000, status TEXT DEFAULT '입금대기',
        order_id TEXT DEFAULT '', paid_at TEXT DEFAULT '',
        sent_at TEXT DEFAULT '', created_at TEXT DEFAULT ''
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS pdf_notification_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pdf_order_id INTEGER, channel TEXT, target TEXT,
        status TEXT, detail TEXT, created_at TEXT DEFAULT ''
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS notification_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        reservation_id INTEGER, channel TEXT, target TEXT,
        status TEXT, detail TEXT, created_at TEXT DEFAULT ''
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS answer_feedback (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        rating TEXT, question TEXT, pillars TEXT DEFAULT '',
        created_at TEXT DEFAULT ''
    )""")
    # 유입 출처별 전환(구독 신청·전자책·상담 예약·총운 PDF) 추적.
    # 이름·연락처·이메일은 저장하지 않고 출처·세션 해시·이벤트 종류만 남긴다.
    c.execute("""CREATE TABLE IF NOT EXISTS conversion_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_date TEXT, event_type TEXT, detail TEXT DEFAULT '',
        source TEXT DEFAULT '', session_hash TEXT DEFAULT '',
        created_at TEXT DEFAULT ''
    )""")

    c.execute("PRAGMA table_info(users)")
    cols = {info[1] for info in c.fetchall()}
    migrations = {
        "last_active": "ALTER TABLE users ADD COLUMN last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP",
        "last_usage_date": "ALTER TABLE users ADD COLUMN last_usage_date TEXT DEFAULT ''",
        "ebook1": "ALTER TABLE users ADD COLUMN ebook1 INTEGER DEFAULT 0",
        "ebook2": "ALTER TABLE users ADD COLUMN ebook2 INTEGER DEFAULT 0",
        "plan_tier": "ALTER TABLE users ADD COLUMN plan_tier TEXT DEFAULT 'FREE'",
        "chat_limit": "ALTER TABLE users ADD COLUMN chat_limit INTEGER DEFAULT 3",
        "purchased_ebooks": "ALTER TABLE users ADD COLUMN purchased_ebooks TEXT DEFAULT ''",
        "password_hash": "ALTER TABLE users ADD COLUMN password_hash TEXT DEFAULT ''",
        "subscription_start": "ALTER TABLE users ADD COLUMN subscription_start TEXT DEFAULT ''",
        "subscription_end": "ALTER TABLE users ADD COLUMN subscription_end TEXT DEFAULT ''",
        "member_name": "ALTER TABLE users ADD COLUMN member_name TEXT DEFAULT ''",
        "member_phone": "ALTER TABLE users ADD COLUMN member_phone TEXT DEFAULT ''",
        "joined_at": "ALTER TABLE users ADD COLUMN joined_at TEXT DEFAULT ''",
        "privacy_consent_at": "ALTER TABLE users ADD COLUMN privacy_consent_at TEXT DEFAULT ''",
        "privacy_consent_version": "ALTER TABLE users ADD COLUMN privacy_consent_version TEXT DEFAULT ''",
        "marketing_consent": "ALTER TABLE users ADD COLUMN marketing_consent INTEGER DEFAULT 0",
        "marketing_consent_at": "ALTER TABLE users ADD COLUMN marketing_consent_at TEXT DEFAULT ''",
        "marketing_withdrawn_at": "ALTER TABLE users ADD COLUMN marketing_withdrawn_at TEXT DEFAULT ''",
        "saved_profile_json": "ALTER TABLE users ADD COLUMN saved_profile_json TEXT DEFAULT ''",
        "terms_consent_at": "ALTER TABLE users ADD COLUMN terms_consent_at TEXT DEFAULT ''",
        "terms_consent_version": "ALTER TABLE users ADD COLUMN terms_consent_version TEXT DEFAULT ''",
        "age14_confirmed_at": "ALTER TABLE users ADD COLUMN age14_confirmed_at TEXT DEFAULT ''",
        "marketing_email_consent": "ALTER TABLE users ADD COLUMN marketing_email_consent INTEGER DEFAULT 0",
        "marketing_email_consent_at": "ALTER TABLE users ADD COLUMN marketing_email_consent_at TEXT DEFAULT ''",
        "marketing_sms_consent": "ALTER TABLE users ADD COLUMN marketing_sms_consent INTEGER DEFAULT 0",
        "marketing_sms_consent_at": "ALTER TABLE users ADD COLUMN marketing_sms_consent_at TEXT DEFAULT ''",
        "marketing_consent_version": "ALTER TABLE users ADD COLUMN marketing_consent_version TEXT DEFAULT ''",
    }
    for col_name, ddl in migrations.items():
        if col_name not in cols:
            c.execute(ddl)

    c.execute("PRAGMA table_info(reservations)")
    res_cols = {info[1] for info in c.fetchall()}
    res_migrations = {
        "member_email": "ALTER TABLE reservations ADD COLUMN member_email TEXT DEFAULT ''",
        "is_member": "ALTER TABLE reservations ADD COLUMN is_member INTEGER DEFAULT 0",
        "discount_amount": "ALTER TABLE reservations ADD COLUMN discount_amount INTEGER DEFAULT 0",
        "priority": "ALTER TABLE reservations ADD COLUMN priority INTEGER DEFAULT 0",
    }
    for col_name, ddl in res_migrations.items():
        if col_name not in res_cols:
            c.execute(ddl)

    conn.commit()
    conn.close()
    if not _system_get("admin_emails"):
        _system_set("admin_emails", ",".join(DEFAULT_ADMIN_EMAILS))
    sync_subscribers_json_to_db()
    _restore_all_members_from_remote()


def log_answer_feedback(rating, question, pillars=""):
    """상담 답 만족도를 기록한다. 이름·연락처는 저장하지 않고 질문은 200자까지만 남긴다."""
    try:
        conn = _get_conn()
        conn.execute(
            "CREATE TABLE IF NOT EXISTS answer_feedback ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, rating TEXT, question TEXT, "
            "pillars TEXT DEFAULT '', created_at TEXT DEFAULT '')"
        )
        conn.execute(
            "INSERT INTO answer_feedback (rating, question, pillars, created_at) VALUES (?, ?, ?, ?)",
            (rating, (question or "")[:200], pillars or "", _now_kst().strftime("%Y-%m-%d %H:%M")),
        )
        conn.commit()
        conn.close()
        return True
    except Exception:
        return False


def log_conversion(event_type, detail=""):
    """전환 이벤트를 유입 출처와 함께 기록한다. 실패해도 본 흐름을 막지 않는다."""
    try:
        conn = _get_conn()
        conn.execute(
            "CREATE TABLE IF NOT EXISTS conversion_events ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, event_date TEXT, event_type TEXT, "
            "detail TEXT DEFAULT '', source TEXT DEFAULT '', session_hash TEXT DEFAULT '', "
            "created_at TEXT DEFAULT '')"
        )
        conn.execute(
            "INSERT INTO conversion_events (event_date, event_type, detail, source, session_hash, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (_today_str(), str(event_type)[:40], str(detail or "")[:80],
             st.session_state.get("_visit_source", "직접 방문"),
             _analytics_session_hash(),
             _now_kst().strftime("%Y-%m-%d %H:%M")),
        )
        conn.commit()
        conn.close()
        return True
    except Exception:
        return False


def get_admin_emails():
    raw = _system_get("admin_emails") or ",".join(DEFAULT_ADMIN_EMAILS)
    emails = [e.strip().lower() for e in raw.split(",") if e.strip()]
    return emails if emails else [e.lower() for e in DEFAULT_ADMIN_EMAILS]


def set_admin_emails(email_list_str):
    cleaned = [e.strip().lower() for e in re.split(r"[,\n;]+", email_list_str or "") if e.strip()]
    if not cleaned:
        cleaned = [e.lower() for e in DEFAULT_ADMIN_EMAILS]
    _system_set("admin_emails", ",".join(cleaned))
    return cleaned


def _ensure_user_row(email):
    norm_email = (email or "").strip().lower()
    if not norm_email:
        return None
    today = _today_str()
    conn = _get_conn()
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE email=?", (norm_email,))
    row = c.fetchone()
    if not row or not (row["joined_at"] or ""):
        conn.close()
        _restore_member_from_remote(norm_email)
        conn = _get_conn(); c = conn.cursor()
        c.execute("SELECT * FROM users WHERE email=?", (norm_email,))
        row = c.fetchone()
    if not row:
        c.execute(
            """INSERT INTO users
               (email, usage_count, is_subscribed, last_usage_date, plan_tier, chat_limit, purchased_ebooks, password_hash)
               VALUES (?, 0, 0, ?, 'FREE', ?, '', '')""",
            (norm_email, today, FREE_CHAT_LIMIT),
        )
        conn.commit()
        c.execute("SELECT * FROM users WHERE email=?", (norm_email,))
        row = c.fetchone()
    elif (row["last_usage_date"] or "") != today:
        c.execute(
            "UPDATE users SET usage_count=0, last_usage_date=? WHERE email=?",
            (today, norm_email),
        )
        conn.commit()
        c.execute("SELECT * FROM users WHERE email=?", (norm_email,))
        row = c.fetchone()
    conn.close()
    return row


def get_user_record(email):
    norm_email = (email or "").strip().lower()
    today = _today_str()
    if not norm_email:
        if st.session_state.get("session_usage_date") != today:
            st.session_state["session_usage_date"] = today
            st.session_state["free_chat_count"] = 0
        tier, limit, sub = _tier_defaults(st.session_state.get("session_plan_tier", "FREE"))
        used = int(st.session_state.get("free_chat_count", 0) or 0)
        ebooks = list(st.session_state.get("session_purchased_ebooks") or [])
        sess_pw = st.session_state.get("session_password_hash", "")
        return {
            "email": "",
            "usage_count": used,
            "is_subscribed": sub,
            "plan_tier": tier,
            "chat_limit": limit,
            "purchased_ebooks": ebooks,
            "password_hash": sess_pw,
            "has_password": bool(sess_pw),
            "is_member": False,
            "member_name": "",
            "member_phone": "",
            "joined_at": "",
            "privacy_consent_at": "",
            "marketing_consent": 0,
            "marketing_consent_at": "",
            "marketing_withdrawn_at": "",
            "terms_consent_at": "", "age14_confirmed_at": "",
            "marketing_email_consent": 0, "marketing_sms_consent": 0,
        }

    row = _ensure_user_row(norm_email)
    ebooks = [x.strip() for x in (row["purchased_ebooks"] or "").split(",") if x.strip()]
    if int(row["ebook1"] or 0) == 1 and "전자책.pdf" not in ebooks:
        ebooks.append("전자책.pdf")
    if int(row["ebook2"] or 0) == 1 and "전자책-1.pdf" not in ebooks:
        ebooks.append("전자책-1.pdf")
    pw_hash = row["password_hash"] or ""
    tier = (row["plan_tier"] or "FREE").upper()
    _, default_lim, _ = _tier_defaults(tier)
    chat_limit = int(row["chat_limit"] or default_lim)
    return {
        "email": row["email"],
        "usage_count": int(row["usage_count"] or 0),
        "is_subscribed": int(row["is_subscribed"] or 0),
        "plan_tier": tier,
        "chat_limit": chat_limit,
        "purchased_ebooks": ebooks,
        "password_hash": pw_hash,
        "has_password": bool(pw_hash),
        "is_member": bool((row["joined_at"] or "") and (row["privacy_consent_at"] or "") and pw_hash),
        "member_name": row["member_name"] or "",
        "member_phone": row["member_phone"] or "",
        "joined_at": row["joined_at"] or "",
        "privacy_consent_at": row["privacy_consent_at"] or "",
        "marketing_consent": int(row["marketing_consent"] or 0),
        "marketing_consent_at": row["marketing_consent_at"] or "",
        "marketing_withdrawn_at": row["marketing_withdrawn_at"] or "",
        "terms_consent_at": (row["terms_consent_at"] or "") if "terms_consent_at" in row.keys() else "",
        "age14_confirmed_at": (row["age14_confirmed_at"] or "") if "age14_confirmed_at" in row.keys() else "",
        "marketing_email_consent": int(row["marketing_email_consent"] or 0) if "marketing_email_consent" in row.keys() else 0,
        "marketing_sms_consent": int(row["marketing_sms_consent"] or 0) if "marketing_sms_consent" in row.keys() else 0,
    }


def set_user_password(email, raw_password):
    norm_email = (email or "").strip().lower()
    pw_hash = hash_password(raw_password)
    if not norm_email:
        st.session_state["session_password_hash"] = pw_hash
        return True
    _ensure_user_row(norm_email)
    conn = _get_conn()
    c = conn.cursor()
    c.execute("UPDATE users SET password_hash=?, last_active=CURRENT_TIMESTAMP WHERE email=?", (pw_hash, norm_email))
    conn.commit()
    conn.close()
    return _sync_member_to_remote(norm_email)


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
    if st.session_state.get("is_admin"):
        return True
    norm_email = (email or "").strip().lower()
    rec = get_user_record(norm_email)
    if not rec["has_password"]:
        return True
    unlocked_set = {x.strip().lower() for x in (st.session_state.get("unlocked_emails") or [])}
    return norm_email in unlocked_set


def mark_user_unlocked(email, unlocked=True):
    norm_email = (email or "").strip().lower()
    unlocked_set = {x.strip().lower() for x in (st.session_state.get("unlocked_emails") or [])}
    if unlocked:
        unlocked_set.add(norm_email)
    else:
        unlocked_set.discard(norm_email)
    st.session_state["unlocked_emails"] = sorted(unlocked_set)


def _member_row(email):
    """계정을 새로 만들지 않고 회원 행만 조회한다(단순 조회가 회원을 만들지 않도록)."""
    norm_email = (email or "").strip().lower()
    if not norm_email:
        return None
    row = None
    for _attempt in range(2):
        conn = _get_conn()
        try:
            row = conn.execute("SELECT * FROM users WHERE email=?", (norm_email,)).fetchone()
        except Exception:
            row = None
        conn.close()
        if row and "joined_at" in row.keys() and (row["joined_at"] or ""):
            break
        if _attempt == 0 and _restore_member_from_remote(norm_email):
            continue
        break
    return row


def is_member_account(email):
    """회원 기준: 가입 완료 시각·개인정보 필수 동의·비밀번호가 모두 있는 계정."""
    row = _member_row(email)
    if not row:
        return False
    keys = row.keys()
    return bool(
        ("joined_at" in keys and (row["joined_at"] or ""))
        and ("privacy_consent_at" in keys and (row["privacy_consent_at"] or ""))
        and (row["password_hash"] or "")
    )


def is_current_member(email=None):
    """혜택 적용 기준: 가입 완료 회원이면서 현재 세션에서 비밀번호 인증까지 마친 상태."""
    norm_email = (email if email is not None else st.session_state.get("email", "") or "").strip().lower()
    session_email = (st.session_state.get("email", "") or "").strip().lower()
    return bool(norm_email and norm_email == session_email and is_member_account(norm_email) and is_user_unlocked(norm_email))


def member_discounted_price(price, email=None):
    price = int(price or 0)
    if is_current_member(email):
        return int(round(price * (1 - MEMBER_CONSULT_DISCOUNT_RATE)))
    return price


def save_member_profile(email=None):
    """현재 명식을 가입 완료 회원 계정에 저장한다."""
    norm_email = (email if email is not None else st.session_state.get("email", "") or "").strip().lower()
    if not is_current_member(norm_email):
        return False
    payload = {
        "profile_pillars": st.session_state.get("profile_pillars") or "",
        "profile_row": st.session_state.get("profile_row") or {},
        "profile_meta": st.session_state.get("profile_meta") or {},
    }
    if not payload["profile_pillars"] and not payload["profile_row"].get("day_stem"):
        return False
    conn = _get_conn()
    conn.execute(
        "UPDATE users SET saved_profile_json=?, last_active=CURRENT_TIMESTAMP WHERE email=?",
        (json.dumps(payload, ensure_ascii=False), norm_email),
    )
    conn.commit(); conn.close()
    return _sync_member_to_remote(norm_email)


def load_member_profile(email=None):
    """회원 계정에 저장된 명식을 현재 세션으로 불러온다."""
    norm_email = (email if email is not None else st.session_state.get("email", "") or "").strip().lower()
    if not is_current_member(norm_email):
        return False
    row = _member_row(norm_email)
    raw = (row["saved_profile_json"] or "") if row and "saved_profile_json" in row.keys() else ""
    if not raw:
        return False
    try:
        data = json.loads(raw)
    except Exception:
        return False
    if not isinstance(data, dict):
        return False
    pillars = data.get("profile_pillars") or ""
    profile_row = data.get("profile_row") if isinstance(data.get("profile_row"), dict) else {}
    profile_meta = data.get("profile_meta") if isinstance(data.get("profile_meta"), dict) else {}
    if not pillars and not profile_row.get("day_stem"):
        return False
    st.session_state.profile_pillars = pillars
    st.session_state.profile_row = profile_row
    st.session_state.profile_meta = profile_meta
    return True


def register_member(email, raw_password, name, phone, privacy_consent, marketing_consent=False,
                    terms_consent=False, age14_confirmed=False,
                    marketing_email_consent=None, marketing_sms_consent=None):
    """무료 회원가입. 약관·개인정보 필수 동의와 만 14세 확인이 없으면 회원으로 만들지 않는다.
    마케팅은 이메일/문자 채널별 선택 동의로 분리 저장한다."""
    norm_email = (email or "").strip().lower()
    pw = (raw_password or "").strip()
    if marketing_email_consent is None:
        marketing_email_consent = bool(marketing_consent)
    if marketing_sms_consent is None:
        marketing_sms_consent = bool(marketing_consent)
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", norm_email):
        return False, "올바른 이메일 주소를 입력해 주세요."
    if len(pw) < 6:
        return False, "비밀번호는 6자 이상으로 입력해 주세요."
    if not age14_confirmed:
        return False, "만 14세 이상만 회원가입할 수 있습니다. 만 14세 미만은 법정대리인 동의가 필요하므로 가입을 진행하지 않습니다."
    if not terms_consent:
        return False, "이용약관에 동의해야 회원가입을 완료할 수 있습니다. 동의하지 않아도 비회원으로 이용할 수 있습니다."
    if not privacy_consent:
        return False, "개인정보 수집·이용 필수 동의에 체크해야 회원가입을 완료할 수 있습니다. 동의하지 않아도 비회원으로 이용할 수 있습니다."
    existing = _member_row(norm_email)
    if existing and is_member_account(norm_email):
        _sync_member_to_remote(norm_email)
        return False, "이미 가입 완료된 회원입니다. 아래 회원 로그인으로 들어와 주세요."
    if existing and (existing["password_hash"] or "") and hash_password(pw) != existing["password_hash"]:
        return False, "이미 비밀번호가 등록된 계정입니다. 기존 비밀번호로 로그인하거나 같은 비밀번호로 가입을 완료해 주세요."
    _ensure_user_row(norm_email)
    now = _now_kst().strftime("%Y-%m-%d %H:%M:%S")
    any_marketing = bool(marketing_email_consent or marketing_sms_consent)
    conn = _get_conn(); _ensure_users_table(conn)
    conn.execute(
        """UPDATE users SET password_hash=?, member_name=?, member_phone=?, joined_at=?,
               privacy_consent_at=?, privacy_consent_version=?,
               terms_consent_at=?, terms_consent_version=?, age14_confirmed_at=?,
               marketing_consent=?, marketing_consent_at=?, marketing_withdrawn_at='',
               marketing_email_consent=?, marketing_email_consent_at=?,
               marketing_sms_consent=?, marketing_sms_consent_at=?,
               marketing_consent_version=?, last_active=CURRENT_TIMESTAMP
           WHERE email=?""",
        (hash_password(pw), (name or "").strip()[:50], (phone or "").strip()[:30], now,
         now, MEMBER_CONSENT_VERSION, now, TERMS_VERSION, now,
         1 if any_marketing else 0, now if any_marketing else "",
         1 if marketing_email_consent else 0, now if marketing_email_consent else "",
         1 if marketing_sms_consent else 0, now if marketing_sms_consent else "",
         MEMBER_CONSENT_VERSION, norm_email))
    conn.commit(); conn.close()
    st.session_state.email = norm_email
    check_admin(norm_email)
    mark_user_unlocked(norm_email, True)
    if not _sync_member_to_remote(norm_email):
        return False, "회원가입은 접수됐지만 영구 저장에 실패했습니다. 잠시 뒤 같은 이메일로 다시 가입 완료를 눌러 주세요."
    save_member_profile(norm_email)
    load_member_profile(norm_email)
    log_conversion("회원가입 완료", "마케팅 동의" if any_marketing else "마케팅 미동의")
    return True, "무료 회원가입이 완료됐습니다. 유료 구독(PLUS·PRO)과는 별개이며, 명식 저장·개인화 오늘운세·상담 10% 할인/우선·전자책 회원 맛보기 혜택이 적용됩니다."


def login_member(email, raw_password):
    norm_email = (email or "").strip().lower()
    if not is_member_account(norm_email):
        return False, "가입 완료된 회원이 아닙니다. 먼저 회원가입을 완료해 주세요."
    ok, msg = verify_user_password(norm_email, raw_password)
    if not ok:
        return False, msg
    st.session_state.email = norm_email
    check_admin(norm_email)
    mark_user_unlocked(norm_email, True)
    loaded = load_member_profile(norm_email)
    return True, "회원 로그인 완료" + (" · 저장된 명식을 불러왔습니다." if loaded else " · 명식을 등록하면 계정에 저장됩니다.")


def update_marketing_consent(consent=None, email_consent=None, sms_consent=None):
    """마케팅 수신 동의/철회(채널별). 동의한 채널로만 마케팅 활용 대상이 된다."""
    norm_email = (st.session_state.get("email", "") or "").strip().lower()
    if not is_current_member(norm_email):
        return False, "회원 로그인 후에만 마케팅 동의를 바꿀 수 있습니다."
    rec = get_user_record(norm_email)
    if email_consent is None:
        email_consent = bool(consent) if consent is not None else bool(rec.get("marketing_email_consent"))
    if sms_consent is None:
        sms_consent = bool(consent) if consent is not None else bool(rec.get("marketing_sms_consent"))
    now = _now_kst().strftime("%Y-%m-%d %H:%M:%S")
    any_marketing = bool(email_consent or sms_consent)
    conn = _get_conn(); _ensure_users_table(conn)
    conn.execute(
        """UPDATE users SET marketing_consent=?, marketing_consent_at=?,
           marketing_withdrawn_at=?, marketing_email_consent=?,
           marketing_email_consent_at=?, marketing_sms_consent=?,
           marketing_sms_consent_at=?, marketing_consent_version=?
           WHERE email=?""",
        (1 if any_marketing else 0,
         now if any_marketing else (rec.get("marketing_consent_at") or ""),
         "" if any_marketing else now,
         1 if email_consent else 0, now if email_consent else "",
         1 if sms_consent else 0, now if sms_consent else "",
         MEMBER_CONSENT_VERSION, norm_email))
    conn.commit(); conn.close()
    if not _sync_member_to_remote(norm_email):
        return False, "동의 상태는 저장됐지만 영구 저장에 실패했습니다. 잠시 뒤 다시 저장해 주세요."
    channels = "·".join([c for c, on in (("이메일", email_consent), ("문자", sms_consent)) if on]) or "없음"
    return True, f"마케팅 수신 동의 채널을 저장했습니다: {channels}. 동의하지 않은 채널로는 광고성 안내를 보내지 않습니다."


def list_marketing_members():
    """마케팅 활용 가능 회원만 반환한다: 가입 완료 + 필수 동의 + 마케팅 동의 유지."""
    _restore_all_members_from_remote()
    conn = _get_conn()
    try:
        rows = conn.execute(
            """SELECT email, member_name, member_phone, joined_at, marketing_consent_at,
                      COALESCE(marketing_email_consent,0) AS marketing_email_consent,
                      COALESCE(marketing_sms_consent,0) AS marketing_sms_consent
               FROM users
               WHERE COALESCE(joined_at,'')<>'' AND COALESCE(privacy_consent_at,'')<>''
                 AND COALESCE(password_hash,'')<>'' AND COALESCE(marketing_consent,0)=1
               ORDER BY marketing_consent_at DESC, email"""
        ).fetchall()
        result = [dict(r) for r in rows]
    except Exception:
        result = []
    conn.close()
    return result


def set_user_subscription(email, plan_tier="PLUS", unlock_ebooks=None, clear_ebooks=False):
    tier, limit, is_sub = _tier_defaults(plan_tier)
    norm_email = (email or "").strip().lower()
    today = _today_str()

    if not norm_email:
        st.session_state["session_plan_tier"] = tier
        st.session_state["demo_subscribed"] = bool(is_sub)
        if clear_ebooks:
            st.session_state["session_purchased_ebooks"] = []
        elif unlock_ebooks:
            cur_eb = set(st.session_state.get("session_purchased_ebooks") or [])
            _new_eb = set(unlock_ebooks) - cur_eb
            cur_eb.update(unlock_ebooks)
            st.session_state["session_purchased_ebooks"] = sorted(cur_eb)
            for _eb in sorted(_new_eb):
                log_conversion("전자책 구입", _eb)
        return True

    _ensure_user_row(norm_email)
    rec = get_user_record(norm_email)
    eb_set = set() if clear_ebooks else set(rec["purchased_ebooks"])
    _new_eb = set()
    if unlock_ebooks and not clear_ebooks:
        _new_eb = set(unlock_ebooks) - eb_set
        eb_set.update(unlock_ebooks)

    eb1 = 1 if "전자책.pdf" in eb_set else 0
    eb2 = 1 if "전자책-1.pdf" in eb_set else 0

    conn = _get_conn()
    c = conn.cursor()
    if is_sub:
        c.execute(
            """UPDATE users
               SET is_subscribed=?, plan_tier=?, chat_limit=?, purchased_ebooks=?, ebook1=?, ebook2=?,
                   subscription_start=COALESCE(NULLIF(subscription_start,''), ?), last_active=CURRENT_TIMESTAMP
               WHERE email=?""",
            (is_sub, tier, limit, ",".join(sorted(eb_set)), eb1, eb2, today, norm_email),
        )
    else:
        c.execute(
            """UPDATE users
               SET is_subscribed=0, plan_tier='FREE', chat_limit=?, purchased_ebooks=?, ebook1=?, ebook2=?,
                   last_active=CURRENT_TIMESTAMP
               WHERE email=?""",
            (FREE_CHAT_LIMIT, ",".join(sorted(eb_set)), eb1, eb2, norm_email),
        )
    conn.commit()
    conn.close()
    synced = _sync_member_to_remote(norm_email)
    for _eb in sorted(_new_eb):
        log_conversion("전자책 구입", _eb)
    return synced


def cancel_user_subscription_with_password(email, raw_password, revoke_ebooks=False):
    ok, msg = verify_user_password(email, raw_password)
    if not ok:
        return False, msg
    set_user_subscription(email, "FREE", clear_ebooks=revoke_ebooks)
    mark_user_unlocked(email, False)
    return True, "비밀번호 확인이 완료되어 구독이 정상적으로 해지(FREE 등급 전환)되었습니다."


def is_ebook_purchased(email, ebook_name):
    if st.session_state.get("is_admin"):
        return True
    if not is_user_unlocked(email):
        return False
    rec = get_user_record(email)
    if rec["plan_tier"] == "PRO":
        return True
    return ebook_name in rec["purchased_ebooks"]


def check_user(email, action="check"):
    norm_email = (email or "").strip().lower()
    today = _today_str()
    rec = get_user_record(norm_email)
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
        if tier != "PRO" and used >= limit:
            return False
        if norm_email:
            _ensure_user_row(norm_email)
            conn = _get_conn()
            c = conn.cursor()
            c.execute(
                "UPDATE users SET usage_count = usage_count + 1, last_usage_date=?, last_active=CURRENT_TIMESTAMP WHERE email=?",
                (today, norm_email),
            )
            conn.commit()
            conn.close()
        else:
            st.session_state["session_usage_date"] = today
            st.session_state["free_chat_count"] = used + 1
        return True

    return True


def _save_saju_persistence():
    try:
        payload = {
            "profile_pillars": st.session_state.get("profile_pillars") or "",
            "profile_row": st.session_state.get("profile_row") or {},
            "profile_meta": st.session_state.get("profile_meta") or {},
        }
        with open(SAVED_SAJU_FILE, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def _load_saju_persistence():
    for path in (SAVED_SAJU_FILE, SESSION_SAJU_FILE):
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if not isinstance(data, dict):
                    continue
                pillars = data.get("profile_pillars") or ""
                row = data.get("profile_row")
                meta = data.get("profile_meta")
                if pillars or (isinstance(row, dict) and row.get("day_stem")):
                    return (
                        pillars,
                        row if isinstance(row, dict) else {},
                        meta if isinstance(meta, dict) else {},
                    )
            except Exception:
                pass
    return "", {}, {}


def _get_secret_api_key():
    for key_name in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY"):
        try:
            if key_name in st.secrets and st.secrets[key_name]:
                return str(st.secrets[key_name]).strip()
        except Exception:
            pass
        env_val = os.environ.get(key_name, "").strip()
        if env_val:
            return env_val
    return ""


def init_state():
    persisted_pillars, persisted_row, persisted_meta = _load_saju_persistence()
    defaults = {
        "page": "home",
        "chat": [],
        "profile_pillars": persisted_pillars,
        "profile_row": persisted_row,
        "profile_meta": persisted_meta,
        "api_key": _get_secret_api_key(),
        "ai_result": "",
        "email": "",
        "is_admin": False,
        "ebook_chapter_idx": None,
        "free_chat_count": 0,
        "session_usage_date": _today_str(),
        "demo_subscribed": False,
        "session_plan_tier": "FREE",
        "session_purchased_ebooks": [],
        "session_password_hash": "",
        "unlocked_emails": [],
        "selected_plan_notice": None,
        "selected_ebook_notice": None,
        "redirect_reason": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

    if not isinstance(st.session_state.profile_row, dict):
        st.session_state.profile_row = {}
    if not isinstance(st.session_state.profile_meta, dict):
        st.session_state.profile_meta = {}

    _restore_auth_from_query()
    if st.session_state.email:
        check_admin(st.session_state.email)

    # 유입 출처: 처음 들어올 때 한 번만 잡는다 (utm_source 우선, 없으면 referrer)
    if not st.session_state.get("_visit_source"):
        _utm = st.query_params.get("utm_source", "")
        _referrer = ""
        try:
            _headers = st.context.headers
            _referrer = _headers.get("Referer", "") or _headers.get("referer", "")
        except Exception:
            _referrer = ""
        st.session_state["_visit_source"] = classify_visit_source(_utm, _referrer)
        st.session_state["_visit_utm_medium"] = str(st.query_params.get("utm_medium", ""))[:30]
        st.session_state["_visit_utm_campaign"] = str(st.query_params.get("utm_campaign", ""))[:50]

    qp_tab = st.query_params.get("tab", None)
    _qp_tti = st.query_params.get("tti", None)
    if _qp_tti and str(_qp_tti)[:10]:
        st.session_state["tti2027_animal"] = str(_qp_tti)[:10]
    if qp_tab in VALID_TABS:
        st.session_state.page = qp_tab
        st.query_params.clear()
    elif st.query_params.get("utm_source") or st.query_params.get("auth"):
        st.query_params.clear()


def go(page):
    st.session_state.page = page if page in VALID_TABS else "home"
    st.rerun()


def check_admin(email):
    norm = (email or "").strip().lower()
    st.session_state.is_admin = bool(norm and norm in get_admin_emails())


# --- 탭 이동(전체 새로고침) 후에도 로그인 유지: 서명 토큰 ---
# 하단 내비는 ?tab= 링크 전체 새로고침이라 Streamlit 세션이 새로 생기고
# email/is_admin/unlocked가 사라졌다(관리자 PRO인데 AI분석 블라인드 버그).
# 이메일+잠금해제 여부+만료를 HMAC 서명해 링크에 실어 보내고, 새 세션에서
# 서명을 검증해 복원한다. 서명 없이는 위조 불가(평문 이메일 파라미터 금지).
_AUTH_SECRET_CACHE = {"v": ""}


def _auth_secret():
    if _AUTH_SECRET_CACHE["v"]:
        return _AUTH_SECRET_CACHE["v"]
    secret = (os.environ.get("AUTH_TOKEN_SECRET") or "").strip()
    if not secret:
        secret = (_system_get("auth_token_secret") or "").strip()
    if not secret:
        secret = uuid.uuid4().hex + uuid.uuid4().hex
        _system_set("auth_token_secret", secret)
    _AUTH_SECRET_CACHE["v"] = secret
    return secret


def _make_auth_token(email, unlocked):
    norm = (email or "").strip().lower()
    if not norm:
        return ""
    exp = int(_epoch_time.time()) + 30 * 24 * 3600
    payload = f"{norm}|{1 if unlocked else 0}|{exp}"
    sig = hmac.new(_auth_secret().encode(), payload.encode(), hashlib.sha256).hexdigest()[:32]
    body = base64.urlsafe_b64encode(payload.encode()).decode().rstrip("=")
    return f"{body}.{sig}"


def _auth_qs():
    """현재 로그인 상태를 실은 쿼리 조각('&auth=...'). 비로그인이면 ''."""
    email = st.session_state.get("email", "") or ""
    if not email or st.session_state.get("_logged_out"):
        return ""
    unlocked = is_user_unlocked(email)
    token = _make_auth_token(email, unlocked)
    return f"&auth={token}" if token else ""


def _restore_auth_from_query():
    """새 세션에서 auth 토큰을 검증해 email/is_admin/unlocked를 복원."""
    if st.session_state.get("email") or st.session_state.get("_logged_out"):
        return
    token = str(st.query_params.get("auth", "") or "")
    if "." not in token:
        return
    body, sig = token.rsplit(".", 1)
    try:
        payload = base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)).decode()
        email, unlocked_flag, exp = payload.rsplit("|", 2)
        if int(exp) < int(_epoch_time.time()):
            return
    except Exception:
        return
    expect = hmac.new(_auth_secret().encode(), payload.encode(), hashlib.sha256).hexdigest()[:32]
    if not hmac.compare_digest(sig, expect):
        return
    norm = email.strip().lower()
    if not norm:
        return
    st.session_state.email = norm
    check_admin(norm)
    if unlocked_flag == "1":
        mark_user_unlocked(norm, True)


def _pending_subscription_plan(email):
    """이 이메일의 승인 대기 중 유료 신청 플랜(없으면 '')."""
    norm = (email or "").strip().lower()
    if not norm:
        return ""
    for r in list_subscription_requests():
        if (r.get("email") or "").strip().lower() == norm and (r.get("status") or "") != "승인":
            return r.get("plan") or ""
    return ""


def _subscription_status(email):
    """(상태 제목, 다음 행동 안내). 관리자 본인은 승인 없이 PRO 유료 활성."""
    norm = (email or "").strip().lower()
    if not norm:
        return "로그인 전", "무료 회원가입 후 로그인하거나, 구독 등록 이메일을 불러오세요."
    if norm in get_admin_emails():
        return "관리자 · 유료 활성 (PRO)", "관리자 본인 계정이라 승인·결제 없이 PRO 전체 기능이 열려 있습니다. AI PRO 분석에서 상세 리포트를 바로 보실 수 있습니다."
    rec = get_user_record(norm)
    tier = rec.get("plan_tier") or "FREE"
    if tier in ("PLUS", "PRO"):
        if is_user_unlocked(norm):
            return f"유료 활성 ({tier})", "유료 기능이 열려 있습니다. AI PRO 분석에서 상세 리포트를 보실 수 있습니다."
        return f"유료 등록됨 · 잠금 상태 ({tier})", "아래에서 고객 비밀번호를 입력해 잠금을 해제하면 유료 기능이 열립니다."
    pending = _pending_subscription_plan(norm)
    if pending:
        return f"유료 신청 대기 ({pending})", "신청은 접수됐습니다. 결제·입금 확인 후 관리자 승인되면 유료로 바뀝니다. 아직 결제 전이면 아래 유료 구독 요청·결제 안내를 확인하세요."
    return "무료 회원 (FREE)", "이메일 불러오기는 계정 확인만 하며 유료로 바뀌지 않습니다. 유료 이용은 아래 '유료 구독 요청하기' 신청 후 결제·입금 확인과 관리자 승인이 필요합니다."


def _admin_pin_record():
    """현재 관리자 PIN 해시 레코드를 돌려준다.

    우선순위: 외부 무료 KV(MantleDB — 관리자 페이지에서 변경한 값, 재배포에도
    자동 유지) > system 테이블(로컬 SQLite/Turso) > 환경변수
    (ADMIN_PIN_SALT_B64/ADMIN_PIN_HASH_B64) > 코드 기본값.
    외부 KV에 아직 없고 로컬에만 있으면 조회 시 자동으로 이전한다.
    평문 비밀번호는 어디에도 저장하지 않는다.
    """
    remote = _pin_remote_get()
    if isinstance(remote, dict):
        return {
            "salt": remote["salt"],
            "hash": remote["hash"],
            "iterations": int(remote.get("iterations") or ADMIN_PIN_ITERATIONS),
            "source": "kv",
        }
    try:
        raw = _system_get("admin_pin_record")
        if raw:
            rec = json.loads(raw)
            if rec.get("salt") and rec.get("hash"):
                local = {
                    "salt": rec["salt"],
                    "hash": rec["hash"],
                    "iterations": int(rec.get("iterations") or ADMIN_PIN_ITERATIONS),
                    "source": "turso" if _turso_config() else "db",
                }
                if remote is None:
                    # 외부 KV가 비어 있으면 로컬 변경값을 자동으로 이전해 영구화한다
                    _pin_remote_set(local)
                return local
    except Exception:
        pass
    env_salt = (os.environ.get("ADMIN_PIN_SALT_B64") or "").strip()
    env_hash = (os.environ.get("ADMIN_PIN_HASH_B64") or "").strip()
    if env_salt and env_hash:
        try:
            env_iter = int(os.environ.get("ADMIN_PIN_ITERATIONS") or ADMIN_PIN_ITERATIONS)
        except Exception:
            env_iter = ADMIN_PIN_ITERATIONS
        return {"salt": env_salt, "hash": env_hash, "iterations": env_iter, "source": "env"}
    return {
        "salt": ADMIN_PIN_SALT_B64,
        "hash": ADMIN_PIN_HASH_B64,
        "iterations": ADMIN_PIN_ITERATIONS,
        "source": "default",
    }


def verify_admin_pin(pin):
    pin = (pin or "").strip()
    if len(pin) != 6 or not pin.isdigit():
        return False
    try:
        rec = _admin_pin_record()
        salt = base64.b64decode(rec["salt"])
        expected = base64.b64decode(rec["hash"])
        actual = hashlib.pbkdf2_hmac("sha256", pin.encode(), salt, int(rec["iterations"]))
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def change_admin_pin(current_pin, new_pin):
    """현재 PIN 확인 후 새 PIN 해시를 DB에 저장한다. (성공 여부, 메시지, 레코드) 반환."""
    current_pin = (current_pin or "").strip()
    new_pin = (new_pin or "").strip()
    if len(new_pin) != 6 or not new_pin.isdigit():
        return False, "새 비밀번호는 6자리 숫자로 입력해 주세요.", None
    if not verify_admin_pin(current_pin):
        return False, "현재 비밀번호가 맞지 않습니다.", None
    if new_pin == current_pin:
        return False, "새 비밀번호가 현재 비밀번호와 같습니다. 다른 번호로 정해 주세요.", None
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", new_pin.encode(), salt, ADMIN_PIN_ITERATIONS)
    rec = {
        "salt": base64.b64encode(salt).decode(),
        "hash": base64.b64encode(digest).decode(),
        "iterations": ADMIN_PIN_ITERATIONS,
    }
    remote_ok = _pin_remote_set(rec)
    local_ok = _system_set("admin_pin_record", json.dumps(rec))
    if not remote_ok and not local_ok:
        return False, "비밀번호 저장에 실패했습니다. 잠시 후 다시 시도해 주세요.", None
    # 외부 KV 저장이 일시적으로 실패해도 로컬에 남겨 두고,
    # 다음 관리자 조회 때 자동으로 이전해 영구 저장으로 이어진다.
    return True, "관리자 비밀번호가 변경되었습니다. 자동으로 영구 저장됩니다.", rec


# ==========================================
# [2] 사주 계산 엔진 + 대운 + 바이오리듬/생활 지침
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
    same_pol = POLARITY.get(day_stem, 1) == POLARITY.get(target_char, 1)
    if diff == 0:
        return "비견" if same_pol else "겁재"
    if diff == 1:
        return "식신" if same_pol else "상관"
    if diff == 2:
        return "편재" if same_pol else "정재"
    if diff == 3:
        return "편관" if same_pol else "정관"
    return "편인" if same_pol else "정인"


_KOREA_STD_127_START = datetime(1954, 3, 21, 0, 0)
_KOREA_STD_127_END = datetime(1961, 8, 10, 0, 0)
_KOREA_DST_RANGES = (
    (datetime(1948, 6, 1, 0, 0), datetime(1948, 9, 13, 0, 0)),
    (datetime(1949, 4, 3, 0, 0), datetime(1949, 9, 11, 0, 0)),
    (datetime(1950, 4, 1, 0, 0), datetime(1950, 9, 10, 0, 0)),
    (datetime(1951, 5, 6, 0, 0), datetime(1951, 9, 9, 0, 0)),
    (datetime(1955, 5, 5, 0, 0), datetime(1955, 9, 9, 0, 0)),
    (datetime(1956, 5, 20, 0, 0), datetime(1956, 9, 30, 0, 0)),
    (datetime(1957, 5, 5, 0, 0), datetime(1957, 9, 22, 0, 0)),
    (datetime(1958, 5, 4, 0, 0), datetime(1958, 9, 21, 0, 0)),
    (datetime(1959, 5, 3, 0, 0), datetime(1959, 9, 20, 0, 0)),
    (datetime(1960, 5, 1, 0, 0), datetime(1960, 9, 18, 0, 0)),
    (datetime(1987, 5, 10, 2, 0), datetime(1987, 10, 11, 3, 0)),
    (datetime(1988, 5, 8, 2, 0), datetime(1988, 10, 9, 3, 0)),
)


def _korea_time_correction(birth_date, hr, mn, jasi="joja"):
    """한국 출생 시각 자동 보정 메타데이터를 만든다.

    - 법정 표준시: 1954-03-21 00:00 ~ 1961-08-09 23:59는 동경 127.5°(UTC+8:30)라
      태양시 보정 0분, 그 외는 동경 135°(UTC+9:00) 기준이라 −30분.
    - 역사적 서머타임: 1948~1960년은 00:00→01:00 시작, 종료일 24:00→23:00 종료
      (종료일까지 포함, 다음 날 00:00 미포함). 1987~1988년은 02:00→03:00 시작,
      종료일 03:00→02:00 종료 구간을 정밀 적용.
    """
    dt = datetime(int(birth_date.year), int(birth_date.month), int(birth_date.day), int(hr), int(mn))
    in_127 = _KOREA_STD_127_START <= dt < _KOREA_STD_127_END
    std_min = 0 if in_127 else -30
    in_dst = any(start <= dt < end for start, end in _KOREA_DST_RANGES)
    dst_min = -60 if in_dst else 0
    total_min = std_min + dst_min
    corrected = dt + timedelta(minutes=total_min)
    jasi = "yaja" if jasi == "yaja" else "joja"
    jasi_label = "야자시" if jasi == "yaja" else "조자시(표준)"
    parts = [f"{dt.year}년 127.5° 표준시 0분" if in_127 else "태양시 −30분"]
    if in_dst:
        parts.append("서머타임 −60분")
    date_changed = corrected.date() != dt.date()
    orig_hm = f"{dt.hour:02d}:{dt.minute:02d}"
    corr_hm = f"{corrected.hour:02d}:{corrected.minute:02d}"
    orig_label = f"{dt.month:02d}-{dt.day:02d} {orig_hm}" if date_changed else orig_hm
    corr_label = f"{corrected.month:02d}-{corrected.day:02d} {corr_hm}" if date_changed else corr_hm
    badge = f"출생 {orig_label} → 보정 {corr_label} ({' · '.join(parts)}) · {jasi_label}"
    return {
        "input_dt": dt,
        "corrected_dt": corrected,
        "input_date": dt.strftime("%Y-%m-%d"),
        "input_time": orig_hm,
        "corrected_date": corrected.strftime("%Y-%m-%d"),
        "corrected_time": corr_hm,
        "std_min": std_min,
        "dst_min": dst_min,
        "total_min": total_min,
        "in_127_period": in_127,
        "in_dst_period": in_dst,
        "jasi": jasi,
        "jasi_label": jasi_label,
        "date_changed": date_changed,
        "parts": parts,
        "badge": badge,
    }


def _day_gz_for_date(y, m, d):
    _s = Solar.fromYmdHms(int(y), int(m), int(d), 12, 0, 0)
    return (_s.getLunar().getEightChar().getDay() or "甲子").strip()


def calculate_chart(birth_date, birth_time, jasi="joja"):
    jasi = "yaja" if jasi == "yaja" else "joja"
    has_time = isinstance(birth_time, time)
    hr = birth_time.hour if has_time else 12
    mn = birth_time.minute if has_time else 0
    solar = Solar.fromYmdHms(birth_date.year, birth_date.month, birth_date.day, hr, mn, 0)
    lunar = solar.getLunar()
    bazi = lunar.getEightChar()

    yr_gz = (bazi.getYear() or "甲子").strip()
    mo_gz = (bazi.getMonth() or "甲子").strip()
    dy_gz = (bazi.getDay() or "甲子").strip()
    tc = _korea_time_correction(birth_date, hr, mn, jasi) if has_time else None
    corrected = tc["corrected_dt"] if tc else datetime(birth_date.year, birth_date.month, birth_date.day, hr, mn)
    hour_branch_idx = ((corrected.hour + 1) // 2) % 12
    hour_base_gz = dy_gz
    if tc and jasi == "yaja" and corrected.hour == 23:
        # 야자시: 보정 후 23시대는 보정된 날짜의 일주를 유지하고,
        # 시천간은 다음 날 일간 기준 자시 천간으로 계산한다.
        dy_gz = _day_gz_for_date(corrected.year, corrected.month, corrected.day)
        _next = corrected + timedelta(days=1)
        hour_base_gz = _day_gz_for_date(_next.year, _next.month, _next.day)
    day_stem_idx = STEMS.index(hour_base_gz[0]) if hour_base_gz and hour_base_gz[0] in STEMS else 0
    hour_stem_idx = ((day_stem_idx % 5) * 2 + hour_branch_idx) % 10
    tm_gz = STEMS[hour_stem_idx] + BRANCHES[hour_branch_idx]

    tc_out = {k: v for k, v in tc.items() if k not in ("input_dt", "corrected_dt")} if tc else None
    row = {
        "year_stem": yr_gz[0],
        "year_branch": yr_gz[1] if len(yr_gz) > 1 else "子",
        "month_stem": mo_gz[0],
        "month_branch": mo_gz[1] if len(mo_gz) > 1 else "子",
        "day_stem": dy_gz[0],
        "day_branch": dy_gz[1] if len(dy_gz) > 1 else "子",
        "hour_stem": tm_gz[0],
        "hour_branch": tm_gz[1] if len(tm_gz) > 1 else "子",
        "birth_year": birth_date.year,
        "birth_month": birth_date.month,
        "birth_day": birth_date.day,
        "day_master": dy_gz[0],
        "jasi": jasi,
        "time_correction": tc_out,
    }
    pillars = f"{yr_gz} {mo_gz} {dy_gz} {tm_gz}"
    return row, pillars


def _estimate_dayun_start_age(row, birth_hour=12, birth_minute=0, forward=True):
    try:
        solar = Solar.fromYmdHms(
            int(row["birth_year"]),
            int(row["birth_month"]),
            int(row["birth_day"]),
            int(birth_hour),
            int(birth_minute),
            0,
        )
        lunar = solar.getLunar()
        jie_qi = lunar.getNextJieQi() if forward else lunar.getPrevJieQi()
        if jie_qi and jie_qi.getSolar():
            jq_solar = jie_qi.getSolar()
            dt_birth = datetime(
                int(row["birth_year"]),
                int(row["birth_month"]),
                int(row["birth_day"]),
                int(birth_hour),
                int(birth_minute),
            )
            dt_jq = datetime(
                jq_solar.getYear(),
                jq_solar.getMonth(),
                jq_solar.getDay(),
                jq_solar.getHour(),
                jq_solar.getMinute(),
            )
            diff_hours = abs((dt_jq - dt_birth).total_seconds()) / 3600.0
            start_age = max(1, int(round(diff_hours / 72.0)))
            return min(10, start_age)
    except Exception:
        pass
    return 5


def compute_dayun(row, birth_year, gender, birth_hour=12, birth_minute=0):
    ys_i = STEMS.index(row["year_stem"]) if row.get("year_stem") in STEMS else 0
    ms_i = STEMS.index(row["month_stem"]) if row.get("month_stem") in STEMS else 0
    mb_i = BRANCHES.index(row["month_branch"]) if row.get("month_branch") in BRANCHES else 0
    yang_year = ys_i % 2 == 0
    is_male = gender == "남"
    forward = (yang_year and is_male) or ((not yang_year) and (not is_male))
    step = 1 if forward else -1
    base_age = _estimate_dayun_start_age(row, birth_hour=birth_hour, birth_minute=birth_minute, forward=forward)

    dayun = []
    for i in range(8):
        s = (ms_i + step * (i + 1)) % 10
        b = (mb_i + step * (i + 1)) % 12
        sa = base_age + i * 10
        ganzhi_str = STEMS[s] + BRANCHES[b]
        hangul_str = STEM_HANGUL[STEMS[s]] + BRANCH_HANGUL[BRANCHES[b]]
        dayun.append(
            {
                "ganzhi": ganzhi_str,
                "hangul": hangul_str,
                "start_age": int(sa),
                "end_age": int(sa) + 9,
                "start_year": int(birth_year) + int(sa),
            }
        )
    return dayun, forward


def get_seun_list(center_year=None):
    yr_base = int(center_year or _now_kst().year)
    result = []
    for y in range(yr_base - 1, yr_base + 4):
        try:
            gz = Solar.fromYmdHms(y, 6, 15, 12, 0, 0).getLunar().getEightChar().getYear()
            hg = (STEM_HANGUL.get(gz[0], "") + BRANCH_HANGUL.get(gz[1], "")) if len(gz) >= 2 else ""
        except Exception:
            gz, hg = "", ""
        result.append({"year": y, "ganzhi": gz, "hangul": hg})
    return result


def get_daily_fortune(day_master, row=None):
    now = _now_kst()
    today_solar = Solar.fromYmdHms(now.year, now.month, now.day, 12, 0, 0)
    today_ganzhi = (today_solar.getLunar().getEightChar().getDay() or "甲子").strip()
    today_stem = today_ganzhi[0] if today_ganzhi else "甲"

    dm_stem = day_master if day_master in ELEMENT else "甲"
    dm_elem = ELEMENT.get(dm_stem, "토")
    order_elem = ["목", "화", "토", "금", "수"]
    t_elem0 = ELEMENT.get(today_stem, "토")
    rel0 = (order_elem.index(t_elem0) - order_elem.index(dm_elem) + 5) % 5
    ten_god = {0:"비견",1:"식상",2:"재성",3:"관성",4:"인성"}[rel0]
    theme_map = {"비견":"주체·경쟁","식상":"성장·표현","재성":"결실·재물","관성":"책임·결단","인성":"안정·휴식"}
    desc_map = {
        "비견": f"오늘은 {dm_stem}({dm_elem}) 일간에게 비견의 기운이 흐르는 날이에요. 내 주관을 확실히 세우고 독립적인 결정을 내리기 좋아요. 다만 주변과의 페이스 조절은 잊지 마세요.",
        "식상": f"오늘은 {dm_stem}({dm_elem}) 일간에게 식상의 기운이 가득해요. 마음속 아이디어를 세상 밖으로 꺼내보기 좋은 날이에요.",
        "재성": f"오늘은 {dm_stem}({dm_elem}) 일간에게 재성의 기운이 흐릅니다. 미뤄둔 일을 정리하고 결실을 챙기기 좋은 날이에요.",
        "관성": f"오늘은 {dm_stem}({dm_elem}) 일간에게 관성의 기운이 찾아왔네요. 책임감 있게 행동하고 원칙을 지키는 것이 무기가 되는 날이에요.",
        "인성": f"오늘은 {dm_stem}({dm_elem}) 일간에게 인성의 기운이 머뭅니다. 조급해하지 말고 내실을 다지며 에너지를 채우기 좋은 날이에요.",
    }
    theme = theme_map[ten_god]
    desc = desc_map[ten_god]

    if isinstance(row, dict) and row.get("birth_year") and row.get("birth_month") and row.get("birth_day"):
        try:
            b_date = date(int(row["birth_year"]), int(row["birth_month"]), int(row["birth_day"]))
            elapsed_days = max(1, (now.date() - b_date).days)
        except Exception:
            elapsed_days = 12500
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
    t_elem = ELEMENT.get(today_stem, "토")
    rel = (order.index(t_elem) - order.index(dm_elem) + 5) % 5
    base_score = {4: 91, 1: 87, 2: 84, 0: 80, 3: 75}.get(rel, 80)
    score = min(98, max(65, int(base_score * 0.7 + ((phy + emo + intel + 3) / 6) * 30)))

    weakest_elem = "수"
    if isinstance(row, dict):
        elems = [
            ELEMENT[row[k]]
            for k in ["year_stem", "month_stem", "day_stem", "hour_stem", "year_branch", "month_branch", "day_branch", "hour_branch"]
            if row.get(k) in ELEMENT
        ]
        if elems:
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

    return {
        "theme": theme,
        "desc": desc,
        "score": score,
        "bio": {"신체": phy, "감정": emo, "지성": intel},
        "good": ["내 페이스를 지키며 결정하기", "동료와 역할을 나누기", "작은 시도 시작하기"],
        "bad": ["불필요한 감정 싸움", "남과 비교하며 조급해하기"],
        "today": today_ganzhi,
        "weakest_elem": weakest_elem,
        "lucky": lucky,
        "chart_pts": {"phy": " ".join(pts_phy), "emo": " ".join(pts_emo), "int": " ".join(pts_int)},
    }


# ==========================================
# [3] 사주 원국 심층 분석기
# ==========================================
# --- 명식 심층 분석 엔진 (십성·합충·조후·대운 근거 풀이) ---
JIJANGGAN_BONGI = {"子": "癸", "丑": "己", "寅": "甲", "卯": "乙", "辰": "戊", "巳": "丙",
                   "午": "丁", "未": "己", "申": "庚", "酉": "辛", "戌": "戊", "亥": "壬"}
_SAENG = {"목": "화", "화": "토", "토": "금", "금": "수", "수": "목"}
_GEUK = {"목": "토", "토": "수", "수": "화", "화": "금", "금": "목"}
_GOD_GROUP = {"비견": "비겁", "겁재": "비겁", "식신": "식상", "상관": "식상",
              "편재": "재성", "정재": "재성", "편관": "관성", "정관": "관성",
              "편인": "인성", "정인": "인성"}
_POSITIONS = [("년주", "year_stem", "year_branch"), ("월주", "month_stem", "month_branch"),
              ("일주", "day_stem", "day_branch"), ("시주", "hour_stem", "hour_branch")]


def _elem_counts(row):
    elems = [ELEMENT[row[k]] for _, sk, bk in _POSITIONS for k in (sk, bk) if row.get(k) in ELEMENT]
    return Counter(elems)


def _god_counts(row):
    day_stem = row.get("day_stem", "")
    gods = []
    for label, sk, bk in _POSITIONS:
        if label != "일주" and row.get(sk) in ELEMENT:
            gods.append(_GOD_GROUP.get(get_sipsung_label(day_stem, row[sk]), ""))
        bongi = JIJANGGAN_BONGI.get(row.get(bk, ""), "")
        if bongi:
            gods.append(_GOD_GROUP.get(get_sipsung_label(day_stem, bongi), ""))
    return Counter([g for g in gods if g])


def _strength(row):
    day_stem = row.get("day_stem", "")
    day_elem = ELEMENT.get(day_stem, "")
    month_bongi = JIJANGGAN_BONGI.get(row.get("month_branch", ""), "")
    month_elem = ELEMENT.get(month_bongi, "")
    score = 0
    deukryeong = bool(month_elem and day_elem and (month_elem == day_elem or _SAENG.get(month_elem) == day_elem))
    if deukryeong:
        score += 3
    elif month_elem and _GEUK.get(month_elem) == day_elem:
        score -= 2
    elif month_elem:
        score -= 1
    day_bongi = JIJANGGAN_BONGI.get(row.get("day_branch", ""), "")
    day_branch_elem = ELEMENT.get(day_bongi, "")
    if day_branch_elem and (day_branch_elem == day_elem or _SAENG.get(day_branch_elem) == day_elem):
        score += 2
    gods = _god_counts(row)
    score += gods.get("인성", 0) + gods.get("비겁", 0)
    score -= (gods.get("재성", 0) + gods.get("관성", 0)) * 0.5
    if score >= 5:
        label = "신강(身強)"
    elif score >= 3:
        label = "신강에 가까운 중화(中和)"
    elif score >= 1:
        label = "중화(中和)"
    elif score >= -1:
        label = "신약에 가까운 중화(中和)"
    else:
        label = "신약(身弱)"
    return label, deukryeong, score


def _johu(row):
    counts = _elem_counts(row)
    fire, wood, water, metal, earth = (counts.get(e, 0) for e in ["화", "목", "수", "금", "토"])
    if water == 0 and fire >= 2 and fire + wood >= 4:
        return "조열", "목·화가 강하고 수가 없어 조열한 명식입니다. 열을 식혀 줄 수 기운이 절실합니다."
    if fire == 0 and water + metal >= 4:
        return "한랭", "수·금이 강하고 화가 없어 한랭한 명식입니다. 따뜻하게 데워 줄 화 기운이 필요합니다."
    if water >= 3 and fire <= 1:
        return "습랭", "수 기운이 무거워 습하고 차가운 쪽으로 기울어 있습니다. 화와 토로 말려 주는 흐름이 좋습니다."
    if earth + metal >= 5 and water == 0:
        return "건조", "토·금이 많아 건조한 명식입니다. 수 기운으로 윤택하게 해 주는 흐름이 좋습니다."
    return "평이", "조후가 크게 치우치지는 않아, 대운에서 들어오는 기운을 비교적 고르게 받아들입니다."


def _relations(row):
    rels = []
    stems = [(label, row.get(sk, "")) for label, sk, _ in _POSITIONS]
    branches = [(label, row.get(bk, "")) for label, _, bk in _POSITIONS]
    stem_hap = {frozenset("甲己"): "갑기합", frozenset("乙庚"): "을경합", frozenset("丙辛"): "병신합",
                frozenset("丁壬"): "정임합", frozenset("戊癸"): "무계합"}
    branch_hap = {frozenset("子丑"): "자축합", frozenset("寅亥"): "인해합", frozenset("卯戌"): "묘술합",
                  frozenset("辰酉"): "진유합", frozenset("巳申"): "사신합", frozenset("午未"): "오미합"}
    chung = {frozenset("子午"): "자오충", frozenset("丑未"): "축미충", frozenset("寅申"): "인신충",
             frozenset("卯酉"): "묘유충", frozenset("辰戌"): "진술충", frozenset("巳亥"): "사해충"}
    for i in range(4):
        for j in range(i + 1, 4):
            pair = frozenset([stems[i][1], stems[j][1]])
            if len(pair) == 2 and pair in stem_hap:
                rels.append((stem_hap[pair], stems[i][0], stems[j][0], "천간합"))
            bpair = frozenset([branches[i][1], branches[j][1]])
            if len(bpair) == 2 and bpair in branch_hap:
                rels.append((branch_hap[bpair], branches[i][0], branches[j][0], "육합"))
            if len(bpair) == 2 and bpair in chung:
                rels.append((chung[bpair], branches[i][0], branches[j][0], "충"))
    branch_set = {b for _, b in branches if b}
    for group, name, wang in [("申子辰", "신자진 수국", "子"), ("亥卯未", "해묘미 목국", "卯"),
                              ("寅午戌", "인오술 화국", "午"), ("巳酉丑", "사유축 금국", "酉")]:
        present = [c for c in group if c in branch_set]
        if len(present) == 3:
            rels.append((name + " 삼합", "", "", "삼합"))
        elif len(present) == 2 and wang in present:
            rels.append((name + " 반합", "", "", "반합"))
    for group, name in [("寅巳申", "인사신 삼형"), ("丑戌未", "축술미 삼형")]:
        if all(c in branch_set for c in group):
            rels.append((name, "", "", "형"))
    if "子" in branch_set and "卯" in branch_set:
        rels.append(("자묘형", "", "", "형"))
    return rels


def _yongsin(row):
    day_elem = ELEMENT.get(row.get("day_stem", ""), "")
    johu, _ = _johu(row)
    strength, _, _ = _strength(row)
    gods = _god_counts(row)
    if johu == "조열":
        elem = "수"
    elif johu == "한랭":
        elem = "화"
    elif "신강" in strength:
        cands = [(_SAENG.get(day_elem), "식상"), (_GEUK.get(day_elem), "재성"),
                 ([e for e in _GEUK if _GEUK[e] == day_elem][0], "관성")]
        elem = min(cands, key=lambda c: gods.get(c[1], 0))[0]
    elif "신약" in strength:
        elem = [e for e in _SAENG if _SAENG[e] == day_elem][0]
    else:
        counts = _elem_counts(row)
        elem = min(["목", "화", "토", "금", "수"], key=lambda e: counts.get(e, 0))
    god = ""
    for ch in STEMS:
        if ELEMENT[ch] == elem:
            god = _GOD_GROUP.get(get_sipsung_label(row.get("day_stem", ""), ch), "")
            break
    return elem, god


def _caution_list_base(row):
    if not isinstance(row, dict) or not row.get("day_stem"):
        return []
    counts = _elem_counts(row)
    gods = _god_counts(row)
    johu, _ = _johu(row)
    rels = _relations(row)
    out = []
    if johu == "조열":
        out.append("조열함: 열이 위로 오르기 쉬우니 혈압·심장·눈 검진과 수면, 수분 섭취를 챙기세요. 화날 때 내린 결정은 구설이 되기 쉽습니다.")
    if johu in ("한랭", "습랭"):
        out.append("한랭함: 몸이 차고 처지기 쉬우니 햇빛·운동·따뜻한 음식으로 체온과 기분을 데우세요.")
    if counts.get("수", 0) == 0 and johu != "조열":
        out.append("수 기운 부족: 쉬는 시간과 수분을 의식적으로 채우지 않으면 금방 지칩니다.")
    if counts.get("화", 0) == 0 and johu != "한랭":
        out.append("화 기운 부족: 의욕이 가라앉기 쉬우니 밝은 환경과 사람 만나는 자리를 일부러 만드세요.")
    day_hap = [r for r in rels if r[3] == "천간합" and "일주" in (r[1], r[2])]
    if day_hap:
        out.append(f"돈·인연이 묶이는 합({day_hap[0][0]}): 보증, 동업, 무리한 투자는 피하고 돈거래는 문서로 남기세요.")
    if gods.get("인성", 0) >= 3:
        out.append("인성 과다: 생각이 많고 결정을 미루기 쉽습니다. 윗사람·문서 문제에 휘둘리지 않게 기한을 정해 움직이세요.")
    if gods.get("비겁", 0) >= 3:
        out.append("비겁 과다: 돈과 일이 나눠지기 쉽습니다. 동업·공동명의·친구 돈거래는 특히 조심하세요.")
    if gods.get("식상", 0) >= 3:
        out.append("식상 과다: 말이 앞서 구설이 되기 쉽고 체력 소모가 큽니다. 말하기 전에 한 박자 쉬세요.")
    if gods.get("관성", 0) >= 3:
        out.append("관성 과다: 책임과 압박을 혼자 떠안기 쉽습니다. 거절할 일은 거절해야 몸이 버팁니다.")
    if gods.get("재성", 0) == 0:
        out.append("재성 부재: 돈 흐름의 기복이 크기 쉬우니 현금흐름 관리와 비상금을 먼저 챙기세요.")
    chungs = [r for r in rels if r[3] == "충"]
    if chungs:
        # 충이 여럿이면 배우자궁(일주) 충을 먼저 짚는다
        chungs.sort(key=lambda r: 0 if "일주" in (r[1], r[2]) else (1 if "월주" in (r[1], r[2]) else 2))
        name, p1, p2, _ = chungs[0]
        where = "배우자궁" if "일주" in (p1, p2) else ("직업·부모 자리" if "월주" in (p1, p2) else "자리")
        out.append(f"{name}: {where}에 변화·이동의 기운이 있어, 큰 결정은 서두르지 말고 한 번 더 확인하세요.")
    if any(r[3] == "형" for r in rels):
        out.append("형살: 시비·구설이 붙기 쉬우니 계약과 약속은 문서로 확인하세요.")
    return out[:4]


def _current_dayun(row):
    try:
        birth_year = int(row.get("birth_year") or 0)
        if not birth_year:
            return None, None
        dayun, forward = compute_dayun(row, birth_year, row.get("gender", "남"), birth_hour=int(row.get("birth_hour", 12) or 12), birth_minute=int(row.get("birth_minute", 0) or 0))
        age = _now_kst().year - birth_year
        for d in dayun:
            if d["start_age"] <= age <= d["end_age"]:
                return d, forward
    except Exception:
        pass
    return None, None


# --- 심층 풀이 엔진 v2: 지장간·12운성·신살·격국·패턴·대운 상호작용 ---
JIJANGGAN_ALL = {
    "子": ["壬", "癸"], "丑": ["癸", "辛", "己"], "寅": ["戊", "丙", "甲"], "卯": ["甲", "乙"],
    "辰": ["乙", "癸", "戊"], "巳": ["戊", "庚", "丙"], "午": ["丙", "己", "丁"], "未": ["丁", "乙", "己"],
    "申": ["戊", "壬", "庚"], "酉": ["庚", "辛"], "戌": ["辛", "丁", "戊"], "亥": ["戊", "甲", "壬"],
}
_STAGE_NAMES = ["장생", "목욕", "관대", "건록", "제왕", "쇠", "병", "사", "묘", "절", "태", "양"]
_STAGE_START = {"甲": "亥", "乙": "午", "丙": "寅", "丁": "酉", "戊": "寅",
                "己": "酉", "庚": "巳", "辛": "子", "壬": "申", "癸": "卯"}
_CHEONEUL = {"甲": "丑未", "戊": "丑未", "庚": "丑未", "乙": "子申", "己": "子申",
             "丙": "亥酉", "丁": "亥酉", "辛": "寅午", "壬": "卯巳", "癸": "卯巳"}
_MUNCHANG = {"甲": "巳", "乙": "午", "丙": "申", "丁": "酉", "戊": "申",
             "己": "酉", "庚": "亥", "辛": "子", "壬": "寅", "癸": "卯"}
_YANGIN = {"甲": "卯", "丙": "午", "戊": "午", "庚": "酉", "壬": "子"}
_SAMHAP_GROUP = [("寅午戌", {"도화": "卯", "역마": "申", "화개": "戌"}),
                 ("申子辰", {"도화": "酉", "역마": "寅", "화개": "辰"}),
                 ("巳酉丑", {"도화": "午", "역마": "亥", "화개": "丑"}),
                 ("亥卯未", {"도화": "子", "역마": "巳", "화개": "未"})]


def _specific_gods(row):
    day_stem = row.get("day_stem", "")
    gods = []
    for label, sk, bk in _POSITIONS:
        if label != "일주" and row.get(sk) in ELEMENT:
            gods.append(get_sipsung_label(day_stem, row[sk]))
        bongi = JIJANGGAN_BONGI.get(row.get(bk, ""), "")
        if bongi:
            gods.append(get_sipsung_label(day_stem, bongi))
    return Counter(gods)


def _twelve_stage(day_stem, branch):
    if day_stem not in _STAGE_START or branch not in BRANCHES:
        return ""
    start = BRANCHES.index(_STAGE_START[day_stem])
    idx = BRANCHES.index(branch)
    yang = STEMS.index(day_stem) % 2 == 0
    step = (idx - start) % 12 if yang else (start - idx) % 12
    return _STAGE_NAMES[step]


def _sinsal(row):
    day_stem = row.get("day_stem", "")
    branches = [(label, row.get(bk, "")) for label, _, bk in _POSITIONS]
    branch_set = {b for _, b in branches if b}
    found = []
    for label, b in branches:
        if b and b in _CHEONEUL.get(day_stem, ""):
            found.append(f"천을귀인({label})")
        if b and b == _MUNCHANG.get(day_stem, ""):
            found.append(f"문창귀인({label})")
        if b and b == _YANGIN.get(day_stem, ""):
            found.append(f"양인({label})")
    base_branches = {row.get("year_branch", ""), row.get("day_branch", "")}
    for group, sal in _SAMHAP_GROUP:
        if base_branches & set(group):
            for name, target in sal.items():
                if target in branch_set:
                    found.append(name)
    day_pillar = (row.get("day_stem", "") + row.get("day_branch", ""))
    if day_pillar in ("庚辰", "庚戌", "壬辰", "戊戌"):
        found.append("괴강")
    if day_pillar in ("甲辰", "乙未", "丙戌", "丁丑", "戊辰", "壬申", "癸丑"):
        found.append("백호")
    return list(dict.fromkeys(found))


def _gyeokguk(row):
    day_stem = row.get("day_stem", "")
    month_bongi = JIJANGGAN_BONGI.get(row.get("month_branch", ""), "")
    god = get_sipsung_label(day_stem, month_bongi) if month_bongi else ""
    if god == "비견":
        name = "건록격"
    elif god == "겁재":
        name = "양인격"
    elif god:
        name = god + "격"
    else:
        name = "격국 미정"
    투출 = any(get_sipsung_label(day_stem, row.get(sk, "")) == god
               for label, sk, _ in _POSITIONS if label != "일주" and row.get(sk))
    return name, god, 투출


def _patterns(row):
    gods = _god_counts(row)
    spec = _specific_gods(row)
    strength, _, _ = _strength(row)
    out = []
    if spec.get("식신", 0) >= 1 and gods.get("재성", 0) >= 1:
        out.append(("식신생재", "내 기술과 표현이 돈으로 이어지는 구조입니다"))
    if gods.get("재성", 0) >= 1 and gods.get("관성", 0) >= 1:
        out.append(("재생관", "돈과 일이 서로를 키워 주는 구조입니다"))
    if spec.get("정관", 0) >= 1 and gods.get("인성", 0) >= 1:
        out.append(("관인상생", "직장과 문서·자격이 서로를 돕는 구조입니다"))
    if spec.get("편관", 0) >= 1 and gods.get("인성", 0) >= 1:
        out.append(("살인상생", "압박과 위기를 공부와 문서로 풀어내는 힘이 있습니다"))
    if spec.get("상관", 0) >= 1 and spec.get("정관", 0) >= 1:
        out.append(("상관견관", "윗사람·조직과 부딪히기 쉬우니 말과 태도를 조심해야 합니다"))
    if spec.get("편인", 0) >= 1 and spec.get("식신", 0) >= 1:
        out.append(("효신탈식", "생각이 많아 실행이 늦어지기 쉬우니 마감 기한을 정해 움직여야 합니다"))
    if gods.get("비겁", 0) >= 3 and gods.get("재성", 0) >= 1:
        out.append(("비겁탈재", "돈이 나눠지기 쉬워 동업·공동명의를 조심해야 합니다"))
    if gods.get("재성", 0) >= 3 and "신약" in strength:
        out.append(("재다신약", "돈 기회는 많은데 감당할 힘이 부족하기 쉬워 무리한 확장을 피해야 합니다"))
    if spec.get("정관", 0) >= 1 and spec.get("편관", 0) >= 1:
        out.append(("관살혼잡", "책임과 압박이 겹쳐 오기 쉬우니 일을 한 번에 벌이지 말아야 합니다"))
    if gods.get("인성", 0) >= 3 and gods.get("식상", 0) <= 1:
        out.append(("인성 과다", "생각과 준비만 길어지기 쉬우니 실행으로 옮기는 습관이 필요합니다"))
    if gods.get("식상", 0) >= 3 and gods.get("재성", 0) == 0:
        out.append(("식상 과다·재성 부재", "재능은 많은데 돈으로 바꾸는 통로를 따로 만들어야 합니다"))
    return out


def _yongsin_layers(row):
    day_elem = ELEMENT.get(row.get("day_stem", ""), "")
    strength, _, _ = _strength(row)
    johu, _ = _johu(row)
    gods = _god_counts(row)
    if "신강" in strength:
        cands = [(_SAENG.get(day_elem), "식상"), (_GEUK.get(day_elem), "재성"),
                 ([e for e in _GEUK if _GEUK[e] == day_elem][0], "관성")]
        억부 = min(cands, key=lambda c: gods.get(c[1], 0))[0]
    elif "신약" in strength:
        억부 = [e for e in _SAENG if _SAENG[e] == day_elem][0]
    else:
        counts = _elem_counts(row)
        억부 = min(["목", "화", "토", "금", "수"], key=lambda e: counts.get(e, 0))
    조후 = {"조열": "수", "한랭": "화", "습랭": "화", "건조": "수"}.get(johu, "")
    final = 조후 or 억부
    희신 = [e for e in _SAENG if _SAENG[e] == final][0]
    기신 = [e for e in _GEUK if _GEUK[e] == final][0]
    return {"억부": 억부, "조후": 조후, "최종": final, "희신": 희신, "기신": 기신}


def _dayun_interaction(row, dayun_ganzhi):
    if not dayun_ganzhi or len(dayun_ganzhi) < 2:
        return ""
    day_stem = row.get("day_stem", "")
    notes = []
    stem_hap = {frozenset("甲己"), frozenset("乙庚"), frozenset("丙辛"), frozenset("丁壬"), frozenset("戊癸")}
    if frozenset([dayun_ganzhi[0], day_stem]) in stem_hap:
        notes.append("대운 천간이 일간과 합해 인연·돈이 묶이는 시기")
    chung_pairs = {frozenset("子午"), frozenset("丑未"), frozenset("寅申"),
                   frozenset("卯酉"), frozenset("辰戌"), frozenset("巳亥")}
    for label, _, bk in _POSITIONS:
        if frozenset([dayun_ganzhi[1], row.get(bk, "")]) in chung_pairs:
            notes.append(f"대운 지지가 {label}와 충해 변화·이동이 오는 시기")
            break
    elem, _ = _yongsin(row)
    if ELEMENT.get(dayun_ganzhi[0]) == elem or ELEMENT.get(dayun_ganzhi[1]) == elem:
        notes.append(f"용신 {elem} 기운이 들어와 일이 풀리는 대운")
    return ", ".join(notes)


def _caution_list(row):
    out = _caution_list_base(row)
    if not isinstance(row, dict) or not row.get("day_stem"):
        return out
    for name, desc in _patterns(row):
        if name in ("상관견관", "효신탈식", "비겁탈재", "재다신약", "관살혼잡"):
            out.append(f"{name}: {desc}.")
    sal = _sinsal(row)
    if "양인" in " ".join(sal):
        out.append("양인: 기운이 세게 몰릴 때 다툼과 무리한 승부를 조심하세요.")
    if "괴강" in sal or "백호" in sal:
        out.append("괴강·백호: 큰 변화 앞에서 서두르지 말고 안전과 문서를 먼저 챙기세요.")
    return list(dict.fromkeys(out))[:5]


def build_myeongshik_facts(row):
    if not isinstance(row, dict) or not row.get("day_stem"):
        return ""
    day_stem = row["day_stem"]
    lines = []
    for label, sk, bk in _POSITIONS:
        stem, branch = row.get(sk, ""), row.get(bk, "")
        sip_s = "일간(나)" if label == "일주" else get_sipsung_label(day_stem, stem)
        jiji = "·".join(f"{c}({get_sipsung_label(day_stem, c)})" for c in JIJANGGAN_ALL.get(branch, []))
        lines.append(f"{label} {stem}{branch}({STEM_HANGUL.get(stem,'')}{BRANCH_HANGUL.get(branch,'')}) "
                     f"천간 {sip_s}, 지지 {get_sipsung_label(day_stem, branch)}, "
                     f"지장간 {jiji}, 12운성 {_twelve_stage(day_stem, branch)}")
    counts = _elem_counts(row)
    lines.append("오행 개수: " + " ".join(f"{e}{counts.get(e,0)}" for e in ["목", "화", "토", "금", "수"]))
    gods = _god_counts(row)
    spec = _specific_gods(row)
    lines.append("십성 분포: " + " ".join(f"{g}{gods.get(g,0)}" for g in ["비겁", "식상", "재성", "관성", "인성"])
                 + " / 세부 " + " ".join(f"{g}{spec.get(g,0)}" for g in
                     ["비견", "겁재", "식신", "상관", "편재", "정재", "편관", "정관", "편인", "정인"] if spec.get(g, 0)))
    strength, deukryeong, _ = _strength(row)
    lines.append(f"일간 강약: {strength}, 월령 {'득령' if deukryeong else '실령'}")
    gyeok, gyeok_god, 투출 = _gyeokguk(row)
    lines.append(f"격국: {gyeok} (월지 본기 {gyeok_god}{'이 천간에 투출' if 투출 else '이 천간에 투출되지 않음'})")
    johu, johu_desc = _johu(row)
    lines.append(f"조후: {johu} - {johu_desc}")
    rels = _relations(row)
    if rels:
        lines.append("합충형: " + ", ".join(f"{n}({p1}·{p2})" if p1 else n for n, p1, p2, _ in rels))
    patterns = _patterns(row)
    if patterns:
        lines.append("구조 패턴: " + " / ".join(f"{n} - {d}" for n, d in patterns))
    sal = _sinsal(row)
    if sal:
        lines.append("신살: " + ", ".join(sal))
    layers = _yongsin_layers(row)
    lines.append(f"용신: 억부 {layers['억부']}, 조후 {layers['조후'] or '해당 없음'}, "
                 f"최종 {layers['최종']}, 희신 {layers['희신']}, 기신 {layers['기신']}")
    cur, forward = _current_dayun(row)
    if cur:
        lines.append(f"현재 대운: {cur['ganzhi']}({cur['hangul']}) {cur['start_age']}~{cur['end_age']}세, "
                     f"천간 {get_sipsung_label(day_stem, cur['ganzhi'][0])}·지지 {get_sipsung_label(day_stem, cur['ganzhi'][1])} 운"
                     + (f", {_dayun_interaction(row, cur['ganzhi'])}" if _dayun_interaction(row, cur['ganzhi']) else ""))
    try:
        dayun_all, _f = compute_dayun(row, int(row.get("birth_year") or 0), row.get("gender", "남"),
                                      birth_hour=int(row.get("birth_hour", 12) or 12),
                                      birth_minute=int(row.get("birth_minute", 0) or 0)) if row.get("birth_year") else ([], True)
        if cur and dayun_all:
            idx = [d["ganzhi"] for d in dayun_all].index(cur["ganzhi"]) if cur["ganzhi"] in [d["ganzhi"] for d in dayun_all] else -1
            if 0 <= idx < len(dayun_all) - 1:
                nxt = dayun_all[idx + 1]
                lines.append(f"다음 대운: {nxt['ganzhi']}({nxt['hangul']}) {nxt['start_age']}~{nxt['end_age']}세")
    except Exception:
        pass
    try:
        for s in get_seun_list():
            if s["year"] in (_now_kst().year, _now_kst().year + 1) and s["ganzhi"]:
                yong_mark = " (용신 기운)" if layers["최종"] in (ELEMENT.get(s["ganzhi"][0]), ELEMENT.get(s["ganzhi"][1])) else ""
                lines.append(f"{s['year']}년 세운 {s['ganzhi']}({s['hangul']}): "
                             f"천간 {get_sipsung_label(day_stem, s['ganzhi'][0])}·지지 {get_sipsung_label(day_stem, s['ganzhi'][1])}{yong_mark}")
    except Exception:
        pass
    lines.append("물상: " + _mulsang_scene(row))
    _day_classic, _day_modern = STEM_MULSANG.get(day_stem, ("", ""))
    lines.append(f"일간 물상: 고전 {_day_classic}, 현대 {_day_modern}")
    lines.append("풍수: " + _fengshui_lines(row).replace("\n", " "))
    _astro = _astrology_lines(row)
    if _astro:
        lines.append("점성학: " + _astro.replace("\n", " "))
    cautions = _caution_list(row)
    if cautions:
        lines.append("조심할 것: " + " / ".join(cautions))
    return "\n".join(lines)


def analyze_saju(row):
    if not isinstance(row, dict) or not row.get("day_stem"):
        return ""
    day_stem = row["day_stem"]
    day_elem = ELEMENT.get(day_stem, "")
    month_branch = row.get("month_branch", "")
    counts = _elem_counts(row)
    gods = _god_counts(row)
    strength, deukryeong, _ = _strength(row)
    johu, johu_desc = _johu(row)
    rels = _relations(row)
    layers = _yongsin_layers(row)
    gyeok, gyeok_god, 투출 = _gyeokguk(row)
    patterns = _patterns(row)
    sal = _sinsal(row)
    count_str = "·".join(f"{e}{counts.get(e,0)}" for e in ["목", "화", "토", "금", "수"])
    text = (f"{day_stem}({day_elem}) 일간이 {month_branch}({BRANCH_HANGUL.get(month_branch,'')})월에 태어나 "
            f"{'월령을 얻은' if deukryeong else '월령을 얻지 못한'} {strength} 명식이며, 격국은 {gyeok}입니다. "
            f"원국 오행은 {count_str}로, {johu_desc} ")
    strong_gods = [g for g in ["비겁", "식상", "재성", "관성", "인성"] if gods.get(g, 0) >= 3]
    absent_gods = [g for g in ["비겁", "식상", "재성", "관성", "인성"] if gods.get(g, 0) == 0]
    if strong_gods:
        text += f"십성 분포는 {'·'.join(strong_gods)}이 강하게 드러나 그 기질이 삶에서 반복됩니다. "
    if absent_gods:
        text += f"반대로 {'·'.join(absent_gods)}은 원국에 없어, 대운·세운에서 들어올 때 비로소 그 영역이 움직입니다. "
    if patterns:
        text += "구조로는 " + ", ".join(f"{n}({d})" for n, d in patterns[:2]) + ". "
    if rels:
        rel_str = ", ".join(dict.fromkeys(n for n, _, _, _ in rels))
        text += f"합충으로는 {rel_str}이 있어, 묶이는 인연과 바뀌는 자리가 함께 있습니다. "
    good_sal = [s for s in sal if "귀인" in s]
    if good_sal:
        text += f"{', '.join(good_sal)}이 있어 어려울 때 돕는 사람이 붙는 명식입니다. "
    text += _mulsang_scene(row) + " "
    text += (f"용신은 {layers['최종']} 기운이며 희신은 {layers['희신']}, 기신은 {layers['기신']}입니다. "
             f"{layers['최종']} 기운이 들어오는 대운·세운에 일이 풀리고, 그 기운을 일상에서 채우는 것이 개운의 핵심입니다.")
    return text


def _topic_fact_v2(question, row):
    base = _topic_fact_base(question, row)
    if not isinstance(row, dict) or not row.get("day_stem"):
        return base
    q = (question or "").lower()
    patterns = dict(_patterns(row))
    extra = ""
    if any(k in q for k in ["재물", "돈", "투자", "자산", "재테크", "금전", "사업", "창업", "동업"]):
        for name in ("비겁탈재", "재다신약", "재생관"):
            if name in patterns:
                extra += f"{name} 구조라 {patterns[name]}. "
    elif any(k in q for k in ["직업", "이직", "승진", "일", "취업", "회사"]):
        for name in ("상관견관", "관살혼잡", "관인상생", "살인상생"):
            if name in patterns:
                extra += f"{name} 구조라 {patterns[name]}. "
    elif any(k in q for k in ["결혼", "연애", "배우자", "인연", "궁합", "애정", "재회"]):
        sal = _sinsal(row)
        if "도화" in sal:
            extra += "도화가 있어 이성 인연과 매력이 드러나는 명식입니다. "
        if any("천을귀인" in s for s in sal):
            extra += "천을귀인이 있어 인연에서도 돕는 사람이 붙습니다. "
    return base + extra


# ==========================================
# [4] RAG(ChromaDB + 키워드 폴백) + AI/오프라인 답변 엔진
# ==========================================
def get_file_hash(filepaths):
    hasher = hashlib.md5()
    for path in sorted(filepaths):
        if os.path.exists(path):
            hasher.update(path.encode("utf-8"))
            with open(path, "rb") as f:
                hasher.update(f.read())
    return hasher.hexdigest()


def clean_pdf_text(text):
    if not text:
        return ""
    text = re.sub(r"Page \d+ of \d+", " ", text)
    text = re.sub(r"타고난 사주 팔자,\s*내 편으로 만드는 실전 개운법\s*\|\s*저자:\s*나운명리\s*\(무단 복제 및 유포 금지\)", " ", text)
    text = re.sub(r"[\r\n\t]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def reflow_ebook_text(text):
    """PDF 추출 텍스트를 진짜 책처럼 문단·제목·목록으로 다시 흘려 읽기 좋게 만든다."""
    if not text:
        return ""
    import html as _html

    def merge_lines(lines):
        merged = ""
        for ln in lines:
            if not merged:
                merged = ln
            elif merged.endswith(("(", "·", "、")) or ln.startswith((")", "]", "·", ",")):
                merged += ln
            elif merged.count("(") > merged.count(")"):
                merged += ln
            elif len(ln) <= 2 or len(merged.split()[-1]) <= 1:
                merged += ln
            elif len(ln.split()[0]) == 1 and not merged.endswith((".", ",", "다", "요")):
                merged += ln
            else:
                merged += " " + ln
        merged = re.sub(r"\s+([,.!?%)\]])", r"\1", merged)
        merged = re.sub(r"\(\s+", "(", merged)
        merged = re.sub(r"\(\s*([^)]*?)\s+([^)]*?)\)", r"(\1\2)", merged)
        merged = re.sub(r"\s{2,}", " ", merged).strip()
        for _term in ["자평진전", "궁통보감", "적천수", "연해자평", "삼명통회", "명리정종",
                      "병약론", "조후론", "격국론", "상신론", "손상", "성패"]:
            merged = re.sub(r"\s".join(list(_term)), _term, merged)
        merged = re.sub(r"\s*·\s*", "·", merged)
        return merged

    def is_heading(ln):
        if len(ln) > 42:
            return False
        return bool(re.match(r"^(CHAPTER|제\s*\d+\s*[장절편]|【.+】|■|◆|▶)", ln))

    html_parts = []
    state = {"first": True}

    def flush(buf_lines):
        if not buf_lines:
            return
        merged = merge_lines(buf_lines)
        if not merged:
            return
        sentences = [s.strip() for s in re.split(r"(?<=[.!?。])\s+", merged) if s.strip()]
        chunks, cur = [], []
        for s in sentences:
            cur.append(s)
            if len(cur) >= 3 or sum(len(x) for x in cur) > 220:
                chunks.append(" ".join(cur))
                cur = []
        if cur:
            chunks.append(" ".join(cur))
        for chunk in chunks:
            indent = "0" if state["first"] else "0.9em"
            html_parts.append(
                f"<p style='margin:0 0 18px;text-indent:{indent};text-align:justify;"
                f"line-height:2.05;letter-spacing:0.01em;'>{_html.escape(chunk)}</p>"
            )
            state["first"] = False

    for block in re.split(r"\n\s*\n", text):
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        buf = []
        for ln in lines:
            if is_heading(ln) and len(lines) > 1:
                flush(buf)
                buf = []
                html_parts.append(
                    f"<div style='font-family:var(--font-serif);font-size:18px;font-weight:800;"
                    f"color:#f7dc9c;margin:26px 0 14px;line-height:1.5;'>{_html.escape(ln)}</div>"
                )
                state["first"] = True
            elif re.match(r"^([·\-•①②③④⑤⑥⑦⑧⑨⑩]|\d+\s*[.)])\s", ln):
                flush(buf)
                buf = []
                html_parts.append(
                    f"<p style='margin:0 0 10px 14px;text-align:justify;line-height:1.95;'>"
                    f"{_html.escape(merge_lines([ln]))}</p>"
                )
                state["first"] = True
            else:
                buf.append(ln)
        flush(buf)
    return "".join(html_parts)


def format_answer_html(text):
    """답변을 문단으로 나눠 행간·문단 간격을 넉넉히 둬 읽기 쉽게 만든다."""
    import html as _html
    if not text:
        return ""
    clean = re.sub(r"\*\*(.+?)\*\*", r"\1", str(text))
    # 이미 줄바꿈으로 나뉜 문단은 그대로 살린다
    if "\n" in clean:
        line_blocks = [ln.strip() for ln in clean.splitlines() if ln.strip()]
        out_lines = []
        for ln in line_blocks:
            esc = _html.escape(ln)
            esc = esc.replace(
                "https://nawoon.onrender.com/?tab=reserve",
                "<a href='?tab=reserve' target='_self' style='color:#f7dc9c;font-weight:800;'>상담 예약하기 →</a>",
            )
            out_lines.append(
                f"<p style='margin:0 0 12px;line-height:1.95;word-break:keep-all;'>{esc}</p>"
            )
        return "".join(out_lines)
    blocks = [re.sub(r"\s+", " ", b).strip() for b in re.split(r"\n\s*\n", clean) if b.strip()]
    paras = []
    for block in blocks:
        sentences = [x.strip() for x in re.split(r"(?<=[.!?。])\s+", block) if x.strip()]
        buf = []
        for sent in sentences:
            # '조심할 것은' 같은 전환 문장은 새 문단으로 끊는다
            if buf and sent.startswith(("조심할 것", "다만", "그래서", "현금흐름", "오늘은", "상대의", "시기:", "솔직히", "더 깊이", "결론부터", "이 질문은")):
                paras.append(" ".join(buf)); buf = []
            buf.append(sent)
            if len(buf) >= 2:
                paras.append(" ".join(buf)); buf = []
        if buf:
            paras.append(" ".join(buf))
    out = []
    for p in paras:
        esc = _html.escape(p)
        esc = esc.replace(
            "https://nawoon.onrender.com/?tab=reserve",
            "<a href='?tab=reserve' target='_self' style='color:#f7dc9c;font-weight:800;'>상담 예약하기 →</a>",
        )
        out.append(f"<p style='margin:0 0 14px;line-height:1.95;word-break:keep-all;'>{esc}</p>")
    return "".join(out)


def _split_chunks(text, chunk_size=750, overlap=140):
    if not text:
        return []
    if RecursiveCharacterTextSplitter is not None:
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=overlap,
            separators=["\n\n", "\n", ".", "다.", "요.", " ", ""],
        )
        return [c.strip() for c in splitter.split_text(text) if c.strip()]
    chunks = []
    start = 0
    step = max(100, chunk_size - overlap)
    while start < len(text):
        part = text[start : start + chunk_size].strip()
        if part:
            chunks.append(part)
        start += step
    return chunks


@st.cache_resource
def _load_corpus_chunks():
    existing_pdfs = [f for f in PDF_FILES if os.path.exists(f)]
    chunks = []
    for pdf_path in existing_pdfs:
        try:
            reader = PdfReader(pdf_path)
            if reader.is_encrypted:
                try:
                    reader.decrypt("")
                except Exception:
                    continue
            pages_text = []
            for idx, page in enumerate(reader.pages, 1):
                ptxt = page.extract_text() or ""
                if ptxt.strip():
                    pages_text.append(f"[{pdf_path} {idx}쪽] {clean_pdf_text(ptxt)}")
            joined = " ".join(pages_text)
            for c_idx, ch in enumerate(_split_chunks(joined)):
                chunks.append({"id": f"{pdf_path}_{c_idx}", "source": pdf_path, "text": ch})
        except Exception:
            continue
    return chunks


@st.cache_resource
def get_chroma_collection():
    if not HAS_CHROMA:
        return None
    try:
        client = chromadb.PersistentClient(path="./chroma_db")
        ef = embedding_functions.DefaultEmbeddingFunction()
        return client.get_or_create_collection(name="nawoon_saju", embedding_function=ef)
    except Exception:
        return None


def auto_learn_pdf():
    existing_pdfs = [f for f in PDF_FILES if os.path.exists(f)]
    if not existing_pdfs:
        return

    current_hash = get_file_hash(existing_pdfs)
    saved_hash = _system_get("merged_pdf_hash")

    if current_hash == saved_hash:
        return

    _load_corpus_chunks.clear()
    chunks = _load_corpus_chunks()

    if HAS_CHROMA:
        try:
            if os.path.exists("./chroma_db"):
                shutil.rmtree("./chroma_db", ignore_errors=True)
            get_chroma_collection.clear()
            collection = get_chroma_collection()
            if collection is not None and chunks:
                batch_size = 100
                for i in range(0, len(chunks), batch_size):
                    batch = chunks[i : i + batch_size]
                    collection.add(
                        documents=[b["text"] for b in batch],
                        metadatas=[{"source": b["source"]} for b in batch],
                        ids=[b["id"] for b in batch],
                    )
        except Exception:
            pass

    _system_set("merged_pdf_hash", current_hash)


def retrieve_knowledge(query, n_results=3):
    chunks = _load_corpus_chunks()
    collection = get_chroma_collection()
    if collection is not None:
        try:
            if collection.count() > 0:
                res = collection.query(query_texts=[query], n_results=n_results)
                docs = (res.get("documents") or [[]])[0]
                if docs:
                    return "\n\n".join(docs)
        except Exception:
            pass

    if not chunks:
        return ""
    tokens = [t for t in re.findall(r"[가-힣A-Za-z0-9]{2,}", query or "") if len(t) >= 2]
    scored = []
    for ch in chunks:
        txt = ch["text"]
        score = sum(txt.count(tok) * (2 if len(tok) >= 3 else 1) for tok in tokens)
        if score > 0:
            scored.append((score, txt))
    scored.sort(key=lambda x: x[0], reverse=True)
    if scored:
        return "\n\n".join([t for _, t in scored[:n_results]])
    return "\n\n".join([c["text"] for c in chunks[:n_results]])


def find_snippet(raw_context, keywords, max_len=95):
    cleaned = clean_pdf_text(raw_context)
    for s in re.split(r"[.]", cleaned):
        s = re.sub(r"\[[^\]]+\]", "", s).strip()
        if 18 <= len(s) <= max_len and any(k in s for k in keywords):
            return s
    return None


def _topic_fact_base(question, row):
    if not isinstance(row, dict) or not row.get("day_stem"):
        return ""
    q = (question or "").lower()
    day_stem = row["day_stem"]
    gods = _god_counts(row)
    rels = _relations(row)
    gender = row.get("gender", "")

    def god_positions(group):
        found = []
        for label, sk, bk in _POSITIONS:
            if label != "일주" and _GOD_GROUP.get(get_sipsung_label(day_stem, row.get(sk, ""))) == group:
                found.append(f"{label} 천간 {row.get(sk,'')}({get_sipsung_label(day_stem, row.get(sk,''))})")
            bongi = JIJANGGAN_BONGI.get(row.get(bk, ""), "")
            if bongi and _GOD_GROUP.get(get_sipsung_label(day_stem, bongi)) == group:
                found.append(f"{label} 지지 {row.get(bk,'')}")
        return found

    if any(k in q for k in ["재물", "돈", "투자", "자산", "재테크", "부자", "금전", "사업", "창업", "동업"]):
        pos = god_positions("재성")
        text = f"재성은 {'·'.join(pos)}에 있습니다. " if pos else "재성은 원국에 드러나지 않아 대운에서 들어올 때 돈 흐름이 커지는 구조입니다. "
        if gods.get("식상", 0) >= 1 and gods.get("재성", 0) >= 1:
            text += "식상이 재성을 생하는 식신생재 구조라, 내 기술·표현이 돈으로 이어지는 길이 있습니다. "
        if any(r[3] == "천간합" and "일주" in (r[1], r[2]) for r in rels):
            text += "다만 일간이 합으로 묶여 돈이 묶이는 일이 생기기 쉬우니 보증·동업·무리한 투자는 피하세요. "
        if gods.get("비겁", 0) >= 3:
            text += "비겁이 강해 돈이 나눠지기 쉬우니 공동명의와 친구 돈거래를 조심하세요. "
        return text
    if any(k in q for k in ["결혼", "연애", "배우자", "인연", "궁합", "애정", "재회", "짝사랑"]):
        spouse_god = "관성" if gender == "여" else "재성"
        pos = god_positions(spouse_god)
        day_branch = row.get("day_branch", "")
        text = (f"배우자성인 {spouse_god}은 {'·'.join(pos) if pos else '원국에 약하게 있어 대운에서 들어올 때 인연이 움직이는 구조'}"
                f"{'에 있습니다' if pos else '입니다'}. "
                f"배우자궁인 일지는 {day_branch}({get_sipsung_label(day_stem, day_branch)})입니다. ")
        if any(r[3] == "충" and "일주" in (r[1], r[2]) for r in rels):
            text += "배우자궁이 충을 받아 관계나 거주에 변화가 오기 쉬우니, 감정이 격할 때 결론을 내리지 마세요. "
        if any(r[3] in ("육합", "삼합", "반합") for r in rels):
            text += "합이 있어 한 번 맺어진 인연은 쉽게 끊어지지 않는 편입니다. "
        return text
    if any(k in q for k in ["건강", "몸", "병원", "질병", "수술", "아프"]):
        johu, johu_desc = _johu(row)
        return f"조후로 보면 {johu_desc} 무리한 일정보다 수면·수분·규칙적인 식사를 먼저 챙기시고, 이상 신호가 있으면 검진을 미루지 마세요. "
    if any(k in q for k in ["직업", "이직", "승진", "일", "취업", "회사"]):
        pos = god_positions("관성")
        text = f"관성은 {'·'.join(pos)}에 있습니다. " if pos else "관성은 원국에 약해 조직의 틀보다 내 전문성으로 서는 구조입니다. "
        if gods.get("식상", 0) >= 2:
            text += "식상이 강해 내 아이디어와 표현이 인정받는 자리에서 성과가 납니다. "
        if gods.get("인성", 0) >= 2:
            text += "인성이 있어 자격·문서·공부가 커리어의 무기가 됩니다. "
        return text
    if any(k in q for k in ["학업", "시험", "공부", "유학", "자격증", "수능", "고시"]):
        pos = god_positions("인성")
        return (f"인성은 {'·'.join(pos) if pos else '원국에 약해'}"
                f"{'에 있어 문서·자격 운이 받쳐 줍니다' if pos else ' 벼락치기보다 꾸준한 루틴이 성적을 만듭니다'}. "
                "식상으로 정리해 출력하는 연습을 함께 하시면 효율이 오릅니다. ")
    if any(k in q for k in ["올해", "운세", "흐름", "신년", "앞으로", "대운", "세운"]):
        cur, _ = _current_dayun(row)
        text = ""
        if cur:
            text += (f"지금은 {cur['ganzhi']}({cur['hangul']}) 대운({cur['start_age']}~{cur['end_age']}세)으로, "
                     f"천간 {get_sipsung_label(day_stem, cur['ganzhi'][0])}·지지 {get_sipsung_label(day_stem, cur['ganzhi'][1])}의 흐름입니다. ")
        elem, god = _yongsin(row)
        text += f"이 명식은 {elem}({god}) 기운이 들어오는 해에 일이 풀리니, 그 해를 노려 큰 결정을 배치하세요. "
        return text
    if any(k in q for k in ["이사", "이주", "방향", "집", "주거", "부동산"]):
        elem, god = _yongsin(row)
        direction = {"목": "동쪽·동남쪽", "화": "남쪽", "토": "중앙·남서쪽", "금": "서쪽·북서쪽", "수": "북쪽"}.get(elem, "")
        return f"이 명식은 {elem}({god}) 기운이 필요해 {direction} 방향과 그 기운을 채우는 환경이 맞습니다. 계약 전 문서 확인은 꼭 하세요. "
    return ""


# --- 물상(物象) 층: 고전 물상 + 현대 물상 ---
STEM_MULSANG = {
    "甲": ("큰 소나무", "건물 골조·기둥·사장·큰 조직의 중심"),
    "乙": ("풀과 꽃, 덩굴", "옷감·섬유·섬세한 상품·디자인"),
    "丙": ("한낮의 태양", "조명·방송·미디어·드러나는 브랜드"),
    "丁": ("촛불과 등불", "실내조명·난로·섬세한 기술·상담의 온기"),
    "戊": ("큰 산과 대지", "부동산·토지·창고·플랫폼"),
    "己": ("논밭과 정원", "실내공간·텃밭·요식업·생활 기반"),
    "庚": ("큰 쇠와 도끼", "기계·자동차·금융·결단"),
    "辛": ("보석과 귀금속", "브랜드품·정밀기기·예리한 전문성"),
    "壬": ("큰 강과 바다", "물류·유통·무역·큰 흐름"),
    "癸": ("비와 이슬, 샘물", "음료·데이터 흐름·섬세한 지혜"),
}
BRANCH_MULSANG = {
    "子": ("한밤의 물", "저장고·밤의 휴식·비밀 공간"),
    "丑": ("겨울 논밭", "창고·부동산·묵은 자산"),
    "寅": ("봄 산의 큰나무", "시작·확장·교육 공간"),
    "卯": ("봄 풀꽃", "옷·섬유·패션·섬세한 인연"),
    "辰": ("습한 큰 땅과 저수지", "큰 건물·댐·축적된 자산"),
    "巳": ("불과 전선", "조명·전기·IT·열기"),
    "午": ("한낮의 태양", "열정·속도·드러나는 무대"),
    "未": ("여름 정원", "음식·텃밭·따뜻한 생활공간"),
    "申": ("쇠와 큰길", "기계·도로·이동·금융"),
    "酉": ("보석과 금속제품", "브랜드·귀금속·정밀한 결과물"),
    "戌": ("가을 산과 창고", "건물·부동산·지키는 자산"),
    "亥": ("큰물과 바다", "유통·여행·넓은 인연"),
}
ELEM_MULSANG = {
    "목": ("나무·숲·책", "교육·출판·패션·가구·식물"),
    "화": ("불·태양·빛", "IT·미디어·조명·뷰티·방송"),
    "토": ("흙·산·대지", "부동산·건설·요식·플랫폼·중개"),
    "금": ("쇠·보석·칼", "금융·기계·자동차·의료기기·브랜드"),
    "수": ("물·강·바다", "무역·유통·여행·상담·데이터"),
}
GOD_MULSANG = {
    "비견": "어깨를 나란히 하는 동료", "겁재": "나눠 갖는 동업자와 경쟁자",
    "식신": "먹거리와 꾸준한 표현", "상관": "재능과 말, 틀을 깨는 표현",
    "편재": "크게 오가는 돈과 투자", "정재": "월급과 저축처럼 차곡차곡 모이는 돈",
    "편관": "압박과 강한 상사, 위기", "정관": "직함과 규칙, 인정받는 자리",
    "편인": "비주류 학문과 눈치, 혼자 파고드는 공부", "정인": "문서·자격·책과 어머니의 보살핌",
}
_SEASON = {"寅": "봄", "卯": "봄", "辰": "봄", "巳": "여름", "午": "여름", "未": "여름",
           "申": "가을", "酉": "가을", "戌": "가을", "亥": "겨울", "子": "겨울", "丑": "겨울"}


def _mulsang_scene(row):
    if not isinstance(row, dict) or not row.get("day_stem"):
        return ""
    day_stem = row["day_stem"]
    month_branch = row.get("month_branch", "")
    counts = _elem_counts(row)
    strong = max(["목", "화", "토", "금", "수"], key=lambda e: counts.get(e, 0))
    weak = [e for e in ["목", "화", "토", "금", "수"] if counts.get(e, 0) == 0]
    stem_classic, stem_modern = STEM_MULSANG.get(day_stem, ("", ""))
    branch_classic, _ = BRANCH_MULSANG.get(month_branch, ("", ""))
    season = _SEASON.get(month_branch, "")
    text = (f"물상으로 보면 {stem_classic}({stem_modern})인 일간이 "
            f"{season}의 {branch_classic} 위에 놓인 형상입니다. ")
    text += (f"원국은 {ELEM_MULSANG[strong][0]}의 물상({ELEM_MULSANG[strong][1]})이 두드러지고")
    if weak:
        w = weak[0]
        text += f", {ELEM_MULSANG[w][0]}의 물상({ELEM_MULSANG[w][1]})이 비어 있어 그 영역을 채울 때 삶이 균형을 찾습니다."
    else:
        text += " 오행 물상이 골고루 갖춰져 있습니다."
    return text


def _mulsang_topic(question, row):
    if not isinstance(row, dict) or not row.get("day_stem"):
        return ""
    q = (question or "").lower()
    layers = _yongsin_layers(row)
    yong = layers["최종"]
    yong_classic, yong_modern = ELEM_MULSANG[yong]
    gods = _god_counts(row)
    rels = _relations(row)
    has_chung = any(r[3] == "충" for r in rels)
    has_hap = any(r[3] in ("천간합", "육합", "삼합", "반합") for r in rels)

    if any(k in q for k in ["부동산", "집", "땅", "매매", "아파트", "전세", "월세", "이사", "주거"]):
        text = (f"물상으로 집은 토의 물상, 곧 대지와 건물입니다. 이 명식은 용신이 {yong} 기운이라 "
                f"{yong_classic}의 물상({yong_modern})이 닿는 집과 땅이 맞습니다. ")
        if gods.get("인성", 0) >= 1:
            text += "인성이라는 문서의 물상이 있어 계약서와 등기를 꼼꼼히 챙길 때 집 운이 열립니다. "
        else:
            text += "인성이라는 문서의 물상이 약해, 계약과 등기 확인을 남에게 맡기지 말고 직접 챙기셔야 합니다. "
        if has_chung:
            text += "원국에 충이 있어 이사·매매처럼 자리가 바뀌는 일이 생기기 쉬우니, 서두른 계약보다 한 번 더 확인한 계약이 좋습니다. "
        if has_hap:
            text += "합이 있어 한 번 맺은 집 인연은 오래 묶이는 편입니다. "
        return text
    if any(k in q for k in ["옷", "패션", "쇼핑", "신발", "가방", "스타일"]):
        color = {"목": "청록·연두", "화": "붉은 계열·자주", "토": "베이지·황토", "금": "흰색·실버", "수": "검정·네이비"}[yong]
        text = (f"물상으로 옷은 목의 섬유와 금의 브랜드가 만나는 물건입니다. 이 명식은 용신이 {yong} 기운이라 "
                f"{color} 계열 옷이 얼굴과 운을 살립니다. ")
        if "도화" in _sinsal(row):
            text += "도화가 있어 옷차림으로 매력이 드러나는 명식이라, 꾸미는 투자가 인연과 일로 돌아옵니다. "
        if gods.get("재성", 0) >= 2:
            text += "재성이 강해 좋은 물건을 알아보는 눈이 있으니, 싼 것 여러 개보다 오래 입는 한 벌이 돈이 됩니다. "
        return text
    if any(k in q for k in ["공부", "시험", "책", "학업", "자격증", "수능", "고시", "유학"]):
        text = (f"물상으로 공부는 목의 책상과 책, 수의 지혜가 흐르는 물상입니다. 용신이 {yong} 기운이라 "
                f"{yong_classic}의 물상({yong_modern})과 닿는 공부 환경이 맞습니다. ")
        if any("문창" in s for s in _sinsal(row)):
            text += "문창귀인이 있어 글과 시험에서 빛나는 명식입니다. "
        if gods.get("인성", 0) >= 2:
            text += "인성이라는 문서의 물상이 강해 자격·시험·책 공부가 무기가 됩니다. "
        elif gods.get("식상", 0) >= 2:
            text += "식상이 강해 외우기보다 말하고 써서 출력할 때 공부가 몸에 붙습니다. "
        return text
    if any(k in q for k in ["재물", "돈", "투자", "자산", "재테크", "금전", "사업", "창업"]):
        text = (f"물상으로 돈은 금의 보석과 수의 흐름입니다. 이 명식은 용신이 {yong} 기운이라 "
                f"{yong_modern} 쪽에서 돈의 물상이 열립니다. ")
        return text
    if any(k in q for k in ["결혼", "연애", "배우자", "인연", "궁합", "애정"]):
        spouse = "관성" if row.get("gender") == "여" else "재성"
        return f"물상으로 배우자는 {spouse}의 물상, 곧 {GOD_MULSANG.get('정관' if spouse=='관성' else '정재','')}의 모습으로 다가옵니다. "
    if any(k in q for k in ["직업", "이직", "승진", "일", "취업", "회사"]):
        return (f"물상으로 일은 용신 {yong} 기운의 물상인 {yong_modern} 분야에서 형상이 잡힙니다. "
                f"고전으로 보면 {yong_classic}을 다루는 일이 맞습니다. ")
    if any(k in q for k in ["건강", "몸", "병원", "아프"]):
        return f"물상으로 몸은 {yong_classic}의 물상이 부족할 때 신호를 보냅니다. {yong_modern}과 닿는 생활 습관이 개운입니다. "
    return _mulsang_scene(row) + " "


def _topic_fact(question, row):
    return _topic_fact_v2(question, row) + _mulsang_topic(question, row)


# --- 풀이 엔진 v4: 시기·판정·주제 확장·상담 연결 ---
CONSULT_LINE = ("더 깊이 보고 싶으시면 선생님이 명식 전체를 놓고 직접 보는 1:1 상담이 있습니다. "
                "10분 12,000원부터이며, 상담 예약은 https://nawoon.onrender.com/?tab=reserve 에서 하실 수 있어요.")
CONSULT_STRONG = ("이 질문은 명식 전체와 상대·상황까지 함께 봐야 정확합니다. "
                  "선생님 1:1 상담(10분 12,000원부터)으로 이어가시면 더 깊이 봐드립니다. "
                  "상담 예약: https://nawoon.onrender.com/?tab=reserve")
_SENSITIVE = ["이혼", "소송", "사망", "죽", "임신", "출산", "진단", "수술", "사고", "자살",
              "파산", "로또", "주식 종목", "코인", "합격할까", "떨어질까", "헤어질까"]
_JOB_BY_ELEM = {
    "목": "교육·출판·상담·패션·가구·식물 관련 일",
    "화": "미디어·방송·IT·조명·뷰티·홍보 관련 일",
    "토": "부동산·건설·요식·중개·플랫폼 관련 일",
    "금": "금융·기계·자동차·의료기기·브랜드 관련 일",
    "수": "무역·유통·여행·상담·데이터 관련 일",
}
_HEALTH_BY_ELEM = {
    "목": "간·담·눈과 근육", "화": "심장·혈압·눈과 수면", "토": "위장·소화와 피부",
    "금": "폐·호흡기와 대장", "수": "신장·방광과 허리·뼈",
}


def _year_ganzhi(year):
    i = (int(year) - 1984) % 60
    return STEMS[i % 10] + BRANCHES[i % 12]


def _timing_years(row, group=None, elem=None, span=8):
    day_stem = row.get("day_stem", "")
    out = []
    start = _now_kst().year
    for y in range(start, start + span + 1):
        gz = _year_ganzhi(y)
        gods = [get_sipsung_label(day_stem, gz[0]), get_sipsung_label(day_stem, gz[1])]
        groups = [_GOD_GROUP.get(g, g) for g in gods]
        elems = [ELEMENT.get(gz[0]), ELEMENT.get(gz[1])]
        if (group and group in groups) or (elem and elem in elems):
            out.append((y, gz, gods))
    return out


def _timing_sentence(row, group, label):
    years = _timing_years(row, group=group)
    if not years:
        return ""
    near = years[:3]
    parts = ", ".join(f"{y}년 {gz}({STEM_HANGUL.get(gz[0],'')}{BRANCH_HANGUL.get(gz[1],'')})" for y, gz, _ in near)
    return f"시기: {label} 기운이 들어오는 해는 {parts}입니다. 큰 결정은 이 해들에 배치하시면 흐름을 탑니다. "


def _verdict_sentence(question, row):
    q = (question or "").lower()
    if not any(k in q for k in ["해도", "될까", "괜찮", "사도", "팔아도", "시작해도", "옮겨도", "선택"]):
        return ""
    layers = _yongsin_layers(row)
    gz = _year_ganzhi(_now_kst().year)
    elems = [ELEMENT.get(gz[0]), ELEMENT.get(gz[1])]
    if layers["최종"] in elems:
        return (f"결론부터 말씀드리면, 올해는 용신 {layers['최종']} 기운이 들어오는 해라 "
                f"준비가 됐다면 움직여도 좋은 흐름입니다. 다만 계약과 문서는 한 번 더 확인하세요. ")
    if layers["기신"] in elems:
        return (f"결론부터 말씀드리면, 올해는 기신 {layers['기신']} 기운이 강한 해라 "
                f"무리한 시작보다 준비와 점검에 무게를 두는 편이 안전합니다. ")
    return "결론부터 말씀드리면, 올해 흐름은 중간이라 준비한 만큼 결과가 나오는 해입니다. 서두르지만 않으면 됩니다. "


def _classify(question):
    q = (question or "").lower()
    table = [
        ("올해", ["올해", "내년", "신년", "운세", "대운", "세운"]),
        ("자녀", ["자녀", "아들", "딸", "아이", "육아"]),
        ("부모", ["부모", "어머니", "아버지", "엄마", "아빠"]),
        ("형제", ["형제", "친구", "동료", "사람 관계", "인간관계"]),
        ("이동", ["자동차", "여행", "이동", "유학", "해외", "역마"]),
        ("장사", ["장사", "음식점", "가게", "매출", "손님"]),
        ("돈", ["재물", "돈", "투자", "자산", "재테크", "금전"]),
        ("연애", ["결혼", "연애", "배우자", "인연", "궁합", "애정", "재회"]),
        ("일", ["사업", "창업", "동업", "자영업", "이직", "승진", "직업", "취업", "회사", "일"]),
        ("건강", ["건강", "몸", "병원", "질병", "아프"]),
        ("부동산", ["부동산", "집", "땅", "매매", "아파트", "전세", "월세", "이사"]),
        ("옷", ["옷", "패션", "쇼핑", "신발", "가방", "스타일"]),
        ("공부", ["공부", "시험", "책", "학업", "자격증", "수능", "고시"]),
        ("풍수", ["풍수", "집터", "인테리어", "배치", "현관", "침실", "책상"]),
        ("점성", ["점성", "별자리", "태양궁", "상승궁", "행성"]),
        ("마음", ["힘들", "우울", "감정", "기복", "불안", "스트레스", "고민", "포기", "희망"]),
    ]
    for key, words in table:
        if any(w in q for w in words):
            return key
    return ""


def _extra_topic_fact(key, row):
    day_stem = row.get("day_stem", "")
    gods = _god_counts(row)
    layers = _yongsin_layers(row)
    if key == "올해":
        y = _now_kst().year
        gz = _year_ganzhi(y)
        g1, g2 = get_sipsung_label(day_stem, gz[0]), get_sipsung_label(day_stem, gz[1])
        elems = [ELEMENT.get(gz[0]), ELEMENT.get(gz[1])]
        flow = ("용신 기운이 들어와 일이 풀리는 해" if layers["최종"] in elems
                else "기신 기운이 강해 무리하지 말아야 하는 해" if layers["기신"] in elems
                else "준비한 만큼 결과가 나오는 해")
        return (f"{y}년 {gz}({STEM_HANGUL.get(gz[0],'')}{BRANCH_HANGUL.get(gz[1],'')}) 세운은 "
                f"천간 {g1}·지지 {g2}의 해로, {flow}입니다. ")
    if key == "자녀":
        god = "식상" if row.get("gender") == "여" else "관성"
        hour_god = get_sipsung_label(day_stem, row.get("hour_stem", ""))
        return (f"자녀는 {god}과 시주로 봅니다. 시주 천간이 {hour_god}이라 자녀와의 인연이 그 기질로 드러나고, "
                f"{god}이 {'강해 자녀에게 쏟는 마음이 큽니다' if gods.get(god,0)>=2 else '약해 자녀와 거리를 두는 편이 편합니다'}. ")
    if key == "부모":
        return (f"부모는 인성과 년·월주로 봅니다. 인성이 {gods.get('인성',0)}개라 "
                f"{'윗사람과 문서의 도움을 받는 구조입니다' if gods.get('인성',0)>=1 else '스스로 서는 힘이 강하고 부모 도움은 적은 구조입니다'}. ")
    if key == "형제":
        return (f"사람 관계는 비겁으로 봅니다. 비겁이 {gods.get('비겁',0)}개라 "
                f"{'주변 사람이 많고 나눠 갖는 일도 많습니다' if gods.get('비겁',0)>=3 else '소수의 깊은 관계가 맞는 명식입니다'}. ")
    if key == "이동":
        sal = _sinsal(row)
        return ("역마가 있어 이동·여행·해외에서 기회가 열리는 명식입니다. " if "역마" in sal
                else "역마가 강하지 않아 한자리에 뿌리내릴 때 운이 쌓이는 명식입니다. ")
    if key == "장사":
        return (f"장사는 식신과 재성으로 봅니다. 식상이 {gods.get('식상',0)}개, 재성이 {gods.get('재성',0)}개라 "
                f"{'먹거리·서비스로 손님을 끄는 구조입니다' if gods.get('식상',0)>=1 and gods.get('재성',0)>=1 else '단골과 입소문을 만드는 통로를 따로 설계해야 합니다'}. ")
    if key == "일":
        gyeok, _, _ = _gyeokguk(row)
        return (f"직업 적성은 {gyeok}과 용신 {layers['최종']} 기운으로 보면 {_JOB_BY_ELEM[layers['최종']]}이 맞습니다. ")
    if key == "건강":
        counts = _elem_counts(row)
        weak = min(["목", "화", "토", "금", "수"], key=lambda e: counts.get(e, 0))
        return (f"몸은 약한 {weak} 기운과 닿은 {_HEALTH_BY_ELEM[weak]} 쪽 신호를 먼저 챙기시면 좋습니다. "
                f"진단은 병원이, 생활 습관은 명식이 돕는 영역입니다. ")
    if key == "돈":
        patterns = dict(_patterns(row))
        if "식신생재" in patterns:
            return "돈 버는 방식은 내 기술·표현·서비스를 파는 식신생재형이 맞습니다. "
        if gods.get("편재", 0) or _specific_gods(row).get("편재", 0):
            return "돈 버는 방식은 크게 오가는 편재형이라, 기회 포착은 좋으나 지키는 장치가 필요합니다. "
        return "돈 버는 방식은 차곡차곡 모으는 정재형이 맞습니다. "
    return ""


# --- 풀이 엔진 v5: 현실 조언 항목별 구체 답 + 근거 표시 ---
_ELEM_DIR = {"목": "동쪽·동남쪽", "화": "남쪽", "토": "중앙·남서쪽", "금": "서쪽·북서쪽", "수": "북쪽"}
_ELEM_BUILDING = {
    "목": "목조·친환경 자재 건물", "화": "유리·조명이 밝은 건물", "토": "벽돌·콘크리트 건물",
    "금": "철골·스틸 구조 건물", "수": "물가·유연한 구조의 건물",
}
_ELEM_FLOOR_NUM = {"목": "3·8", "화": "2·7", "토": "5·10", "금": "4·9", "수": "1·6"}
_ELEM_LOOK = {
    "목": ("키가 크고 단정한 인상", "곧고 성장 지향적", "교육·출판·패션·가구"),
    "화": ("밝고 화려한 인상", "표현이 빠르고 열정적", "미디어·IT·뷰티·홍보"),
    "토": ("듬직하고 안정적인 인상", "신중하고 현실적", "부동산·건설·요식·중개"),
    "금": ("깔끔하고 세련된 인상", "원칙적이고 결단이 빠름", "금융·기계·의료·브랜드"),
    "수": ("부드럽고 유연한 인상", "지혜롭고 적응력이 좋음", "유통·무역·상담·데이터"),
}


def _month_ganzhi(year, month):
    branch = BRANCHES[month % 12]
    year_stem_idx = STEMS.index(_year_ganzhi(year)[0])
    start = (year_stem_idx % 5) * 2 + 2
    stem = STEMS[(start + (month - 2)) % 10]
    return stem + branch


def _month_timing(row, group=None, elem=None, span=14):
    day_stem = row.get("day_stem", "")
    now = _now_kst()
    out = []
    y, m = now.year, now.month
    for _ in range(span):
        gz = _month_ganzhi(y, m)
        gods = [get_sipsung_label(day_stem, gz[0]), get_sipsung_label(day_stem, gz[1])]
        groups = [_GOD_GROUP.get(g, g) for g in gods]
        elems = [ELEMENT.get(gz[0]), ELEMENT.get(gz[1])]
        if (group and group in groups) or (elem and elem in elems):
            out.append(f"{y}년 {m}월({gz} {STEM_HANGUL.get(gz[0],'')}{BRANCH_HANGUL.get(gz[1],'')}월)")
        m += 1
        if m > 12:
            m = 1
            y += 1
    return out[:3]


def _day_timing(row, group=None, elem=None, span=75):
    from datetime import date, timedelta as _td
    day_stem = row.get("day_stem", "")
    base = date(2000, 1, 1)
    base_idx = 54
    today = _now_kst().date()
    out = []
    for i in range(span):
        d = today + _td(days=i)
        idx = (base_idx + (d - base).days) % 60
        gz = STEMS[idx % 10] + BRANCHES[idx % 12]
        gods = [get_sipsung_label(day_stem, gz[0]), get_sipsung_label(day_stem, gz[1])]
        groups = [_GOD_GROUP.get(g, g) for g in gods]
        elems = [ELEMENT.get(gz[0]), ELEMENT.get(gz[1])]
        if (group and group in groups) or (elem and elem in elems):
            out.append(f"{d.month}월 {d.day}일({gz} {STEM_HANGUL.get(gz[0],'')}{BRANCH_HANGUL.get(gz[1],'')}일)")
            if len(out) >= 3:
                break
    return out


def _when_lines(row, group, label):
    years = _timing_years(row, group=group)
    ytxt = ", ".join(f"{y}년 {gz}" for y, gz, _ in years[:3]) or "가까운 해에는 약함"
    months = _month_timing(row, group=group)
    days = _day_timing(row, group=group)
    return (f"시기: {label} 해는 {ytxt}. 달로는 {', '.join(months) if months else '용신 달을 보세요'}. "
            f"날짜로는 {', '.join(days) if days else '용신 일진을 보세요'}가 좋습니다. "
            f"(근거: {label} 기운이 들어오는 세운·월운·일진)\n")


def _concrete_answer_v5(question, row):
    q = (question or "").lower()
    day_stem = row.get("day_stem", "")
    gods = _god_counts(row)
    spec = _specific_gods(row)
    layers = _yongsin_layers(row)
    yong, gisin = layers["최종"], layers["기신"]
    rels = _relations(row)
    patterns = dict(_patterns(row))
    strength, _, _ = _strength(row)
    day_branch_elem = ELEMENT.get(row.get("day_branch", ""), "")
    lines = []

    if any(k in q for k in ["부동산", "집", "땅", "매매", "아파트", "전세", "월세", "이사", "투자"]) and not any(k in q for k in ["결혼", "연애", "배우자", "인연"]):
        lines.append(_when_lines(row, "재성", "재성(돈·자산)"))
        lines.append(f"방향: {_ELEM_DIR[yong]}이 좋습니다. (근거: 용신 {yong} 기운의 방위)\n")
        lines.append(f"건물: {_ELEM_BUILDING[yong]}이 명식과 맞습니다. (근거: 용신 {yong}의 물상)\n")
        high = yong in ("금", "화")
        lines.append(f"층수: {'고층' if high else '저층·단층'}이 맞고, 수리학으로는 끝자리 {_ELEM_FLOOR_NUM[yong]}층"
                     f"(예: {_ELEM_FLOOR_NUM[yong].split('·')[0]}층, {_ELEM_FLOOR_NUM[yong].split('·')[1]}층)이 좋습니다. "
                     f"(근거: {yong}의 수리 {_ELEM_FLOOR_NUM[yong]})\n")
        if spec.get("편재", 0) >= 1:
            lines.append("매수 방식: 경매·공매·급매 같은 기회 물건에서 이득이 나는 구조입니다. 다만 권리 분석은 전문가와 함께 하세요. (근거: 편재가 드러남)\n")
        else:
            lines.append("매수 방식: 경매보다 일반매수가 안전합니다. 문서와 등기를 꼼꼼히 확인하세요. (근거: 정재·인성 중심 구조)\n")
        if day_branch_elem == yong:
            lines.append("명의: 배우자 명의나 공동명의가 유리합니다. (근거: 일지 오행이 용신과 같음)\n")
        elif day_branch_elem == gisin or gods.get("비겁", 0) >= 3:
            lines.append("명의: 본인 단독 명의가 안전합니다. 공동명의는 돈이 나눠지기 쉽습니다. (근거: 일지 오행이 기신이거나 비겁이 강함)\n")
        else:
            lines.append("명의: 본인 명의가 기본이고, 배우자와 상의해 공동으로 해도 무방합니다. (근거: 일지 오행이 중립)\n")
        sell = _timing_years(row, group="식상")
        lines.append(f"매도 시기: {', '.join(f'{y}년 {gz}' for y, gz, _ in sell[:2]) if sell else '식상 해'}에 파는 흐름이 좋습니다. (근거: 식상이 재성을 생하는 해)\n")
        if gods.get("인성", 0) >= 1 and gods.get("관성", 0) >= 1:
            lines.append("대출: 문서·신용이 받쳐 주는 구조라 대출 심사에 유리한 편입니다. 그래도 상환 계획 안에서만 빌리세요. (근거: 인성·관성이 함께 있음)\n")
        elif "재다신약" in patterns or gods.get("비겁", 0) >= 3:
            lines.append("대출: 무리한 대출은 피하세요. 돈이 나눠지거나 감당이 버거워지기 쉽습니다. (근거: 재다신약·비겁 과다 구조)\n")
        else:
            lines.append("대출: 소득 범위 안의 대출은 가능합니다. 금리와 상환액을 먼저 계산하세요. (근거: 재성 흐름 기준)\n")
        return "".join(lines)

    if any(k in q for k in ["이직", "승진", "합격", "취업", "직업", "사업", "창업", "직장"]) and not any(k in q for k in ["성격", "기질", "대인관계"]):
        group = "인성" if "합격" in q else "관성"
        lines.append(_when_lines(row, group, f"{group}"))
        if "상관견관" in patterns or gods.get("식상", 0) >= 3:
            lines.append("움직임의 성격: 자발적 이동이 맞습니다. 내 재능을 알아주는 자리로 스스로 옮기세요. (근거: 식상 강함·상관견관 구조)\n")
        elif any(r[3] == "충" for r in rels):
            lines.append("움직임의 성격: 조직 개편·발령 같은 타율적 변화가 오기 쉬우니, 미리 준비해 두면 위기가 기회가 됩니다. (근거: 원국 충)\n")
        else:
            lines.append("움직임의 성격: 제안이 와서 옮기는 흐름이 자연스럽습니다. (근거: 관성·인성 구조)\n")
        biz = gods.get("식상", 0) + spec.get("편재", 0) + (1 if "식신생재" in patterns else 0)
        job = gods.get("관성", 0) + gods.get("인성", 0)
        lines.append(f"사업 vs 직장: {'사업·자영업' if biz > job else '직장·조직'} 쪽이 명식과 맞습니다. "
                     f"(근거: 식상·편재 {biz} 대 관성·인성 {job})\n")
        lines.append(f"맞는 분야: {_JOB_BY_ELEM[yong]}입니다. (근거: 용신 {yong} 기운)\n")
        return "".join(lines)

    if any(k in q for k in ["연애", "결혼", "배우자", "인연", "궁합", "재회", "애정"]):
        spouse_group = "관성" if row.get("gender") == "여" else "재성"
        lines.append(_when_lines(row, spouse_group, "배우자성"))
        spouse_god = "정관" if row.get("gender") == "여" else "정재"
        if spec.get("편관" if row.get("gender") == "여" else "편재", 0) > spec.get(spouse_god, 0):
            spouse_god = "편관" if row.get("gender") == "여" else "편재"
        look, nature, jobf = _ELEM_LOOK[day_branch_elem or yong]
        lines.append(f"대상의 이미지: {look}, 성격은 {nature} 사람입니다. (근거: 배우자궁 일지 {row.get('day_branch','')}의 물상)\n")
        lines.append(f"직업·경제력: {jobf} 분야가 어울리고, 경제력은 "
                     f"{'안정적으로 모으는 편' if spouse_god in ('정재', '정관') else '크게 벌고 크게 쓰는 편'}입니다. (근거: 배우자성 {spouse_god})\n")
        chung_spouse = any(r[3] == "충" and "일주" in (r[1], r[2]) for r in rels)
        hap_spouse = any(r[3] in ("육합", "삼합", "반합") and "일주" in (r[1], r[2]) for r in rels)
        if chung_spouse:
            lines.append("결혼까지: 인연은 오지만 자리가 바뀌는 충이 있어, 결혼 전 생활 방식을 충분히 맞춰야 오래갑니다. 헤어진다면 이사·일 변화 같은 환경 변화가 계기가 되기 쉽습니다. (근거: 배우자궁 충)\n")
        elif hap_spouse:
            lines.append("결혼까지: 배우자궁에 합이 있어 한 번 맺으면 오래 묶이는 인연입니다. (근거: 배우자궁 합)\n")
        else:
            lines.append("결혼까지: 큰 충합이 없어 만남의 질이 결과를 정합니다. (근거: 배우자궁 평이)\n")
        lines.append(f"관계 유지법: 용신 {yong} 기운의 색과 방향({_ELEM_DIR[yong]})에서 데이트하고, "
                     f"{'말을 아끼고 한 박자 쉬는 것' if gods.get('식상',0)>=3 else '표현을 자주 하는 것'}이 핵심입니다. (근거: 용신·식상 분포)\n")
        if "결혼" in q:
            if gods.get("인성", 0) >= 1 and gods.get("재성", 0) >= 1:
                lines.append("집: 자가로 시작해도 문서 운이 받쳐 줍니다. (근거: 인성·재성 함께 있음)\n")
            else:
                lines.append("집: 전세로 시작해 목돈을 모은 뒤 자가로 옮기는 순서가 안전합니다. (근거: 인성·재성 중 하나가 약함)\n")
        return "".join(lines)

    if any(k in q for k in ["출산", "자녀", "아들", "딸", "아이"]):
        child_group = "식상" if row.get("gender") == "여" else "관성"
        lines.append(_when_lines(row, child_group, "자녀성"))
        cnt = gods.get(child_group, 0)
        lines.append(f"자녀 수: 명식상 {max(1, min(cnt, 3))}명 안팎의 인연이 드러납니다. 단정은 아니고 경향입니다. (근거: 자녀성 {child_group} {cnt}개와 시주)\n")
        yang = spec.get("식신" if row.get("gender") == "여" else "편관", 0)
        yin = spec.get("상관" if row.get("gender") == "여" else "정관", 0)
        lines.append(f"성별 경향: {'아들' if yang > yin else '딸' if yin > yang else '아들·딸 고른'} 기운이 조금 더 드러납니다. 경향일 뿐입니다. (근거: 자녀성 음양 분포)\n")
        lines.append(f"자녀 직업군: {_JOB_BY_ELEM[yong]} 쪽 재능이 보입니다. (근거: 용신 {yong} 기운)\n")
        lines.append("출산과 건강은 병원 진료를 먼저 따르시고, 명식은 시기 참고로만 보세요.\n")
        return "".join(lines)

    if any(k in q for k in ["성격", "기질", "운이 트", "돈을 모", "돈 모", "불리", "대인관계", "사람 관계", "어떻게 살"]):
        gyeok, _, _ = _gyeokguk(row)
        strong = max(["비겁", "식상", "재성", "관성", "인성"], key=lambda g: gods.get(g, 0))
        lines.append(f"성격·기질: {gyeok}에 {strong}이 강해 {GOD_MULSANG.get({'비겁':'비견','식상':'식신','재성':'정재','관성':'정관','인성':'정인'}[strong],'')}의 기질이 삶에서 반복됩니다. (근거: 격국과 십성 분포)\n")
        lines.append(_when_lines(row, None, "용신") if False else
                     f"운이 트이는 시기: 용신 {yong} 기운이 들어오는 해 {', '.join(f'{y}년 {gz}' for y, gz, _ in _timing_years(row, elem=yong)[:3])}입니다. (근거: 용신 세운)\n")
        lines.append(f"진행 방향: {_ELEM_DIR[yong]} 방향, {_JOB_BY_ELEM[yong]} 쪽으로 가세요. (근거: 용신 {yong})\n")
        if "식신생재" in patterns:
            lines.append("돈 모으는 법: 내 기술·표현·서비스를 팔아 버는 식신생재형입니다. 실력을 상품으로 만드세요. (근거: 식신생재 구조)\n")
        elif spec.get("편재", 0) >= 1:
            lines.append("돈 모으는 법: 크게 오가는 편재형이라 기회 포착은 좋으나, 번 돈을 지키는 자동 저축 장치가 필요합니다. (근거: 편재)\n")
        else:
            lines.append("돈 모으는 법: 차곡차곡 모으는 정재형입니다. 고정 수입과 저축 비율을 지키는 것이 부의 길입니다. (근거: 정재 중심)\n")
        biz = gods.get("식상", 0) + spec.get("편재", 0)
        job = gods.get("관성", 0) + gods.get("인성", 0)
        lines.append(f"사업 vs 직장: {'사업·자영업' if biz > job else '직장·조직'} 쪽이 맞습니다. (근거: 식상·편재 {biz} 대 관성·인성 {job})\n")
        lines.append(f"맞는 사람: 용신 {yong} 기운을 가진 사람, 곧 {_ELEM_LOOK[yong][1]} 사람이 곁에 있으면 운이 돕습니다. (근거: 용신 물상)\n")
        lines.append(f"사는 법: 기신 {gisin} 기운이 강한 해에는 무리하지 말고, 용신 해에 크게 움직이세요. (근거: 용신·기신)\n")
        return "".join(lines)

    if any(k in q for k in ["재물", "돈", "금전", "자산"]):
        lines.append(_when_lines(row, "재성", "재성(돈)"))
        if "식신생재" in patterns:
            lines.append("버는 법: 기술·표현·서비스를 파는 식신생재형입니다. (근거: 식신생재 구조)\n")
        lines.append(f"돈이 모이는 방향: {_ELEM_DIR[yong]}, 분야는 {_JOB_BY_ELEM[yong]}입니다. (근거: 용신 {yong})\n")
        return "".join(lines)

    return ""


# --- 풀이 엔진 v6: 풍수 + 점성학 ---
_ZODIAC = [
    ("양자리", "불", "화성", (3, 21), (4, 19)), ("황소자리", "흙", "금성", (4, 20), (5, 20)),
    ("쌍둥이자리", "공기", "수성", (5, 21), (6, 21)), ("게자리", "물", "달", (6, 22), (7, 22)),
    ("사자자리", "불", "태양", (7, 23), (8, 22)), ("처녀자리", "흙", "수성", (8, 23), (9, 22)),
    ("천칭자리", "공기", "금성", (9, 23), (10, 22)), ("전갈자리", "물", "명왕성", (10, 23), (11, 21)),
    ("사수자리", "불", "목성", (11, 22), (12, 21)), ("염소자리", "흙", "토성", (12, 22), (1, 19)),
    ("물병자리", "공기", "천왕성", (1, 20), (2, 18)), ("물고기자리", "물", "해왕성", (2, 19), (3, 20)),
]
_ELEM_TO_ZODIAC_ELEM = {"목": "공기", "화": "불", "토": "흙", "금": "흙", "수": "물"}
_FENGSHUI_ITEM = {
    "목": "식물·나무 가구·청록색 소품", "화": "밝은 조명·붉은 계열 포인트",
    "토": "도자기·베이지 톤·안정적인 가구 배치", "금": "금속 소품·흰색·정리된 수납",
    "수": "물그릇·어항·검정·네이비 포인트",
}


def _sun_sign(row):
    try:
        m, d = int(row.get("birth_month") or 0), int(row.get("birth_day") or 0)
    except Exception:
        return None
    if not m or not d:
        return None
    for name, elem, ruler, (m1, d1), (m2, d2) in _ZODIAC:
        if m1 <= m2:
            if (m == m1 and d >= d1) or (m == m2 and d <= d2) or (m1 < m < m2):
                return name, elem, ruler
        else:
            if (m == m1 and d >= d1) or (m == m2 and d <= d2) or m > m1 or m < m2:
                return name, elem, ruler
    return None


def _rising_sign(row):
    sun = _sun_sign(row)
    if not sun:
        return ""
    try:
        hour = int(row.get("birth_hour", 12) or 12)
    except Exception:
        hour = 12
    sun_idx = [z[0] for z in _ZODIAC].index(sun[0])
    asc_idx = (sun_idx + round((hour - 6) / 2)) % 12
    return _ZODIAC[asc_idx][0]


def _transit_signs():
    now = _now_kst()
    y, m = now.year, now.month
    jupiter = {(2024, 6): "쌍둥이자리", (2025, 6): "게자리", (2026, 7): "사자자리",
               (2027, 7): "처녀자리", (2028, 8): "천칭자리", (2029, 8): "전갈자리", (2030, 9): "사수자리"}
    jup = "쌍둥이자리"
    for (yy, mm), sign in sorted(jupiter.items()):
        if (y, m) >= (yy, mm):
            jup = sign
    saturn = "물고기자리" if (y, m) < (2026, 2) else "양자리" if (y, m) < (2028, 4) else "황소자리"
    return jup, saturn


def _astrology_lines(row):
    sun = _sun_sign(row)
    if not sun:
        return ""
    name, elem, ruler = sun
    rising = _rising_sign(row)
    jup, sat = _transit_signs()
    day_elem = ELEMENT.get(row.get("day_stem", ""), "")
    match = "사주 일간 오행과 점성 원소가 같은 방향이라 기질이 한쪽으로 분명합니다" \
        if _ELEM_TO_ZODIAC_ELEM.get(day_elem) == elem else \
        "사주 일간 오행과 점성 원소가 서로 달라, 겉모습과 속마음의 결이 다르게 드러납니다"
    return (f"점성학: 태양은 {name}({elem} 원소, 지배 행성 {ruler}), 상승궁은 {rising} 근처입니다. {match}. "
            f"(근거: 출생일 태양궁·출생시각 상승궁)\n"
            f"현재 하늘: 목성은 {jup}, 토성은 {sat}에 있어 확장과 책임의 주제가 그 영역에서 움직입니다. "
            f"(근거: 현재 행성 위치)\n")


def _fengshui_lines(row):
    layers = _yongsin_layers(row)
    yong, gisin = layers["최종"], layers["gisin"] if "gisin" in layers else layers["기신"]
    return (f"풍수 방향: 현관과 책상은 {_ELEM_DIR[yong]}을 향하게, 침대 머리는 {_ELEM_DIR[yong]} 쪽 벽에 두세요. "
            f"(근거: 용신 {yong} 방위)\n"
            f"풍수 배치: 집 안에 {_FENGSHUI_ITEM[yong]}을 두면 용신 기운이 돕니다. "
            f"주방의 불과 화장실의 물은 서로 마주 보지 않게 하고, 현관은 밝고 비워 두세요. (근거: 오행 상생 배치)\n"
            f"피할 것: {_ELEM_DIR[gisin]} 방향의 큰 공사·이사 결정은 기신 해에 서두르지 마세요. (근거: 기신 {gisin} 방위)\n")


def _concrete_answer(question, row):
    base = _concrete_answer_v5(question, row)
    q = (question or "").lower()
    extra = ""
    if any(k in q for k in ["풍수", "집터", "묘", "인테리어", "배치", "현관", "침실", "책상"]):
        extra += _fengshui_lines(row)
    if any(k in q for k in ["점성", "별자리", "태양궁", "상승궁", "행성"]):
        extra += _astrology_lines(row)
    if any(k in q for k in ["부동산", "집", "이사", "아파트", "전세", "월세"]) and "풍수" not in q:
        extra += _fengshui_lines(row)
    if any(k in q for k in ["연애", "결혼", "성격", "기질", "대인관계"]) and "점성" not in q:
        extra += _astrology_lines(row)
    if base:
        return base + extra
    if extra:
        return extra
    return base


def generate_curated_answer(question, saju_context, row, raw_context):
    if not isinstance(row, dict):
        row = {}
    q = (question or "").lower()
    key = _classify(question)
    sensitive = any(k in q for k in _SENSITIVE)
    fact = _topic_fact(question, row) + _extra_topic_fact(key, row)
    cautions = _caution_list(row)
    caution = f"조심할 것은 이것입니다. {cautions[0]} " if cautions else ""

    openings = {
        "마음": "지금 많이 지쳐 있으시군요. 힘들 때는 힘들다고 말할 수 있는 용기가 필요합니다. ",
        "돈": "돈 걱정은 삶을 책임지고 있다는 신호입니다. 명식부터 정확히 보겠습니다. ",
        "연애": "인연 앞에서 조급해지는 마음은 자연스러운 일입니다. 명식의 인연 구조를 보겠습니다. ",
        "일": "새로운 도전을 앞두고 기대와 불안이 교차하시겠어요. 명식의 일 구조를 보겠습니다. ",
        "건강": "몸을 걱정하는 마음은 삶을 소중히 여기는 첫걸음입니다. ",
        "부동산": "집은 삶이 머무는 자리라 결정이 무겁습니다. 명식과 물상으로 보겠습니다. ",
        "옷": "옷은 몸에 닿는 물상이라 운에도 닿습니다. 명식으로 보겠습니다. ",
        "공부": "공부는 머리에 쌓이는 물상입니다. 명식의 공부 구조를 보겠습니다. ",
        "올해": "한 해의 흐름을 먼저 잡으면 결정이 쉬워집니다. 세운부터 보겠습니다. ",
        "자녀": "자녀 걱정은 부모 마음의 가장 깊은 자리입니다. 명식으로 보겠습니다. ",
    }
    closings = {
        "마음": "오늘은 큰 결정 대신 몸을 쉬게 하는 한 가지를 먼저 하세요. 흐름은 대운이 바뀔 때 반드시 달라집니다. ",
        "돈": "현금흐름을 먼저 정리하고, 큰 지출은 용신 기운이 들어오는 해로 배치하세요. ",
        "연애": "상대의 속도와 생활 리듬을 존중하는 사람이 진짜 인연입니다. 조급함이 가장 큰 적입니다. ",
        "일": "작은 검증으로 자신감을 쌓는 시기입니다. 감정이 격한 날에는 계약서에 도장 찍지 마세요. ",
        "건강": "수면·수분·규칙적 식사, 이 세 가지만 지켜도 큰 차이가 납니다. ",
        "부동산": "계약 전 등기와 문서 확인을 직접 하시고, 서두른 결정은 피하세요. ",
        "옷": "용신 색을 한 가지라도 걸치면 그날의 기운이 달라집니다. ",
        "공부": "결과보다 매일의 루틴이 성적을 만듭니다. 오늘 한 페이지부터 시작하세요. ",
    }

    if not key and not sensitive:
        body = ("솔직히 말씀드리면, 이 질문은 명식만으로 단정하기 어려운 영역입니다. "
                + _mulsang_scene(row) + " "
                + "돈·연애·일·건강·부동산·공부처럼 주제를 좁혀 다시 물어보시면 명식 근거로 정확히 답해드립니다. ")
        return body + CONSULT_STRONG

    opening = openings.get(key, "명식 근거부터 보겠습니다. ")
    concrete = _concrete_answer(question, row)
    if concrete:
        body = opening + _verdict_sentence(question, row) + "\n" + concrete
        body += caution + closings.get(key, "자신의 기질을 이해하고 받아들일 때, 비로소 운명의 주인이 될 수 있습니다. ")
        body += CONSULT_STRONG if sensitive else CONSULT_LINE
        return body
    body = opening + _verdict_sentence(question, row) + fact

    timing_group = {"돈": "재성", "연애": "관성" if row.get("gender") == "여" else "재성",
                    "일": "관성", "공부": "인성", "부동산": "인성", "장사": "재성"}.get(key)
    if timing_group and any(k in q for k in ["언제", "시기", "몇 년", "올해", "내년"]):
        body += _timing_sentence(row, timing_group, timing_group)
    body += caution + closings.get(key, "자신의 기질을 이해하고 받아들일 때, 비로소 운명의 주인이 될 수 있습니다. ")
    body += CONSULT_STRONG if sensitive else CONSULT_LINE
    return body


def _call_gemini_api(api_key, prompt):
    key = (api_key or "").strip()
    if not key:
        return None
    model_candidates = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]

    if HAS_GENAI_NEW:
        try:
            client = genai_new.Client(api_key=key)
            for m_name in model_candidates:
                try:
                    resp = client.models.generate_content(model=m_name, contents=prompt)
                    txt = getattr(resp, "text", None)
                    if txt and txt.strip():
                        return txt.strip()
                except Exception:
                    continue
        except Exception:
            pass

    if HAS_GENAI_LEGACY:
        try:
            genai_legacy.configure(api_key=key)
            for m_name in model_candidates:
                try:
                    model = genai_legacy.GenerativeModel(m_name)
                    resp = model.generate_content(prompt)
                    txt = getattr(resp, "text", None)
                    if txt and txt.strip():
                        return txt.strip()
                except Exception:
                    continue
        except Exception:
            pass

    return None


def chat_like_human(question, saju_context, mode="chat", row=None):
    raw_context = retrieve_knowledge(f"{saju_context} {question}", n_results=3)
    api_key = st.session_state.get("api_key", "") or _get_secret_api_key()
    saju_analysis = analyze_saju(row)
    facts = build_myeongshik_facts(row)

    if not api_key:
        if mode == "report" and isinstance(row, dict) and row:
            return generate_offline_ganmyeongji(row, raw_context), True
        return generate_curated_answer(question, saju_context, row, raw_context), True

    style = """
[풀이 방식 - 반드시 지킬 것]
1. 결론을 먼저 말하고, 그 근거가 되는 글자(일간·월지·십성·합충)를 직접 짚어 설명하세요. 근거 없는 일반론은 쓰지 마세요.
2. 오행 개수와 조후(조열/한랭), 십성 분포의 과다·부재, 합충형이 만드는 실제 삶의 모습을 연결하세요.
3. 현재 대운과 올해·내년 세운의 십성을 짚어, 지금 시기에 무엇이 풀리고 무엇을 조심해야 하는지 말하세요.
4. '조심할 것'을 구체적으로 2~3가지 말하고, 마지막은 희망과 실천 가능한 행동지침 1~2가지로 닫으세요.
5. 건강·투자·결혼을 단정하지 마세요. "~하기 쉬우니 챙기세요"처럼 조심할 점으로 표현하세요.
6. 전자책 발췌는 참고만 하고, 인용문처럼 따옴표로 옮기지 마세요.
7. 현실 조언을 항목별로 구체적으로 답하세요. 부동산이면 시기(년·월)·방향·건물 재질·층수(수리학)·경매/일반매수·명의·매도 시기·대출까지, 이직·합격·승진이면 시기(년·월)와 자발/타율 여부, 연애·결혼이면 시기·대상의 이미지·성격·직업·경제력·결혼 지속과 헤어짐 이유·관계 유지법·자가/전세, 출산이면 시기·자녀 수와 성별 경향·자녀 직업군, 성격·직업이면 운이 트이는 시기·돈 모으고 불리는 법·사업/직장 판정까지 답하세요. 각 항목 끝에 (근거: ...)를 붙이세요. 날짜와 수치는 경향으로 표현하고 단정하지 마세요.
8. 풍수와 점성학도 함께 보세요. 집·이사·배치 질문에는 용신 방위와 오행 상생 배치를, 성격·연애 질문에는 태양궁·상승궁과 현재 목성·토성 위치를 사주와 교차해 설명하세요.
"""
    if mode == "report":
        prompt = f"""
당신은 29년 경력의 노련한 명리학자이자 철학관 원장입니다.
사용자의 사주를 풀이한 '전통 간명지(看命紙)'를 작성해 주세요.
'명국(命局)의 대요', '타고난 성정(性情)', '직업과 재물(財物)', '조심할 것과 개운(開運)', '대운(大運)과 조언' 소제목으로 나누고, 차분하고 깊이 있는 문어체(~이다)로 작성하세요.
{style}
[사주 정보]: {saju_context}
[명식 근거 자료]:
{facts}
[원국 분석]: {saju_analysis}
[참고 전자책 발췌]: {raw_context}
"""
    else:
        prompt = f"""
당신은 심리학적 공감 능력과 정통 명리학을 겸비한 상담가입니다.
먼저 내담자의 감정에 한 문장으로 공감한 뒤, 명식 근거를 짚어 풀이하세요.
{style}
[사주 정보]: {saju_context}
[명식 근거 자료]:
{facts}
[원국 분석]: {saju_analysis}
[참고 전자책 발췌]: {raw_context}
[내담자의 고민]: {question}
"""

    ai_text = _call_gemini_api(api_key, prompt)
    if not ai_text:
        # 긴 프롬프트에서 실패하면 핵심 근거만 담은 짧은 프롬프트로 한 번 더 시도
        short_prompt = (
            "당신은 29년 경력 명리 상담가입니다. 아래 명식 근거를 짚어 결론 먼저, 조심할 것, "
            "행동지침 순서로 한국어로 풀이하세요. 건강·투자·결혼은 단정하지 마세요.\n"
            f"[명식 근거]\n{facts}\n[질문] {question if mode != 'report' else '사주 종합 분석'}"
        )
        ai_text = _call_gemini_api(api_key, short_prompt)
    if ai_text:
        cleaned = re.sub(r"\{[^{}]*\}", "", ai_text).strip()
        return cleaned, False

    if mode == "report" and isinstance(row, dict) and row:
        return generate_offline_ganmyeongji(row, raw_context), True
    return generate_curated_answer(question, saju_context, row, raw_context), True


def generate_offline_ganmyeongji(row, raw_context):
    if not isinstance(row, dict):
        row = {}
    day_stem = row.get("day_stem", "甲")
    gods = _god_counts(row)
    rels = _relations(row)
    cautions = _caution_list(row)
    layers = _yongsin_layers(row)
    elem = layers["최종"]
    gyeok, gyeok_god, 투출 = _gyeokguk(row)
    patterns = _patterns(row)
    sal = _sinsal(row)
    cur, _ = _current_dayun(row)

    myeongguk = analyze_saju(row)

    trait_map = {
        "비겁": "주관이 뚜렷하고 내 힘으로 서려는 기질이 강합니다. 다만 고집이 세지면 주변과 부딪히기 쉽습니다.",
        "식상": "표현력과 아이디어가 살아 있어, 말과 재능으로 길을 여는 사람입니다. 말이 앞설 때만 조심하면 됩니다.",
        "재성": "현실 감각이 좋고 결과와 실속을 챙기는 기질입니다. 돈과 사람의 가치를 읽는 눈이 있습니다.",
        "관성": "책임감과 체면, 원칙을 중시하는 기질입니다. 스스로에게 엄격해 지치기 쉬운 면이 있습니다.",
        "인성": "생각이 깊고 배우는 것을 좋아하며, 윗사람과 문서의 도움을 받는 기질입니다. 결정이 늦어지는 것만 조심하면 됩니다.",
    }
    strong = [g for g in ["비겁", "식상", "재성", "관성", "인성"] if gods.get(g, 0) >= 2]
    seongjeong = " ".join(trait_map[g] for g in strong[:2]) or trait_map.get("인성", "")
    stage = _twelve_stage(day_stem, row.get("day_branch", ""))
    if stage:
        seongjeong += f" 일지 12운성은 {stage}로, 배우자궁과 내 몸의 기운이 그 단계에 머뭅니다."
    if rels:
        seongjeong += f" 원국에 {', '.join(dict.fromkeys(n for n, _, _, _ in rels))}이 있어, 묶이는 인연과 바뀌는 자리를 함께 겪는 삶입니다."
    if sal:
        seongjeong += f" 신살로는 {', '.join(sal)}이 드러납니다."

    gyeok_text = (f"격국은 {gyeok}이며 월지 본기 {gyeok_god}이 "
                  f"{'천간에 투출해 격이 분명합니다' if 투출 else '천간에 투출되지 않아 대운에서 투출될 때 격이 살아납니다'}. "
                  f"용신은 {elem} 기운, 희신은 {layers['희신']}, 기신은 {layers['기신']}입니다. "
                  f"{elem}·{layers['희신']} 기운이 들어오는 대운과 해에 일이 풀리고, {layers['기신']} 기운이 강한 해에는 무리하지 않는 것이 좋습니다.")
    if patterns:
        gyeok_text += " 구조 패턴으로는 " + " / ".join(f"{n} - {d}" for n, d in patterns) + " "

    job_wealth = _topic_fact("재물과 직업", row) or "재물과 직업은 대운에서 재성·관성이 들어올 때 크게 움직이는 구조입니다. "
    job_wealth += "급격한 확장보다 내실 있는 성장이 이 명식의 재물 구조에 맞습니다. 돈은 서두르지 않을 때 오히려 더 크게 모입니다."

    caution_text = " ".join(cautions) if cautions else "큰 결정을 감정이 격한 날에 내리지 않는 것이 가장 큰 개운입니다."
    lucky = {"목": "동쪽 방향, 청록색, 숲과 공원 산책", "화": "남쪽 방향, 붉은 계열 색, 햇빛과 사람 만나는 자리",
             "토": "중앙·남서쪽, 베이지·황토색, 규칙적인 생활 루틴", "금": "서쪽 방향, 흰색·실버, 정리와 결단",
             "수": "북쪽 방향, 검정·네이비, 물 가까이 쉬는 시간과 충분한 수분"}.get(elem, "")
    caution_text += f" 개운의 핵심은 {elem} 기운을 채우는 것으로, {lucky}이 도움이 됩니다."

    if cur:
        daeun = (f"지금은 {cur['ganzhi']}({cur['hangul']}) 대운({cur['start_age']}~{cur['end_age']}세)으로, "
                 f"천간 {get_sipsung_label(day_stem, cur['ganzhi'][0])}·지지 {get_sipsung_label(day_stem, cur['ganzhi'][1])}의 흐름입니다. ")
        inter = _dayun_interaction(row, cur["ganzhi"])
        if inter:
            daeun += inter + "입니다. "
    else:
        daeun = "대운의 방향이 바뀌는 시기에는 무리한 확장보다 다음 10년의 축을 정하는 데 집중하시면 좋습니다. "
    try:
        seun = [s for s in get_seun_list() if s["year"] in (_now_kst().year, _now_kst().year + 1)]
        for s in seun:
            if s["ganzhi"]:
                yong_mark = " 용신 기운이 들어오는 해라 큰 결정을 배치하기 좋습니다." if elem in (
                    ELEMENT.get(s["ganzhi"][0]), ELEMENT.get(s["ganzhi"][1])) else ""
                daeun += (f"{s['year']}년 {s['ganzhi']}({s['hangul']}) 세운은 "
                          f"{get_sipsung_label(day_stem, s['ganzhi'][0])}·{get_sipsung_label(day_stem, s['ganzhi'][1])}의 해입니다.{yong_mark} ")
    except Exception:
        pass
    daeun += "흔들리지 말고 나아가세요. 지금의 노력이 곧 단단한 결실로 이어집니다."

    return (
        f"<div class='ganmyeongji-section-title'>명국(命局)의 대요</div><div class='ganmyeongji-text'>{myeongguk}</div>"
        f"<div class='ganmyeongji-section-title'>격국과 용신(用神)</div><div class='ganmyeongji-text'>{gyeok_text}</div>"
        f"<div class='ganmyeongji-section-title'>물상(物象)으로 본 명식</div><div class='ganmyeongji-text'>{_mulsang_scene(row)} "
        f"{_mulsang_topic('부동산 집 매매', row)}{_mulsang_topic('옷 패션', row)}{_mulsang_topic('공부 시험', row)}</div>"
        f"<div class='ganmyeongji-section-title'>풍수(風水)와 점성학</div><div class='ganmyeongji-text'>{_fengshui_lines(row)}{_astrology_lines(row)}</div>"
        f"<div class='ganmyeongji-section-title'>타고난 성정(性情)</div><div class='ganmyeongji-text'>{seongjeong}</div>"
        f"<div class='ganmyeongji-section-title'>직업과 재물(財物)</div><div class='ganmyeongji-text'>{job_wealth}</div>"
        f"<div class='ganmyeongji-section-title'>조심할 것과 개운(開運)</div><div class='ganmyeongji-text'>{caution_text}</div>"
        f"<div class='ganmyeongji-section-title'>대운(大運)과 조언</div><div class='ganmyeongji-text'>{daeun}</div>"
    )


def format_to_ganmyeongji(text):
    if not text:
        return ""
    text = re.sub(r"^\s*\d+\.\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*[-*#]+\s*", "", text, flags=re.MULTILINE)
    paragraphs = text.split("\n")
    formatted_html = ""
    for p in paragraphs:
        p = p.strip()
        if not p:
            continue
        if len(p) < 34 and not p.endswith(("다.", "요.", "음.", "함.")):
            clean_title = re.sub(r"[\[\]\(\)0-9.*#]", "", p).strip()
            if clean_title:
                formatted_html += f"<div class='ganmyeongji-section-title'>{clean_title}</div>"
        else:
            formatted_html += f"<div class='ganmyeongji-text'>{p}</div>"
    return formatted_html


# ==========================================
# [5] UI 렌더링
# ==========================================
def _render_top_ticker():
    """상단 전광판 — 탭하면 2027 띠별 운세로 즉시 이동. 개인정보 0건."""
    if st.session_state.get("page") == "admin":
        return
    st.markdown(
        "<a class='nawoon-top-ticker' href='?tab=tti2027' target='_self' "
        "aria-label='2027년 내 띠 무료 확인하러 가기'>"
        "<span class='nawoon-ticker-track'>"
        "<span>✨ <b>2027 정미년 운세 공개</b> · 내 띠 3초 무료 확인 · 정통 고전 심층 풀이 · 크몽 일주 전자책</span>"
        "<span>🐑 <b>2027년, 내 띠는 합일까 주의일까?</b> · 내 띠 보기 →</span>"
        "<span>✨ <b>2027 정미년 운세 공개</b> · 내 띠 3초 무료 확인 · 정통 고전 심층 풀이 · 크몽 일주 전자책</span>"
        "<span>🐑 <b>2027년, 내 띠는 합일까 주의일까?</b> · 내 띠 보기 →</span>"
        "</span></a>",
        unsafe_allow_html=True,
    )


def _render_bottom_cta():
    """하단 고정 플로팅 CTA — 닫기 버튼(세션 동안 숨김). 개인정보 0건."""
    page = st.session_state.get("page")
    if page in ("admin", "chat") or st.session_state.get("hide_nawoon_cta"):
        return
    st.markdown(
        "<div class='nawoon-sticky-cta' role='region' aria-label='2027 띠별 운세 무료 확인'>"
        "<div class='nawoon-sticky-cta-copy'>"
        "<small>2027 정미년 · 매일 무료</small>"
        "<strong>내 띠는 합일까, 주의일까?</strong>"
        "</div>"
        "<a class='nawoon-sticky-cta-main' href='?tab=tti2027' target='_self'>내 띠 보기 →</a>"
        "</div>",
        unsafe_allow_html=True,
    )
    if st.button("✕", key="nawoon_cta_close", help="이 배너 닫기"):
        st.session_state["hide_nawoon_cta"] = True
        st.rerun()
    # 스크롤 방향 감지 → 본문 열람 중 배너 자동 숨김 (높이 0 iframe, 화면에는 보이지 않음)
    try:
        components.html(CTA_SCROLL_JS, height=0, scrolling=False)
    except Exception:
        pass


def nav_bar():
    if not st.session_state.get("_visit_counted"):
        st.session_state["_visit_counted"] = True
        try:
            _conn = _get_conn()
            _ensure_analytics_tables(_conn)
            _conn.execute(
                "INSERT INTO visits (visit_date, tab, created_at, source, session_hash) VALUES (?, ?, ?, ?, ?)",
                (_today_str(), st.session_state.get("page", "home"),
                 _now_kst().strftime("%Y-%m-%d %H:%M:%S"),
                 st.session_state.get("_visit_source", "직접 방문"),
                 _analytics_session_hash()),
            )
            _conn.commit(); _conn.close()
        except Exception:
            pass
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
        rem_text = f"잠금 <b>{rec['plan_tier']}</b> · 인증 필요"
    else:
        rem_text = f"플랜 <b>{effective_tier}</b> · 채팅 {max(0, effective_limit - used)}회"

    pillars_badge = ""
    topbar_html = (
        f'<div class="nawoon-topbar">'
        f'<div class="nawoon-brand"><span>☯ 나운명리</span><span class="nawoon-badge">사주 AI 챗봇{pillars_badge}</span></div>'
        f'<div class="plan-status-pill">{rem_text}</div>'
        f"</div>"
    )
    st.markdown(topbar_html, unsafe_allow_html=True)
    _render_top_ticker()
    # 모든 페이지 상단 상담예약 안내
    st.markdown(
        '<div style="margin:8px 0;padding:10px 12px;border:1px solid rgba(230,193,122,.55);border-radius:12px;background:rgba(230,193,122,.10);text-align:center;">'
        '<b>📞 선생님과 상담예약</b> · 입금 순으로 예약이 확정됩니다<br>'
        f'<a href="{KAKAO_CHANNEL_URL}" target="_blank" rel="noopener noreferrer" style="white-space:nowrap;color:#f7dc9c;font-weight:800;text-decoration:underline;">💛 카톡 상담하기 →</a> · '
        f'<a href="?tab=reserve{_auth_qs()}" target="_self" style="color:#f7dc9c;font-weight:800;text-decoration:underline;"><b>상담 예약하기 →</b></a> · '
        f'<a href="?tab=pdf{_auth_qs()}" target="_self" style="color:#f7dc9c;font-weight:800;text-decoration:underline;"><b>총운 PDF 20,000원 →</b></a> · '
        f'<a href="?tab=newsletter{_auth_qs()}" target="_self" style="color:#f7dc9c;font-weight:900;text-decoration:underline;"><b>💌 주간 운세 뉴스레터 무료 신청 →</b></a></div>',
        unsafe_allow_html=True,
    )

    nav_items = [
        ("home", "홈", '<path d="M3 10.5L12 3l9 7.5"/><path d="M5 9.5V20h14V9.5"/><path d="M9.5 20v-6h5v6"/>'),
        ("5way", "사주풀이", '<path d="M12 2.5l2.3 6.3 6.7 1.9-5 4.1 1.6 6.7L12 17.8 6.4 21.5 8 14.8 3 10.7l6.7-1.9z"/>'),
        ("games", "놀이터", '<rect x="3" y="7" width="18" height="12" rx="3"/><line x1="7.5" y1="13" x2="10.5" y2="13"/><line x1="9" y1="11.5" x2="9" y2="14.5"/><circle cx="15.5" cy="12" r="1"/><circle cx="17.5" cy="14" r="1"/>'),
        ("theater", "극장", '<rect x="3" y="5" width="18" height="14" rx="2.5"/><polygon points="10,9 15.5,12 10,15"/>'),
        ("pro", "AI분석", '<path d="M4 20V10"/><path d="M10 20V4"/><path d="M16 20v-7"/><path d="M22 20H2"/>'),
        ("chat", "상담", '<path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/>'),
        ("newsletter", "레터신청", '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/>'),
        ("premium", "회원", '<circle cx="12" cy="12" r="9"/><polygon points="15.5 8.5 13.8 13.8 8.5 15.5 10.2 10.2 15.5 8.5"/>'),
    ]
    # 관리자 탭은 일반 방문자 하단 내비게이션에서 뺀다. 관리자 기능은 그대로 두었고
    # ?tab=admin 주소로 직접 열거나 홈의 '연구소 관리자 메뉴'에서 들어갈 수 있다.

    def _nav_is_active(key):
        if cur == key:
            return True
        if key == "home" and cur == "birth":
            return True
        if key == "pro" and cur in ("result", "timeline", "daily"):
            return True
        if key == "premium" and cur == "member":
            return True
        return False

    _aqs = _auth_qs()
    links_html = "".join(
        f'<a class="nawoon-nav-link {"active" if _nav_is_active(key) else ""}" href="?tab={key}{_aqs}" target="_self"><svg viewBox="0 0 24 24">{svg_path}</svg><span>{label}</span></a>'
        for key, label, svg_path in nav_items
    )
    st.markdown(f'<nav class="nawoon-bottom-nav">{links_html}</nav>', unsafe_allow_html=True)
    _render_bottom_cta()


def bank_account_box_html():
    """55세 이상도 한눈에 보이는 큰 글씨 입금 계좌 박스.
    계좌번호는 버튼이 아닌 일반 글자라 길게 눌러 선택·복사할 수 있다."""
    return (
        "<div class='pay-account-box' role='group' aria-label='입금 계좌'>"
        "<div class='pay-account-label'>💳 입금 계좌</div>"
        f"<div class='pay-account-bank'>{BANK_NAME}</div>"
        f"<div class='pay-account-number'>{BANK_ACCOUNT_NUMBER}</div>"
        f"<div class='pay-account-holder'>예금주 <b>{BANK_ACCOUNT_HOLDER}</b></div>"
        "<div class='pay-account-hint'>계좌번호를 길게 눌러 복사할 수 있어요</div>"
        "</div>"
    )


ACCOUNT_EXPANDER_LABEL = "💳 구매·입금 계좌 보기 (클릭)"
ACCOUNT_ASK_NOTICE = "구매·예약 신청을 원하시면 아래 버튼을 눌러 입금 계좌를 확인하거나 카톡/문자로 문의해 주세요."


def render_account_expander():
    """입금 계좌는 첫 화면에 바로 노출하지 않고, 구매·예약 희망자가 직접
    눌러 펼쳤을 때(기본 접힘)만 보이도록 한다."""
    with st.expander(ACCOUNT_EXPANDER_LABEL, expanded=False):
        st.markdown(bank_account_box_html(), unsafe_allow_html=True)


def payment_guide_html(title="💳 입금 안내", note="", body=None, show_account=False):
    """입금·결제 안내 카드.
    기본(show_account=False)에서는 계좌번호를 바로 노출하지 않고 구매·예약 희망 안내와
    큰 카톡·문자 버튼만 보여주며, 계좌 박스는 render_account_expander() 클릭 시에만 펼쳐진다.
    show_account=True이면 확정 계좌(카카오뱅크 · 3333-20-5619090 · 예금주 김순자)를
    큰 글씨 박스로 바로 보여준다."""
    _sms = RESERVATION_PHONE.replace("-", "")
    _note = f"<div class='pay-guide-note'>{note}</div>" if note else ""
    _body = f"<div class='pay-guide-body'>{body}</div>" if body else ""
    if show_account:
        _account = bank_account_box_html()
        _after = (
            "<div class='pay-guide-after'>입금 후 <b>카카오톡 ‘" + KAKAO_CHANNEL_ID + "’</b> 또는 "
            f"<b>문자 {RESERVATION_PHONE}</b>로 <b>입금자명·신청 내용</b>을 남겨 주세요.</div>"
        )
    else:
        _account = ""
        _after = f"<div class='pay-guide-after'>{ACCOUNT_ASK_NOTICE}</div>"
    return (
        "<div class='pay-guide-card'>"
        f"<div class='pay-guide-title'>{title}</div>"
        f"{_note}"
        f"{_body}"
        f"{_account}"
        f"{_after}"
        "<div class='pay-btn-row'>"
        f"<a class='pay-btn pay-btn-kakao' href='{KAKAO_CHANNEL_URL}' target='_blank' rel='noopener noreferrer'>💛 카카오톡 ‘{KAKAO_CHANNEL_ID}’ 상담하기</a>"
        f"<a class='pay-btn pay-btn-sms' href='sms:{_sms}'>💬 문자 {RESERVATION_PHONE} 보내기</a>"
        "</div></div>"
    )


def _render_upsell_cta(prefix=""):
    """무료 콘텐츠(오늘 탭·AI 챗봇 탭) 하단에서 유료 상담·총운 PDF로 이어지는 큰 버튼."""
    st.markdown(
        "<div class='saju-card'>"
        "<div class='saju-title'><span>🔮 더 깊은 풀이가 필요할 때</span></div>"
        "<div style='color:#dbe4f5; font-size:15.5px; line-height:1.75;'>"
        "오늘 운세와 AI 답변은 무료 안내입니다. 내 상황까지 함께 보는 선생님 1:1 상담이나 "
        "2027년 신년 총운 PDF로 이어서 볼 수 있습니다.</div></div>",
        unsafe_allow_html=True,
    )
    if st.button("📞 1:1 상담 예약 · 10분 12,000원~", type="primary", use_container_width=True, key=f"{prefix}_upsell_reserve"):
        go("reserve")
    if st.button("📄 2027년 신년 총운 PDF · 20,000원", use_container_width=True, key=f"{prefix}_upsell_pdf"):
        go("pdf")


COUPANG_TRAVEL_ITEMS = [
    ("강릉 신라모노그램 호텔", "오션뷰 · 경포 솔향 온천 도보권", "1박 40만 원대~", "https://link.coupang.com/a/jYiZeewx08"),
    ("경주 성호리조트", "사우나 2인 무료 · 불국사 3.9km", "1박 11만 원대~", "https://link.coupang.com/a/jYi3XsrvNc"),
    ("제천 리솜 레스트리/포레스트", "2인 스파 패키지 포함 · 숲속 리조트", "1박 32만 원대~", "https://link.coupang.com/a/jYi6vafNWm"),
    ("제주신라호텔", "중문 바다 230m · 온천·수영장", "1박 49만 원대~", "https://link.coupang.com/a/jYja3nW9q8"),
    ("이천 테르메덴 온천 풀앤스파 종일권", "서울 근교 당일 온천 · 주중·주말 종일권", "1인 34,000원", "https://link.coupang.com/a/jYjgoY7RtY"),
]


def render_coupang_travel_section():
    """하단 정적 추천 섹션 — 「2027 정미년 개운 여행지 · 힐링 숙소 5곳」(쿠팡 트래블).
    플로팅/팝업 아님·본문 비간섭: 페이지 맨 아래 공통 푸터 바로 위에만 표시한다(관리자 제외).
    쿠팡 파트너스 대가성 문구는 링크 목록 바로 위에 표기, 링크는 새 창+sponsored. 개인정보 0건."""
    if st.session_state.get("page") == "admin":
        return
    cards = "".join(
        f"<a class='nw-travel-item' href='{u}' target='_blank' rel='noopener noreferrer sponsored' "
        f"aria-label='{n} — {p}, 쿠팡에서 보기 (새 창)'>"
        f"<span class='nw-travel-num' aria-hidden='true'>{i}</span>"
        f"<span class='nw-travel-body'>"
        f"<strong class='nw-travel-name'>{n}</strong>"
        f"<span class='nw-travel-desc'>{d}</span>"
        f"<span class='nw-travel-foot'><span class='nw-travel-price'>{p}</span>"
        f"<span class='nw-travel-go' aria-hidden='true'>쿠팡에서 보기 →</span></span>"
        f"</span></a>"
        for i, (n, d, p, u) in enumerate(COUPANG_TRAVEL_ITEMS, 1)
    )
    st.markdown(
        "<section class='nw-travel' aria-label='2027 정미년 개운 여행지 · 힐링 숙소 5곳 추천'>"
        "<div class='nw-travel-head'>"
        "<span class='nw-travel-kicker'>🛒 쿠팡 트래블 추천</span>"
        "<div class='nw-travel-title'>2027 정미년 <b>개운 여행지</b><br>힐링 숙소 5곳</div>"
        "<p class='nw-travel-sub'>지친 기운을 데우는 겨울 온천·스파·오션뷰 여행지</p>"
        "</div>"
        "<p class='nw-travel-disc'>이 영역의 숙소 링크는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.</p>"
        f"<div class='nw-travel-list'>{cards}</div>"
        "<p class='nw-travel-note'>※ 가격은 날짜·객실·와우회원 여부에 따라 변동될 수 있습니다. 운세 풀이와 별개의 여행 추천 정보입니다.</p>"
        "</section>",
        unsafe_allow_html=True,
    )


COUPANG_PRODUCT_ITEMS = [
    ("피지 세탁세제 2.1L", "12,300원", "https://link.coupang.com/a/jYVhsT8l5w"),
    ("스너글 섬유유연제 4L", "12,890원", "https://link.coupang.com/a/jYVjZcXRIG"),
    ("키루에 이동식 행거", "27,000원", "https://link.coupang.com/a/jYVk3IGgto"),
    ("잘풀리는집 화장지 30롤", "12,830원", "https://link.coupang.com/a/jYVlOZqceq"),
    ("유랑캐리어 여행용 캐리어", "114,990원", "https://link.coupang.com/a/jYVtsvJ1tY"),
    ("포켓형 핫팩 100g 15개", "5,200원", "https://link.coupang.com/a/jYVpkcW7I4"),
]


def render_coupang_products_banner():
    """홈 첫 화면 상단 쿠팡파트너스 제품 6개 배너. 대가성 문구를 링크 위에 표기, 새 창+sponsored."""
    cards = "".join(
        f"<a href='{u}' target='_blank' rel='noopener noreferrer sponsored' aria-label='{n} {pr}, 쿠팡에서 보기 (새 창)'>"
        f"<span class='nw-cp-name'>{n}</span><span class='nw-cp-price'>{pr}</span>"
        f"<span class='nw-cp-go' aria-hidden='true'>쿠팡에서 보기 →</span></a>"
        for n, pr, u in COUPANG_PRODUCT_ITEMS
    )
    st.markdown(
        "<section class='nw-cp-top' aria-label='쿠팡파트너스 인기 제품 추천'>"
        "<div class='nw-cp-top-head'><span class='nw-cp-top-kicker'>🛒 쿠팡 추천</span>"
        "<span class='nw-cp-top-title'>실시간 최저가 제품 6가지</span>"
        "<a href='?tab=coupang&utm_source=site&utm_medium=banner&utm_campaign=coupang_hub' "
        "style='color:#ffe9b8;font-size:13px;font-weight:900;'>전체 보기 →</a></div>"
        "<p class='nw-cp-disc'>이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.</p>"
        f"<div class='nw-cp-row'>{cards}</div>"
        "</section>",
        unsafe_allow_html=True,
    )


COUPANG_HUB_CATEGORIES = [
    ("🧺 살림", "매일 쓰는 생활용품 최저가", [
        ("피지 세탁세제 2.1L", "냄새제거 코튼향", "12,300원", "https://link.coupang.com/a/jYVhsT8l5w"),
        ("스너글 섬유유연제 4L", "초고농축 허거블 코튼", "12,890원", "https://link.coupang.com/a/jYVjZcXRIG"),
        ("잘풀리는집 화장지 30롤", "30m 맥스 클린", "12,830원", "https://link.coupang.com/a/jYVlOZqceq"),
    ]),
    ("✈️ 여행", "개운 여행 준비물과 힐링 숙소", [
        ("유랑캐리어 여행용 캐리어", "독일 Makrolon 폴리카보네이트", "114,990원", "https://link.coupang.com/a/jYVtsvJ1tY"),
        ("포켓형 핫팩 100g 15개", "겨울 여행 필수품", "5,200원", "https://link.coupang.com/a/jYVpkcW7I4"),
    ] + [(n, d, p, u) for n, d, p, u in COUPANG_TRAVEL_ITEMS]),
    ("🍀 개운 소품", "공간을 정리하는 소품", [
        ("키루에 이동식 행거", "바퀴형 수납 바구니 모자걸이", "27,000원", "https://link.coupang.com/a/jYVk3IGgto"),
        ("포켓형 핫팩 100g 15개", "손을 따뜻하게", "5,200원", "https://link.coupang.com/a/jYVpkcW7I4"),
    ]),
]


def page_coupang_hub():
    """쿠팡 전용 허브 — 카테고리별 정리, 대가성 문구 상단 표기. 채널 유입은 utm으로 추적."""
    st.markdown(
        "<section class='nw-travel' aria-label='쿠팡 추천 허브'>"
        "<div class='nw-travel-head'><span class='nw-travel-kicker'>🛒 쿠팡 추천 허브</span>"
        "<div class='nw-travel-title'>살림 · 여행 · <b>개운 소품</b></div>"
        "<p class='nw-travel-sub'>나운명리가 고른 실시간 최저가 제품 모음</p></div>"
        "<p class='nw-travel-disc'>이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.</p>"
        "</section>",
        unsafe_allow_html=True,
    )
    for title, sub, items in COUPANG_HUB_CATEGORIES:
        cards = "".join(
            f"<a class='nw-travel-item' href='{u}' target='_blank' rel='noopener noreferrer sponsored' "
            f"aria-label='{n} — {p}, 쿠팡에서 보기 (새 창)'>"
            f"<span class='nw-travel-num' aria-hidden='true'>{i}</span>"
            f"<span class='nw-travel-body'><strong class='nw-travel-name'>{n}</strong>"
            f"<span class='nw-travel-desc'>{d}</span>"
            f"<span class='nw-travel-foot'><span class='nw-travel-price'>{p}</span>"
            f"<span class='nw-travel-go' aria-hidden='true'>쿠팡에서 보기 →</span></span></span></a>"
            for i, (n, d, p, u) in enumerate(items, 1)
        )
        st.markdown(
            f"<section class='nw-travel' aria-label='{title}'><div class='nw-travel-head'>"
            f"<div class='nw-travel-title'>{title}</div><p class='nw-travel-sub'>{sub}</p></div>"
            f"<div class='nw-travel-list'>{cards}</div></section>",
            unsafe_allow_html=True,
        )
    st.markdown(
        "<p class='nw-travel-note'>※ 가격은 변동될 수 있습니다. "
        "운세 풀이와 별개의 추천 정보입니다.</p>",
        unsafe_allow_html=True,
    )
    if st.button("🏠 나운명리 홈으로", use_container_width=True, key="coupang_hub_home"):
        go("home")


def render_site_footer():
    """전 페이지 공통 고지 푸터 (AI 생성 참고/재미 안내, 확정 예언 아님)."""
    st.markdown(
        "<div class='nawoon-footer'>"
        "<div class='footer-line'>☯ <b>나운명리</b> · 사주 풀이와 오늘의 운세는 29년 실전 사례와 AI가 정리한 참고·재미 콘텐츠이며, "
        "확정된 미래나 결과를 보장하지 않습니다. 중요한 결정은 본인의 판단과 전문가 상담을 함께 하세요.</div>"
        f"<div class='footer-line'>문의: 카카오톡 ‘{KAKAO_CHANNEL_ID}’ · 무료 앱 https://nawoonone.github.io/nawoon-app/</div>"
        "</div>",
        unsafe_allow_html=True,
    )


def render_myeongshik_simple(row):
    if not isinstance(row, dict) or not row:
        return
    day_stem = row.get("day_stem", "甲")
    order = [
        ("時 (말년)", row.get("hour_stem"), row.get("hour_branch")),
        ("日 (본원)", row.get("day_stem"), row.get("day_branch")),
        ("月 (청년)", row.get("month_stem"), row.get("month_branch")),
        ("年 (초년)", row.get("year_stem"), row.get("year_branch")),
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

    elems = [
        ELEMENT[row[k]]
        for k in ["year_stem", "month_stem", "day_stem", "hour_stem", "year_branch", "month_branch", "day_branch", "hour_branch"]
        if row.get(k) in ELEMENT
    ]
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


def _render_seun_card(title="📅 세운 (연도별 흐름)", intro=""):
    cur_year = _now_kst().year
    seun_list = get_seun_list(cur_year)
    chips = []
    for item in seun_list:
        y = item["year"]
        gz = item["ganzhi"]
        if y == cur_year:
            chips.append(f"<span class='chip' style='border-color:#f7dc9c; background:rgba(118,35,30,0.45);'>{y} {gz} ★올해</span>")
        else:
            chips.append(f"<span class='chip'>{y} {gz}</span>")
    intro_html = f"<div style='font-size:13px; color:#b5bfd3; line-height:1.65; margin-bottom:10px;'>{intro}</div>" if intro else ""
    st.markdown(
        f"<div class='saju-card'><div class='saju-title'><span>{title}</span></div>{intro_html}<div>{''.join(chips)}</div></div>",
        unsafe_allow_html=True,
    )


def render_dayun_simple(dayun, forward=True, show_detail=False):
    if not dayun:
        return
    cells = []
    detail_rows = []
    cur_year = _now_kst().year
    for d in dayun:
        gz = d.get("ganzhi") or "??"
        hg = d.get("hangul") or gz
        stem, br = (gz[0], gz[1]) if len(gz) >= 2 else ("?", "?")
        st_yr = int(d.get("start_year", cur_year))
        is_cur = st_yr <= cur_year < st_yr + 10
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
    today_str = _now_kst().strftime("%Y년 %m월 %d일")
    phy, emo, intel = fort["bio"]["신체"], fort["bio"]["감정"], fort["bio"]["지성"]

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
        if intel >= phy
        else f"신체 리듬({int(phy*100):+d}%)이 활발한 날입니다. 가벼운 산책이나 현장 미팅, 정리 정돈처럼 몸을 움직이는 활동에서 행운이 따릅니다."
    )
    caution_tip = (
        f"감성 리듬({int(emo*100):+d}%)이 완만한 구간이므로 사소한 말에 예민해질 수 있습니다. 늦은 밤 감정적 연락이나 충동 지출은 미루세요."
        if emo < 0
        else "운기가 상승할수록 주변의 부탁이 늘어날 수 있습니다. 본인의 핵심 일정이 흔들리지 않도록 우선순위를 명확히 지키세요."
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
# ==========================================
# [6] 라운지: 5대 통합 풀이 · 운세 놀이터 · 유튜브 극장 · 운명 일기 (2026-12-24 전면 개편)
# ==========================================
def _fiveway_apply_birth(gender, cal, birth, hour_unknown, hour, minute, jasi="joja"):
    """5대 통합 풀이 입력 폼 → 명식 계산 후 세션에 보관 (기존 명식 등록과 같은 계산·저장 구조)."""
    solar_date = birth
    lunar_txt = ""
    if cal == "음력":
        lun = Lunar.fromYmd(birth.year, birth.month, birth.day)
        sd_l = lun.getSolar()
        solar_date = date(sd_l.getYear(), sd_l.getMonth(), sd_l.getDay())
        lunar_txt = f"{birth.year}.{birth.month:02d}.{birth.day:02d}"
    hh = 12 if hour_unknown else int(hour)
    mm = 0 if hour_unknown else int(minute)
    jasi = "yaja" if jasi == "yaja" else "joja"
    row, pillars4 = calculate_chart(solar_date, time(hh, mm), jasi=jasi)
    row["gender"] = gender
    row["birth_hour"] = hh
    row["birth_minute"] = mm
    row["has_hour"] = (not hour_unknown)
    row["jasi"] = jasi
    if hour_unknown:
        row["time_correction"] = None
    if cal == "음력":
        row["is_lunar_input"] = True
    if hour_unknown:
        pillars = f"{row['year_stem']}{row['year_branch']} {row['month_stem']}{row['month_branch']} {row['day_stem']}{row['day_branch']}"
        row["hour_stem"] = ""
        row["hour_branch"] = ""
    else:
        pillars = pillars4
    dayun, forward = compute_dayun(row, solar_date.year, gender, birth_hour=hh, birth_minute=mm)
    sy = int(row.get("birth_year") or solar_date.year)
    sm = int(row.get("birth_month") or solar_date.month)
    sd2 = int(row.get("birth_day") or solar_date.day)
    solar_label = f"양력 {sy}.{sm:02d}.{sd2:02d}"
    birth_label = (f"음력 {lunar_txt} → {solar_label}") if cal == "음력" else solar_label
    st.session_state.profile_pillars = pillars
    st.session_state.profile_row = row
    st.session_state.profile_meta = {
        "dayun": dayun, "forward": forward,
        "birth_year": sy, "birth_hour": hh, "birth_minute": mm,
        "has_hour": (not hour_unknown), "birth_label": birth_label,
        "is_lunar_input": (cal == "음력"),
        "jasi": jasi, "time_correction": row.get("time_correction"),
    }
    st.session_state.ai_result = ""
    st.session_state.show_5way_form = False
    try:
        _save_saju_persistence()
    except Exception:
        pass
    if is_current_member():
        try:
            save_member_profile()
        except Exception:
            pass



def _render_time_correction_badge(row, meta=None, has_hour=None):
    if has_hour is False:
        return
    tc = (row or {}).get("time_correction") or (meta or {}).get("time_correction")
    badge = tc.get("badge") if isinstance(tc, dict) else ""
    if not badge:
        return
    st.markdown(
        "<div class='time-corr-badge' style='display:inline-block;margin:6px 0 4px;padding:5px 12px;"
        "border-radius:999px;border:1px solid #e6c170;background:#e6c1701f;color:#f4d998;"
        f"font-weight:700;font-size:14px;line-height:1.45;'>🕐 {badge}</div>",
        unsafe_allow_html=True,
    )

def page_5way():
    nav_bar()
    row = st.session_state.get("profile_row") or {}
    pillars = st.session_state.get("profile_pillars") or ""
    meta = st.session_state.get("profile_meta") or {}
    has_profile = bool(pillars and isinstance(row, dict) and row.get("day_stem"))
    if (not has_profile) or st.session_state.get("show_5way_form"):
        st.markdown(_lounge.fiveway_intro_html(), unsafe_allow_html=True)

    if has_profile and st.session_state.get("show_5way_form"):
        if st.button("← 현재 명식 풀이로 돌아가기", key="fiveway_form_close"):
            st.session_state.show_5way_form = False
            st.rerun()

    if (not has_profile) or st.session_state.get("show_5way_form"):
        st.markdown("#### ☯ 생년월일 입력하고 5대 통합 풀이 보기")
        _cur_row = row if isinstance(row, dict) else {}
        _cur_meta = meta if isinstance(meta, dict) else {}
        try:
            _ddef = (
                date(int(_cur_row["birth_year"]), int(_cur_row["birth_month"]), int(_cur_row["birth_day"]))
                if _cur_row.get("birth_year") and _cur_row.get("birth_month") and _cur_row.get("birth_day")
                else date(1990, 5, 15)
            )
        except Exception:
            _ddef = date(1990, 5, 15)
        _hdef = int(_cur_meta.get("birth_hour", 12) or 0)
        _mdef = int(_cur_meta.get("birth_minute", 0) or 0)
        with st.form("fiveway_form"):
            c1, c2 = st.columns(2)
            gender = c1.radio("성별", ["남", "여"], index=(1 if _cur_row.get("gender") == "여" else 0), horizontal=True)
            cal = c2.radio("달력", ["양력", "음력"], horizontal=True, help="음력 윤달은 양력으로 변환해 입력해 주세요.")
            birth = st.date_input("생년월일", _ddef, date(1920, 1, 1), date(2030, 12, 31))
            hour_unknown = st.checkbox(
                "출생 시간을 몰라요 (시주 제외 · 삼주로 풀이)",
                value=not _cur_meta.get("has_hour", True),
                key="fiveway_hour_unknown",
            )
            h1, h2 = st.columns(2)
            hour = h1.selectbox(
                "출생 시 (0~23시)", list(range(24)),
                index=min(23, max(0, _hdef)), format_func=lambda x: f"{x}시",
            )
            minute = h2.number_input("출생 분 (0~59분)", 0, 59, min(59, max(0, _mdef)))
            yaja_sel = st.checkbox(
                "야자시 적용 (보정 후 23시대: 당일 일주 유지 + 다음날 자시 천간)",
                value=(_cur_meta.get("jasi") == "yaja"),
                key="fiveway_yaja",
                help="기본값은 조자시(표준)입니다. 음력 입력도 양력 변환 후 표준시·서머타임 보정이 자동 적용됩니다.",
            )
            st.caption("한국 출생 기준으로 태양시(−30분, 1954~1961년 동경 127.5° 표준시 기간은 0분)와 "
                       "역사적 서머타임(−60분)을 자동 보정합니다. "
                       "입력한 생년월일시는 명식 계산에만 쓰이며, 이 화면에서 다른 곳으로 전송하지 않습니다.")
            submitted = st.form_submit_button("🔮 5대 통합 사주풀이 보기", type="primary", use_container_width=True)
        if submitted:
            try:
                _fiveway_apply_birth(gender, cal, birth, bool(hour_unknown), int(hour), int(minute),
                                     jasi=("yaja" if yaja_sel else "joja"))
            except Exception:
                st.error("생년월일을 확인해 주세요. 음력 날짜가 그 해에 없는 날이면 양력 날짜로 변환해 다시 입력해 주세요.")
            else:
                st.rerun()
        if not has_profile:
            st.markdown(_lounge.fiveway_empty_guide_html(), unsafe_allow_html=True)
        return

    has_hour = bool(meta.get("has_hour", row.get("has_hour", True)))
    birth_label = meta.get("birth_label")
    if not birth_label:
        try:
            birth_label = f"양력 {int(row['birth_year'])}.{int(row['birth_month']):02d}.{int(row['birth_day']):02d}"
        except Exception:
            birth_label = "생년월일"
    st.markdown(_lounge.fiveway_header_html(pillars, birth_label, has_hour), unsafe_allow_html=True)
    _render_time_correction_badge(row, meta, has_hour)

    report = _eng5.build_report(row, globals(), pillars=pillars, has_hour=has_hour, birth_label=birth_label)
    if not report:
        st.warning("명식을 불러오지 못했습니다. 생년월일을 다시 입력해 주세요.")
        if st.button("+ 생년월일 입력하기", type="primary", use_container_width=True, key="fiveway_reinput"):
            st.session_state.show_5way_form = True
            st.rerun()
        return

    # 2026-12-26 엔진 v3: 첫 화면 히어로 — 그림으로 보는 내 사주(물상·핵심 신살·4주 십이운성·개운 처방전)
    _v3 = report.get("v3")
    if _v3:
        st.markdown(_lounge.fiveway_v3_html(_v3), unsafe_allow_html=True)
        st.markdown(_lounge.fiveway_gaewoon_html(_v3), unsafe_allow_html=True)

    _tab_labels = ["💎 종합 통합 해석", "📜 고전 명리", "🧭 현대 심리", "✨ 점성학", "🔢 수리학", "🌿 물상(物象)"]
    tabs = st.tabs(_tab_labels, default=_tab_labels[0])
    with tabs[0]:
        st.markdown(_lounge.fiveway_integrated_html(report), unsafe_allow_html=True)
        st.markdown("**📤 공유하기** — 아래 버튼으로 결과 문구를 복사하거나 카톡·문자로 바로 보내세요.")
        _render_html_frame(_lounge.share_button_html(report["integrated"]["share_text"]), height=118, auto=False)
        # 2026-12-26 바이럴 좋아요·공유 엔진: 단톡방 공유 문구 + 1080 카드 + ❤️ 복 받아가기
        _int5 = report["integrated"]
        _y27 = _int5.get("year2027") or {}
        _common5 = _int5.get("common") or []
        _caut5 = _int5.get("cautions") or []
        _share5 = _int5["share_text"] + "\n👉 3초 무료 내 띠 확인: " + _lounge.PWA_URL
        _c_theme5 = _common5[0].get("theme", "") if _common5 else ""
        _c_theme5b = _common5[1].get("theme", "") if len(_common5) > 1 else ""
        _caution5 = _caut5[0].get("theme", "") if _caut5 else ""
        _three5 = (_y27.get("three_lines") or [""])[0]
        _v3top = (_v3.get("top") or [""])[0] if _v3 else ""
        _v3nick = (_v3.get("ilju") or {}).get("nick", "") if _v3 else ""
        _render_html_frame(
            _lounge.viral_share_html(
                _share5,
                share_title="나운명리 5대 통합 사주풀이",
                card_eyebrow=(_v3top + " · 2027 정미년") if _v3top else "5대 통합 사주풀이 · 2027 정미년",
                card_title=(_v3nick or f"2027 정미년 · {_y27.get('grade', '')}"),
                card_sub=f"2027 {_y27.get('grade', '')} · {_y27.get('score', '')}점 · 종합 {_int5.get('overall', '')}점",
                card_body=f"공통 강점 ① {_c_theme5} ② {_c_theme5b} · 주의 {_caution5}",
                card_body2=str(_three5).split(".")[0],
                card_kind="fiveway",
                heading="내 5대 통합 풀이, 가족·친구에게 보여 주세요",
                desc="카톡 단톡방·밴드·문자로 한 번에 보내세요. 보낸 사람도 복 받아 가세요.",
                invite_line="💛 가족·친구도 무료로 5대 통합 풀이를 볼 수 있어요",
            ),
            height=900,
        )
    for _i, _key in enumerate(["classic", "modern", "astro", "numero", "mulsang"], start=1):
        with tabs[_i]:
            st.markdown(_lounge.fiveway_system_html(report[_key]), unsafe_allow_html=True)

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    _b1, _b2 = st.columns(2)
    if _b1.button("🔄 다른 생년월일로 풀기", use_container_width=True, key="fiveway_change"):
        st.session_state.show_5way_form = True
        st.rerun()
    if _b2.button("💬 이 사주로 상담하기", type="primary", use_container_width=True, key="fiveway_chat"):
        go("chat")
    _b3, _b4 = st.columns(2)
    if _b3.button("📞 선생님 상담 예약", use_container_width=True, key="fiveway_reserve"):
        go("reserve")
    if _b4.button("📄 2027 총운 PDF 주문", use_container_width=True, key="fiveway_pdf"):
        go("pdf")


def page_games():
    nav_bar()
    st.markdown(
        "<div class='lounge-sec-label' style='font-size:21px;'>🎲 운세 게임 놀이터</div>",
        unsafe_allow_html=True,
    )
    st.markdown(_lounge.games_intro_html(), unsafe_allow_html=True)
    _render_html_frame(_lounge.games_html(), height=1500)


def page_theater():
    nav_bar()
    st.markdown(
        "<div class='lounge-sec-label' style='font-size:21px;'>📺 나운명리 유튜브 극장</div>",
        unsafe_allow_html=True,
    )
    st.markdown(_lounge.theater_intro_html(), unsafe_allow_html=True)
    _render_html_frame(_lounge.theater_html(), height=1500)


def page_diary():
    nav_bar()
    st.markdown(
        "<div class='lounge-sec-label' style='font-size:21px;'>📔 나의 운명 일기</div>",
        unsafe_allow_html=True,
    )
    st.markdown(_lounge.diary_intro_html(), unsafe_allow_html=True)
    _render_html_frame(_lounge.diary_html(), height=1500)



# --- 나운명리 AI PRO 분석 엔진 (2027-01-02) ---
# 사진 구조 그대로: 1단계 원국 → 2단계 전문 명리 → 3단계 시간 흐름 → 6분야 → 최종 종합 리포트.
# 무료 = 핵심 요약 + 분야 한 줄. 유료(PLUS·PRO) = 6분야 상세·근거·시기·실천 방향 전체 공개.
# 비유료 화면에는 유료 본문을 HTML에 넣지 않고 애니메이션 블라인드(흐림+빛 흐름+잠금)만 보여준다.

_PRO_CSS = """
<style>
@keyframes proFadeUp{from{opacity:0;transform:translateY(18px)}to{opacity:1;transform:translateY(0)}}
@keyframes proBlindShift{0%{background-position:0% 50%}50%{background-position:100% 50%}100%{background-position:0% 50%}}
@keyframes proLockPulse{0%,100%{transform:scale(1)}50%{transform:scale(1.08)}}
@keyframes proArrowBounce{0%,100%{transform:translateY(0);opacity:.55}50%{transform:translateY(5px);opacity:1}}
.pro-stage{animation:proFadeUp .7s ease both;border:1px solid rgba(230,193,122,.5);border-radius:18px;
 padding:16px 14px;margin:10px 0;background:linear-gradient(160deg,#101c3d,#0b1530);}
.pro-stage h3{color:#f7dc9c;margin:0 0 4px;font-size:19px;text-align:center;}
.pro-stage .pro-sub{color:#c9d4ea;font-size:13px;text-align:center;margin-bottom:10px;}
.pro-arrow{text-align:center;color:#f7dc9c;font-size:20px;animation:proArrowBounce 1.6s ease-in-out infinite;}
.pro-chips{display:flex;flex-wrap:wrap;gap:7px;justify-content:center;}
.pro-chip{background:rgba(230,193,122,.13);border:1px solid rgba(230,193,122,.45);color:#f3e3bb;
 border-radius:999px;padding:6px 12px;font-size:13.5px;font-weight:700;}
.pro-chip b{color:#f7dc9c;}
.pro-line{color:#dbe4f5;font-size:14.5px;line-height:1.75;margin:7px 0;}
.pro-line b{color:#f7dc9c;}
.pro-bar-row{display:flex;align-items:center;gap:8px;margin:5px 0;color:#dbe4f5;font-size:13.5px;}
.pro-bar-track{flex:1;height:12px;border-radius:8px;background:rgba(255,255,255,.10);overflow:hidden;}
.pro-bar-fill{height:100%;border-radius:8px;background:linear-gradient(90deg,#b98a2f,#f7dc9c);}
.pro-field{animation:proFadeUp .7s ease both;border:1px solid rgba(230,193,122,.4);border-radius:16px;
 padding:14px;margin:9px 0;background:rgba(16,28,61,.72);}
.pro-field h4{color:#f7dc9c;margin:0 0 6px;font-size:17px;}
.pro-blind{position:relative;border-radius:12px;overflow:hidden;padding:12px;margin-top:8px;
 background:linear-gradient(110deg,rgba(230,193,122,.10),rgba(120,150,220,.16),rgba(230,193,122,.10));
 background-size:220% 220%;animation:proBlindShift 4.5s ease infinite;}
.pro-blind .pro-blind-lines{filter:blur(7px);opacity:.75;color:#e8eefc;font-size:14px;line-height:1.9;
 user-select:none;pointer-events:none;}
.pro-blind .pro-lock{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;
 justify-content:center;gap:2px;color:#f7dc9c;font-weight:800;font-size:15px;text-align:center;
 text-shadow:0 1px 8px rgba(0,0,0,.7);}
.pro-blind .pro-lock .pro-lock-icon{font-size:26px;animation:proLockPulse 1.8s ease-in-out infinite;}
.pro-final{animation:proFadeUp .8s ease both;border:2px solid rgba(230,193,122,.75);border-radius:18px;
 padding:18px 15px;margin:12px 0;background:linear-gradient(160deg,#16254d,#0b1530);}
.pro-final h3{color:#f7dc9c;text-align:center;margin:0 0 6px;font-size:21px;}
@media (prefers-reduced-motion: reduce){.pro-stage,.pro-field,.pro-final,.pro-blind,.pro-arrow{animation:none !important;}}
</style>
"""


def _pro_is_paid():
    email = (st.session_state.get("email", "") or "").strip().lower()
    if st.session_state.get("is_admin") or (email and email in get_admin_emails()):
        return True
    rec = get_user_record(email)
    return bool(rec.get("plan_tier") in ("PLUS", "PRO") and is_user_unlocked(email))


def _pro_blind_html(label):
    dummy = ("판단 근거와 시기, 좋은 흐름과 주의할 흐름, 현실적인 실천 방향까지 "
             "명식 근거를 하나씩 짚어 길게 풀어 드립니다. 대운과 세운이 겹치는 해, "
             "조심해야 할 선택과 잡아야 할 기회, 일상에서 채울 개운 방향까지 담았습니다.")
    return (
        "<div class='pro-blind'><div class='pro-blind-lines' aria-hidden='true'>"
        + dummy + "<br/>" + dummy + "</div>"
        "<div class='pro-lock'><div class='pro-lock-icon'>🔒</div>"
        f"<div>{label} 상세 풀이는 유료 리포트에서 열립니다</div></div></div>"
    )


def _pro_field_detail(row, key):
    """6분야 유료 상세: 분야 근거 + 시기 + 실천 방향. 건강은 진단·보장 없이 참고로만."""
    layers = _yongsin_layers(row)
    cur, _fwd = _current_dayun(row)
    cur_txt = (f"현재 {cur['ganzhi']}({cur['hangul']}) 대운({cur['start_age']}~{cur['end_age']}세)에서는 "
               f"천간 {get_sipsung_label(row['day_stem'], cur['ganzhi'][0])}·"
               f"지지 {get_sipsung_label(row['day_stem'], cur['ganzhi'][1])} 기운이 작용합니다. ") if cur else ""
    yong = layers.get("최종", "")
    queries = {
        "wealth": "재물 사업 돈 투자",
        "career": "직업 이직 승진 일",
        "love": "결혼 배우자 인연 연애",
        "health": "건강 몸",
    }
    if key in queries:
        base = _topic_fact_v2(queries[key], row)
    elif key == "family":
        gods = _god_counts(row)
        base = (f"자녀·가족 영역은 식상({gods.get('식상', 0)})과 인성({gods.get('인성', 0)})의 균형으로 봅니다. "
                + ("식상이 드러나 자녀·후배·표현으로 이어지는 인연이 활발한 구조입니다. " if gods.get("식상", 0) >= 1
                   else "식상이 약해 자녀·가족과의 소통은 의식적으로 시간을 만들 때 깊어지는 구조입니다. ")
                + ("인성이 받쳐 주어 가족의 보살핌과 문서·집안 기반이 힘이 됩니다. " if gods.get("인성", 0) >= 1
                   else "인성이 약하니 가족에게 기대기보다 내 기반을 먼저 세우는 편이 편안합니다. "))
    else:  # later 노년·말년
        try:
            dayun_all, _f = compute_dayun(row, int(row.get("birth_year") or 0), row.get("gender", "남"),
                                          birth_hour=int(row.get("birth_hour", 12) or 12),
                                          birth_minute=int(row.get("birth_minute", 0) or 0))
            tail = dayun_all[-2:] if len(dayun_all) >= 2 else dayun_all
            base = "말년 대운은 " + " → ".join(
                f"{d['ganzhi']}({d['hangul']}) {d['start_age']}~{d['end_age']}세" for d in tail) + " 흐름입니다. "
        except Exception:
            base = ""
        base += (f"용신 {yong} 기운을 일상에서 채우는 습관이 노년의 안정으로 이어지며, "
                 "자산은 지키는 운용, 관계는 좁고 깊게가 말년 개운의 방향입니다. ")
    timing = ""
    try:
        timing = _timing_sentence(row, {"wealth": "재성", "career": "관성", "love": "재성"}.get(key, ""), "이 영역") \
            if key in ("wealth", "career", "love") else ""
    except Exception:
        timing = ""
    action = (f"실천 방향: {yong} 기운이 들어오는 시기에 큰 결정을 배치하고, "
              f"기신 {layers.get('기신', '')} 기운이 강한 시기에는 확장보다 정리와 점검이 유리합니다.")
    if key == "health":
        action = ("참고 방향: 수면·수분·규칙적인 식사와 가벼운 운동을 먼저 챙기세요. "
                  "이 풀이는 건강 진단이 아니며, 몸에 이상 신호가 있으면 검진과 전문의 상담을 미루지 마세요.")
    return (base + cur_txt + (timing + " " if timing else "") + action).strip()


def page_pro():
    nav_bar()
    st.markdown(_PRO_CSS, unsafe_allow_html=True)
    st.markdown(
        "<div style='text-align:center;margin:6px 0 2px;'>"
        "<div style='color:#f7dc9c;font-size:13px;font-weight:800;letter-spacing:2px;'>NAUN MYUNGRI · SINCE 1998 · 29년 상담</div>"
        "<h2 style='color:#f7dc9c;margin:4px 0;'>나운명리 AI PRO 분석 엔진</h2>"
        "<div style='color:#dbe4f5;font-size:14.5px;line-height:1.7;'>만세력 정밀 산출(한국 태양시 보정) → 격국·조후·용신 판정 → "
        "대운·세운 흐름까지, <b style='color:#f7dc9c;'>계산 근거를 단계별로 보여드리는</b> 전문 분석입니다.</div></div>",
        unsafe_allow_html=True,
    )

    row = st.session_state.get("profile_row")
    pillars = st.session_state.get("profile_pillars")
    if not (isinstance(row, dict) and row.get("day_stem")):
        st.markdown("#### 생년월일시를 입력하면 바로 분석합니다 (무료)")
        with st.form("pro_birth_form"):
            gender = st.radio("성별", ["남", "여"], horizontal=True, key="pro_gender")
            birth = st.date_input("생년월일 (양력)", date(1990, 5, 15), date(1920, 1, 1), date(2030, 12, 31), key="pro_birth")
            c1, c2 = st.columns(2)
            hour = c1.number_input("출생 시 (0~23시)", 0, 23, 12, key="pro_hour")
            minute = c2.number_input("출생 분 (0~59분)", 0, 59, 0, key="pro_minute")
            submitted = st.form_submit_button("🔮 AI PRO 무료 분석 시작", type="primary", use_container_width=True)
        st.caption("한국 태양시(−30분 등) 보정을 자동 적용합니다. 입력값은 분석에만 쓰이며, 회원 가입 시 명식이 계정에 저장돼 재방문 때 바로 이어 볼 수 있습니다.")
        if submitted:
            new_row, new_pillars = calculate_chart(birth, time(int(hour), int(minute)))
            new_row["gender"] = gender
            new_row["birth_hour"] = int(hour)
            new_row["birth_minute"] = int(minute)
            dayun, forward = compute_dayun(new_row, birth.year, gender, birth_hour=int(hour), birth_minute=int(minute))
            st.session_state.profile_pillars = new_pillars
            st.session_state.profile_row = new_row
            st.session_state.profile_meta = {"dayun": dayun, "forward": forward, "birth_year": birth.year,
                                             "birth_hour": int(hour), "birth_minute": int(minute),
                                             "time_correction": new_row.get("time_correction")}
            _save_saju_persistence()
            if is_current_member():
                save_member_profile()
            st.rerun()
        return

    paid = _pro_is_paid()
    day_stem = row["day_stem"]
    counts = _elem_counts(row)
    gods = _god_counts(row)
    strength, deukryeong, _score = _strength(row)
    johu, johu_desc = _johu(row)
    gyeok, gyeok_god, touchul = _gyeokguk(row)
    layers = _yongsin_layers(row)
    rels = _relations(row)
    cur, forward = _current_dayun(row)

    # 무료/유료 차별 한눈표
    st.markdown(
        "<div class='pro-stage' style='animation-delay:.05s'><h3>무료 vs 유료, 이렇게 다릅니다</h3>"
        "<div class='pro-line'>🆓 <b>무료</b>: 1~3단계 계산 근거 + 핵심 요약 + 6분야 한 줄 결론</div>"
        "<div class='pro-line'>👑 <b>유료(PLUS·PRO/총운 PDF/상담)</b>: 6분야 상세 풀이 + 판단 근거 + 좋은 시기·주의 시기 + 현실 실천 방향 + 최종 종합 리포트 전체</div>"
        + ("<div class='pro-line'>✅ 지금 <b>유료 리포트가 열린 상태</b>입니다. 아래 상세 풀이가 모두 보입니다.</div>" if paid else
           "<div class='pro-line'>🔒 아래 유료 상세는 애니메이션 블라인드로 가려져 있습니다. 결제·예약하면 바로 열립니다.</div>")
        + "</div>",
        unsafe_allow_html=True,
    )

    # 1단계
    pillar_cells = "".join(
        f"<span class='pro-chip'>{'연주' if label=='년주' else label} <b>{row.get(sk,'')}{row.get(bk,'')}</b> "
        f"({STEM_HANGUL.get(row.get(sk,''),'')}{BRANCH_HANGUL.get(row.get(bk,''),'')})</span>"
        for label, sk, bk in _POSITIONS
    )
    elem_bars = "".join(
        f"<div class='pro-bar-row'><span style='width:34px;'>{e}</span>"
        f"<div class='pro-bar-track'><div class='pro-bar-fill' style='width:{min(100, counts.get(e,0)*25)}%;'></div></div>"
        f"<span>{counts.get(e,0)}개</span></div>"
        for e in ["목", "화", "토", "금", "수"]
    )
    god_chips = "".join(
        f"<span class='pro-chip'>{g} <b>{gods.get(g,0)}</b></span>"
        for g in ["비겁", "식상", "재성", "관성", "인성"]
    )
    st.markdown(
        "<div class='pro-stage' style='animation-delay:.15s'><h3>1단계: 사주 원국 분석</h3>"
        "<div class='pro-sub'>연주 · 월주 · 일주 · 시주 · 오행 · 십성</div>"
        f"<div class='pro-chips'>{pillar_cells}</div>"
        f"<div class='pro-line' style='text-align:center;'>일간 <b>{day_stem}({ELEMENT.get(day_stem,'')})</b> · 명식 {pillars or ''}</div>"
        f"{elem_bars}<div class='pro-chips' style='margin-top:8px;'>{god_chips}</div></div>"
        "<div class='pro-arrow'>↓</div>",
        unsafe_allow_html=True,
    )

    # 2단계
    st.markdown(
        "<div class='pro-stage' style='animation-delay:.3s'><h3>2단계: 전문 명리 분석</h3>"
        "<div class='pro-sub'>월령 · 격국 · 조후 · 억부 · 용신 · 희신 · 기신</div>"
        "<div class='pro-chips'>"
        f"<span class='pro-chip'>월령 <b>{'득령' if deukryeong else '실령'}</b></span>"
        f"<span class='pro-chip'>격국 <b>{gyeok}</b></span>"
        f"<span class='pro-chip'>조후 <b>{johu}</b></span>"
        f"<span class='pro-chip'>억부 <b>{strength}</b></span>"
        f"<span class='pro-chip'>용신 <b>{layers.get('최종','')}</b></span>"
        f"<span class='pro-chip'>희신 <b>{layers.get('희신','')}</b></span>"
        f"<span class='pro-chip'>기신 <b>{layers.get('기신','')}</b></span></div>"
        f"<div class='pro-line'><b>판단 근거</b>: {day_stem} 일간이 {row.get('month_branch','')}월에 태어나 "
        f"{'월령을 얻은' if deukryeong else '월령을 얻지 못한'} {strength} 명식입니다. "
        f"격국은 월지 본기 {gyeok_god}{'이 천간에 투출되어' if touchul else '을 기준으로'} {gyeok}으로 잡습니다. {johu_desc} "
        f"억부용신 {layers.get('억부','')}, 조후용신 {layers.get('조후') or '해당 없음'}을 겹쳐 최종 용신은 "
        f"<b>{layers.get('최종','')} 기운</b>으로 판정합니다.</div></div>"
        "<div class='pro-arrow'>↓</div>",
        unsafe_allow_html=True,
    )

    # 3단계
    seun_txt = " · ".join(
        f"{s['year']}년 {s['ganzhi']}({s['hangul']})" for s in get_seun_list() if s.get("ganzhi")
    )
    try:
        _now = _now_kst()
        wol_gz = _month_ganzhi(_now.year, _now.month)
        wol_txt = f"이번 달 월운 {wol_gz}({STEM_HANGUL.get(wol_gz[0],'')}{BRANCH_HANGUL.get(wol_gz[1],'')})"
    except Exception:
        wol_txt = ""
    rel_txt = ", ".join(dict.fromkeys(n for n, _, _, _ in rels)) if rels else "뚜렷한 합충형파해 없음"
    cur_txt = (f"현재 대운 <b>{cur['ganzhi']}({cur['hangul']}) {cur['start_age']}~{cur['end_age']}세</b> "
               f"({'순행' if forward else '역행'})") if cur else "현재 대운 산출 중"
    st.markdown(
        "<div class='pro-stage' style='animation-delay:.45s'><h3>3단계: 시간의 흐름 분석</h3>"
        "<div class='pro-sub'>대운 · 세운 · 월운 · 합충형파해</div>"
        f"<div class='pro-line'>{cur_txt}</div>"
        f"<div class='pro-line'><b>세운 흐름</b>: {seun_txt}</div>"
        + (f"<div class='pro-line'><b>월운</b>: {wol_txt}</div>" if wol_txt else "")
        + f"<div class='pro-line'><b>합충형파해</b>: {rel_txt}</div></div>"
        "<div class='pro-arrow'>↓</div>",
        unsafe_allow_html=True,
    )

    # 무료 핵심 요약
    summary = analyze_saju(row)
    st.markdown(
        "<div class='pro-stage' style='animation-delay:.55s'><h3>🆓 무료 핵심 요약</h3>"
        f"<div class='pro-line'>{summary}</div></div>",
        unsafe_allow_html=True,
    )

    # 6분야
    fields = [
        ("wealth", "💰 재물·사업운", "재성과 식상의 흐름으로 돈이 들어오는 길과 새는 자리를 봅니다."),
        ("career", "🏆 직업·성공운", "관성과 인성으로 인정받는 자리와 전문성의 방향을 봅니다."),
        ("love", "💛 배우자·인연운", "배우자성과 배우자궁으로 인연의 결을 봅니다."),
        ("family", "👨‍👩‍👧 자녀·가족운", "식상과 인성으로 자녀·가족과의 흐름을 봅니다."),
        ("health", "🌿 건강 관련 참고", "조후로 생활 리듬을 참고합니다. 진단이 아닙니다."),
        ("later", "🌅 노년·말년운", "말년 대운 흐름으로 노년의 안정 방향을 봅니다."),
    ]
    for i, (key, title, teaser) in enumerate(fields):
        if paid:
            body = f"<div class='pro-line'>{_pro_field_detail(row, key)}</div>"
        else:
            body = f"<div class='pro-line'>🆓 한 줄 결론: {teaser}</div>" + _pro_blind_html(title)
        st.markdown(
            f"<div class='pro-field' style='animation-delay:{0.6 + i * 0.12:.2f}s'><h4>{title}</h4>{body}</div>",
            unsafe_allow_html=True,
        )

    # 최종 종합 리포트
    cautions = _caution_list(row)
    if paid:
        final_body = (
            f"<div class='pro-line'><b>판단 근거</b>: 격국 {gyeok}, {strength}, 용신 {layers.get('최종','')}·희신 {layers.get('희신','')}·기신 {layers.get('기신','')} 판정을 기준으로 6분야를 종합했습니다.</div>"
            f"<div class='pro-line'><b>좋은 흐름</b>: {layers.get('최종','')} 기운이 들어오는 대운·세운에 일이 풀립니다. {cur_txt}.</div>"
            + (f"<div class='pro-line'><b>주의할 흐름</b>: {' / '.join(cautions)}</div>" if cautions else "")
            + f"<div class='pro-line'><b>현실적인 실천 방향</b>: 큰 결정은 용신 시기에 배치하고, 기신 시기에는 정리·점검에 집중하세요. "
              "개인 사정에 맞춘 확정 판단은 선생님 1:1 상담에서 명식을 놓고 함께 정합니다.</div>"
        )
    else:
        final_body = (
            "<div class='pro-line' style='text-align:center;'>판단 근거 · 좋은 흐름 · 주의할 흐름 · 현실적인 실천 방향</div>"
            + _pro_blind_html("최종 AI 종합 리포트")
        )
    st.markdown(
        "<div class='pro-final'><h3>최종 AI 종합 리포트</h3>" + final_body + "</div>",
        unsafe_allow_html=True,
    )

    # 전환 버튼 (카카오·계좌 안내 중심 → 예약/결제/플랜 버튼 중심)
    st.markdown("#### 🔓 유료 리포트 열기 · 상담 연결")
    b1, b2, b3 = st.columns(3)
    if b1.button("👑 PLUS·PRO 플랜", type="primary", use_container_width=True, key="pro_go_premium"):
        go("premium")
    if b2.button("📞 상담 예약하기", type="primary", use_container_width=True, key="pro_go_reserve"):
        go("reserve")
    if b3.button("🔮 총운 PDF 20,000원", use_container_width=True, key="pro_go_pdf"):
        go("pdf")
    st.markdown(
        f"[💛 카카오 채널 친구 추가]({KAKAO_CHANNEL_URL}) · 검색 ID nawoon — 새 운세·혜택 소식을 받아보세요.",
    )

    # 재방문: 개인별 운세 관리
    st.markdown("#### 🔁 내 운세 관리 (재방문)")
    if is_current_member():
        st.caption("✅ 회원 계정에 명식이 저장돼 있어, 다시 로그인하면 오늘운세·대운·이 리포트를 바로 이어 볼 수 있습니다.")
    else:
        st.caption("무료 회원가입하면 명식이 계정에 저장돼 매일 오늘운세와 대운 흐름을 개인별로 이어 볼 수 있습니다.")
    r1, r2, r3 = st.columns(3)
    if r1.button("☀ 오늘 운세", use_container_width=True, key="pro_go_daily"):
        go("daily")
    if r2.button("🌊 대운 타임라인", use_container_width=True, key="pro_go_timeline"):
        go("timeline")
    if r3.button("⭐ 무료 회원가입", use_container_width=True, key="pro_go_member"):
        go("member")
    if st.button("↩ 다른 생년월일시로 다시 분석", use_container_width=True, key="pro_reset"):
        st.session_state.profile_row = None
        st.session_state.profile_pillars = None
        st.rerun()
    st.caption("이 분석은 명리 해석을 돕는 참고 자료이며, 건강·투자·법률 등 전문 판단을 대신하지 않습니다. 중요한 결정은 선생님 상담과 함께 정하세요.")


def page_newsletter():
    st.markdown("## 💌 나운명리 주간 운세 뉴스레터")
    st.markdown("매주 월요일, 이번 주 흐름과 개운 실천 1가지를 이메일로 보내드립니다. 무료 신청 후 유료 심화 레터는 선택입니다.")
    st.markdown("- 무료: 주간 운세 요약 · 월운 체크포인트\n- 유료(PLUS·PRO): 분야별 심화 풀이 · 큰일 날짜 근거 · 개운 플래너")
    with st.form("newsletter_form"):
        email = st.text_input("이메일 주소", placeholder="예: customer@example.com")
        plan = st.selectbox("신청 구분", ["무료 주간 레터", "유료 심화 레터 관심 있음"])
        agree_req = st.checkbox("개인정보 수집·이용에 동의합니다 (필수)")
        agree_mkt = st.checkbox("마케팅·뉴스레터 수신에 동의합니다 (선택, 신청 시 필요)")
        submitted = st.form_submit_button("뉴스레터 신청하기", use_container_width=True)
    if submitted:
        email = (email or "").strip().lower()
        if "@" not in email or "." not in email.split("@")[-1]:
            st.warning("이메일 주소를 정확히 입력해 주세요.")
        elif not agree_req or not agree_mkt:
            st.warning("필수 동의와 뉴스레터 수신 동의가 모두 필요합니다.")
        else:
            try:
                conn = _get_conn()
                conn.execute("CREATE TABLE IF NOT EXISTS newsletter_subscribers (email TEXT PRIMARY KEY, plan TEXT, consent_at TEXT, source TEXT)")
                conn.execute("INSERT OR REPLACE INTO newsletter_subscribers VALUES (?,?,?,?)", (email, plan, _now_kst().isoformat(), "site"))
                conn.commit(); conn.close()
                st.success("신청 완료! 다음 월요일 레터부터 보내드립니다. 카카오 채널 친구 추가도 함께 해주세요.")
                st.markdown("[카카오 채널 친구 추가](https://pf.kakao.com/_wDjDX) · 검색 ID nawoon")
            except Exception:
                st.warning("저장 중 문제가 생겼습니다. 카카오 채널로 신청해 주세요: https://pf.kakao.com/_wDjDX")
    st.caption("수신 거부는 레터 하단 링크 또는 카카오 채널 문의로 언제든 가능합니다. 이메일은 뉴스레터 발송에만 사용합니다.")


def page_home():
    nav_bar()

    # 매일 다시 오는 이유를 첫 화면 맨 위에: 오늘 날짜·한 줄·바로 행동
    _today_first = _now_kst().date()
    _daily_lines = [
        "오늘은 서두르기보다 한 가지를 끝내는 날입니다.",
        "오늘은 먼저 연락하는 쪽에 인연이 붙습니다.",
        "오늘은 새는 돈을 막으면 흐름이 바뀝니다.",
        "오늘은 감정으로 결정하지 말고 한 박자 쉬세요.",
        "오늘은 보여주고 말할수록 기회가 열립니다.",
        "오늘은 정리한 만큼 마음이 가벼워집니다.",
        "오늘은 쉬는 것도 운을 모으는 일입니다.",
    ]
    _line = _daily_lines[_today_first.toordinal() % len(_daily_lines)]
    _week_kr = ["월", "화", "수", "목", "금", "토", "일"][_today_first.weekday()]
    _date_label = f"{_today_first.year}년 {_today_first.month}월 {_today_first.day}일 {_week_kr}요일"
    # 2026-12-24 전면 개편: 웰컴 배너 + 오늘의 한 줄 운세 + 4대 빠른 입장 카드 + 크몽 공식 신뢰 배지
    st.markdown(
        _lounge.home_top_html(
            _date_label, _line,
            has_profile=bool(st.session_state.get("profile_pillars")),
            pillars=st.session_state.get("profile_pillars") or "",
        ),
        unsafe_allow_html=True,
    )
    _d1, _d2, _d3 = st.columns(3)
    if _d1.button("☀ 오늘 운세", type="primary", use_container_width=True, key="first_daily"):
        go("daily" if st.session_state.profile_pillars else "birth")
    if _d2.button("❓ 바로 묻기", use_container_width=True, key="first_ask"):
        go("chat")
    if _d3.button("💛 카카오 친구", use_container_width=True, key="first_kakao"):
        st.markdown("[카카오 채널 친구 추가하기](https://pf.kakao.com/_wDjDX) · 검색 ID nawoon")


    # 뉴스레터 신청: 홈 상단 핵심 영역에 크게 (사용자 지적 2027-01-03)
    st.markdown(
        "<div style='border:2px solid rgba(255,150,170,.85);border-radius:18px;padding:18px 14px;margin:12px 0;"
        "background:linear-gradient(160deg,#4a1530,#1a0b24);text-align:center;'>"
        "<div style='color:#ffd9e2;font-size:21px;font-weight:900;'>💌 주간 운세 뉴스레터 무료 신청</div>"
        "<div style='color:#f3e6ee;font-size:15px;line-height:1.75;margin-top:6px;'>"
        "매주 월요일, 이번 주 흐름과 개운 실천 1가지를 이메일로 보내드립니다.<br/>"
        "<b style='color:#ffd9e2;'>신청은 내 사이트에서만</b> · 무료 신청 후 유료 심화 레터는 선택입니다.</div></div>",
        unsafe_allow_html=True,
    )
    if st.button("💌 뉴스레터 무료 신청하기", type="primary", use_container_width=True, key="home_go_newsletter_top"):
        go("newsletter")

    # AI PRO 분석 엔진 진입 (사주 중심 브랜드 통일: 영어 등 비사주 서비스는 홈 전면에 두지 않는다)
    st.markdown(
        "<div style='border:2px solid rgba(230,193,122,.75);border-radius:18px;padding:16px 14px;margin:12px 0;"
        "background:linear-gradient(160deg,#16254d,#0b1530);text-align:center;'>"
        "<div style='color:#f7dc9c;font-size:19px;font-weight:900;'>🔮 나운명리 AI PRO 분석 엔진</div>"
        "<div style='color:#dbe4f5;font-size:14px;line-height:1.75;margin-top:6px;'>"
        "1단계 원국 → 2단계 격국·조후·용신 → 3단계 대운·세운 → 재물·직업·인연·자녀·건강참고·말년 6분야<br/>"
        "<b style='color:#f7dc9c;'>무료 핵심 요약</b> 먼저 보고, 유료 상세는 블라인드 뒤에서 열립니다.</div></div>",
        unsafe_allow_html=True,
    )
    if st.button("🔮 AI PRO 무료 분석 시작하기", type="primary", use_container_width=True, key="home_go_pro"):
        go("pro")

    # 출석 스탬프 · 오늘의 해피 미션 (브라우저 localStorage — 3일 연속 방문 시 행운 배지!)
    _render_html_frame(_lounge.stamps_html(), height=440)

    hero_svg_html = (
        '<div class="home-hero-frame">'
        '<div class="royal-seal-wrap">'
        '<div class="royal-seal"><div class="royal-seal-text">나운<br/>명리</div><div class="royal-seal-sub">NAUN MYUNGRI</div></div>'
        "</div>"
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
        "</g>"
        '<g stroke="#e6c17a" stroke-width="0.7" stroke-opacity="0.35">'
        '<line x1="150" y1="16" x2="150" y2="32" /><line x1="150" y1="268" x2="150" y2="284" />'
        '<line x1="16" y1="150" x2="32" y2="150" /><line x1="268" y1="150" x2="284" y2="150" />'
        '<line x1="55" y1="55" x2="67" y2="67" /><line x1="233" y1="233" x2="245" y2="245" />'
        '<line x1="245" y1="55" x2="233" y2="67" /><line x1="67" y1="233" x2="55" y2="245" />'
        "</g>"
        "</g>"
        '<g class="spin-reverse">'
        '<polygon points="150,58 230,196 70,196" fill="none" stroke="#e6c17a" stroke-width="0.85" stroke-opacity="0.45" />'
        '<polygon points="150,242 230,104 70,104" fill="none" stroke="#e6c17a" stroke-width="0.85" stroke-opacity="0.45" />'
        '<circle cx="150" cy="58" r="2.5" fill="#f7dc9c" /><circle cx="230" cy="196" r="2.5" fill="#f7dc9c" />'
        '<circle cx="70" cy="196" r="2.5" fill="#f7dc9c" /><circle cx="150" cy="242" r="2.5" fill="#f7dc9c" />'
        '<circle cx="230" cy="104" r="2.5" fill="#f7dc9c" /><circle cx="70" cy="104" r="2.5" fill="#f7dc9c" />'
        "</g>"
        '<circle cx="150" cy="150" r="42" fill="#091226" stroke="#f7dc9c" stroke-width="2" />'
        '<path d="M150,112 A38,38 0 0,1 150,188 A19,19 0 0,1 150,150 A19,19 0 0,0 150,112 Z" fill="#e6c17a" />'
        '<circle cx="150" cy="131" r="5.5" fill="#091226" />'
        '<circle cx="150" cy="169" r="5.5" fill="#e6c17a" />'
        "</svg>"
        "</div>"
        '<div style="color:#f7dc9c;font-size:15px;font-weight:800;letter-spacing:2px;text-align:center;">나운명리 · SINCE 1998</div>'
        '<h1 class="hero-headline">29년 상담가의<br/>사주 지도</h1>'
        '<div style="color:#dbe4f5;font-size:16px;line-height:1.7;text-align:center;padding:0 12px;">'
        '29년째 같은 골목을 지켜온 선생님이<br/>당신 사주의 <b style="color:#f7dc9c;">지금 위치와 다음 방향</b>을 짚어드립니다.</div>'
        '<div class="hero-sub-pill">🧭 내 위치 확인 → ⚠ 조심할 길 → 🌅 대운의 방향</div>'
        "</div>"
    )
    st.markdown(hero_svg_html, unsafe_allow_html=True)

    # 컨셉 카드: '29년 상담가의 사주 지도'를 첫 화면에서 바로 읽히게 한다.
    st.markdown(
        """
        <div style="border:1px solid rgba(230,193,122,.55);border-radius:18px;padding:16px 14px;margin:10px 0 12px;
          background:linear-gradient(160deg,#101c3d,#0b1530);">
          <div style="color:#f7dc9c;font-size:17px;font-weight:800;text-align:center;">🗺️ 사주 지도, 이렇게 봅니다</div>
          <div style="display:flex;gap:8px;margin-top:12px;text-align:center;">
            <div style="flex:1;background:rgba(230,193,122,.10);border-radius:12px;padding:10px 4px;">
              <div style="font-size:22px;">🧭</div>
              <div style="color:#f7dc9c;font-weight:800;font-size:13.5px;">1. 내 위치</div>
              <div style="color:#c9d4ea;font-size:12px;line-height:1.5;">명식·십성으로<br/>지금 어디쯤인지</div></div>
            <div style="flex:1;background:rgba(230,193,122,.10);border-radius:12px;padding:10px 4px;">
              <div style="font-size:22px;">⚠️</div>
              <div style="color:#f7dc9c;font-weight:800;font-size:13.5px;">2. 조심할 길</div>
              <div style="color:#c9d4ea;font-size:12px;line-height:1.5;">합충·조후 근거로<br/>피해야 할 선택</div></div>
            <div style="flex:1;background:rgba(230,193,122,.10);border-radius:12px;padding:10px 4px;">
              <div style="font-size:22px;">🌅</div>
              <div style="color:#f7dc9c;font-weight:800;font-size:13.5px;">3. 대운 방향</div>
              <div style="color:#c9d4ea;font-size:12px;line-height:1.5;">대운 흐름으로<br/>다음 방향 잡기</div></div>
          </div>
          <div style="color:#dbe4f5;font-size:13.5px;line-height:1.7;text-align:center;margin-top:12px;">
            단정하지 않습니다. 불안을 팔지 않습니다.<br/>
            <b style="color:#f7dc9c;">근거를 짚고, 현실 조언으로 닫습니다.</b>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 플래시(Flash)는 요즘 브라우저에서 재생되지 않으므로, 같은 '움직이는 첫 화면'을
    # HTML5/CSS 애니메이션 티커로 대체한다. 가벼워서 휴대폰에서도 바로 뜬다.
    st.markdown(
        """
        <style>
        @keyframes nawoonTicker { 0% { transform: translateX(0); } 100% { transform: translateX(-50%); } }
        @keyframes nawoonGlow { 0%,100% { box-shadow: 0 0 0 rgba(230,193,122,0); } 50% { box-shadow: 0 0 18px rgba(230,193,122,.45); } }
        .nawoon-ticker-wrap { overflow:hidden; border:1px solid rgba(230,193,122,.45); border-radius:14px;
          background:linear-gradient(90deg,#0b1530,#14224a,#0b1530); padding:10px 0; margin:4px 0 12px;
          animation: nawoonGlow 3.2s ease-in-out infinite; }
        .nawoon-ticker { display:inline-block; white-space:nowrap; animation: nawoonTicker 26s linear infinite;
          color:#f7dc9c; font-size:14.5px; font-weight:700; }
        .nawoon-ticker span { margin:0 18px; }
        </style>
        <div class="nawoon-ticker-wrap"><div class="nawoon-ticker">
          <span>☀ 오늘 운세 1분 확인</span><span>🌙 오늘의 이야기</span><span>🧭 오늘의 행동지침</span>
          <span>❓ 돈·연애·일 바로 묻기</span><span>📖 전자책 미리보기 1,000원부터</span>
          <span>📞 상담 예약 10분 12,000원부터</span><span>🔮 2027 총운 PDF 20,000원</span>
          <span>☀ 오늘 운세 1분 확인</span><span>🌙 오늘의 이야기</span><span>🧭 오늘의 행동지침</span>
          <span>❓ 돈·연애·일 바로 묻기</span><span>📖 전자책 미리보기 1,000원부터</span>
          <span>📞 상담 예약 10분 12,000원부터</span><span>🔮 2027 총운 PDF 20,000원</span>
        </div></div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("**오늘 여기서 머물 아이템** — 하나씩 눌러보세요")
    _stay1, _stay2, _stay3 = st.columns(3)
    if _stay1.button("☀ 1분 오늘 운세", use_container_width=True, key="stay_daily"):
        go("daily" if st.session_state.profile_pillars else "birth")
    if _stay2.button("📖 전자책 미리보기", use_container_width=True, key="stay_ebook"):
        go("ebook")
    if _stay3.button("📞 상담 예약", use_container_width=True, key="stay_reserve"):
        go("reserve")
    st.markdown(
        """
        <style>
        @keyframes nawoon-top7-blink {
          0%, 100% { filter: brightness(1); box-shadow: 0 0 0 rgba(255,196,64,0); transform: scale(1); }
          50% { filter: brightness(1.45); box-shadow: 0 0 26px rgba(255,196,64,.95), 0 0 8px rgba(255,90,40,.8); transform: scale(1.015); }
        }
        .st-key-stay_top7 button {
          animation: nawoon-top7-blink 1.1s ease-in-out infinite !important;
          border: 2px solid #ffc440 !important;
          font-weight: 800 !important;
        }
        @media (prefers-reduced-motion: reduce) {
          .st-key-stay_top7 button { animation: none !important; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    if st.button("🏆 후반전 돈복 TOP7 · 출생년 입력하고 내 순위 보기", type="primary", use_container_width=True, key="stay_top7"):
        go("top7")
    if st.button("🐑 2027년 내 띠 운세 · 합일까 주의일까? 무료로 보기", type="primary", use_container_width=True, key="stay_tti2027"):
        go("tti2027")

    # 2026-12-26 바이럴 좋아요·공유 엔진: 홈에서 바로 가족·친구 단톡방 공유 + ❤️ 복 받아가기
    _render_html_frame(
        _lounge.viral_share_html(
            "2027 정미년, 내 띠는 합일까 주의일까? 3초 무료 확인 👉 " + _lounge.PWA_URL
            + "\n오늘의 운세·내 사주 풀이도 무료 — 29년 명리 나운명리",
            share_title="나운명리 · 2027 무료 운세",
            card_eyebrow="2027 정미년 · 무료 운세",
            card_title="2027 내 띠, 합일까 주의일까?",
            card_sub="3초 무료 확인 · 오늘의 운세 · 사주 풀이",
            card_body="29년 경력 나운명리가 2027 정미년 띠별 흐름과 오늘의 운세를 무료로 풀어 드려요.",
            card_body2="가입 없이 3초, 가족·친구 띠도 함께 확인해 보세요.",
            card_kind="home",
            heading="가족·친구 단톡방에 나운명리를 전해 주세요",
            desc="카톡 단톡방·밴드·문자로 한 번에 보내세요. 보낸 사람도 복 받아 가세요.",
            invite_line="💛 친구·가족 초대 문구: “2027년 내 띠 운세 무료로 봐. 3초면 돼 — 나운명리”",
        ),
        height=900,
    )

    # 회원 기준·혜택 안내: 가입 완료 계정만 회원 혜택을 받는다.
    if is_current_member():
        _mrec = get_user_record(st.session_state.get("email", ""))
        st.markdown(
            "<div class='saju-card'><div class='saju-title'><span>⭐ 회원 혜택 적용 중</span>"
            "<span class='nawoon-badge'>가입 완료 회원</span></div>"
            "<div style='color:#dbe4f5;font-size:14px;line-height:1.75;'>"
            f"{_mrec.get('member_name') or '회원'}님 · 명식 계정 저장 · 내 명식 기준 오늘운세 개인화 · "
            "상담예약 <b>10% 할인·우선 확인</b> · 전자책 <b>회원 맛보기</b><br>"
            f"마케팅 안내: <b>{'동의함' if _mrec.get('marketing_consent') else '동의 안 함'}</b> "
            "(동의한 회원만 마케팅에 활용하며, 회원 페이지에서 언제든 철회할 수 있습니다.)"
            "</div></div>", unsafe_allow_html=True)
        if st.button("⭐ 내 회원 혜택·동의 관리", use_container_width=True, key="home_member_manage"):
            go("member")
    else:
        st.markdown(
            "<div class='saju-card'><div class='saju-title'><span>⭐ 회원가입하면 받는 혜택</span>"
            "<span class='nawoon-badge'>무료 가입</span></div>"
            "<div style='color:#dbe4f5;font-size:14px;line-height:1.75;'>"
            "<b>회원 기준:</b> 이메일·비밀번호 등록과 개인정보 수집·이용 필수 동의를 마친 가입 완료 계정만 회원입니다. "
            "단순 방문·예약·주문만으로는 회원이 되지 않습니다.<br>"
            "① 명식을 계정에 저장해 다시 로그인해도 이어보기 ② 내 명식 기준 오늘운세 개인화 "
            "③ 상담예약 10% 할인·우선 확인 ④ 전자책 회원 맛보기<br>"
            "마케팅 안내는 별도 선택 동의한 회원에게만 보내며, 동의하지 않아도 가입과 혜택 이용에 불이익이 없습니다."
            "</div></div>", unsafe_allow_html=True)
        _mb1, _mb2 = st.columns(2)
        if _mb1.button("⭐ 무료 회원가입", type="primary", use_container_width=True, key="home_member_join"):
            go("member")
        if _mb2.button("회원 로그인", use_container_width=True, key="home_member_login"):
            go("member")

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
        if st.button("🗑 등록된 명식 삭제", use_container_width=True, key="delete_saved_saju"):
            st.session_state.profile_pillars = ""
            st.session_state.profile_row = {}
            st.session_state.profile_meta = {}
            for _path in (SAVED_SAJU_FILE, SESSION_SAJU_FILE):
                try:
                    if os.path.exists(_path):
                        os.remove(_path)
                except Exception:
                    pass
            st.rerun()
    else:
        if st.button("+ 사주 등록하고 오늘 운세 보기", type="primary", use_container_width=True):
            go("birth")

    st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
    q1, q2 = st.columns(2)
    if q1.button("🌊 대운 기록 타임라인", use_container_width=True):
        go("timeline")
    if q2.button("📖 나운명리 전자책 열람", use_container_width=True):
        go("ebook")

    # --- 오늘의 이야기: 재미·유익·감동으로 머물 이유 ---
    _stories = [
        ("우산 하나, 인연 하나", "비 오는 밤, 우산이 하나뿐인 두 사람이 같은 방향으로 걸었습니다. 사주에서 인연은 거창한 사건이 아니라, 같은 방향을 걷는 작은 선택에서 시작됩니다. 오늘 당신 곁에서 같은 방향으로 걷는 사람은 누구인가요?"),
        ("메모 속 한 줄", "오래된 수첩에서 '그날 포기하지 않길 잘했다'는 한 줄을 발견한 사람이 있습니다. 대운은 어느 날 갑자기 바뀌지 않습니다. 포기하지 않은 날들이 쌓여 방향이 됩니다."),
        ("두 정거장 더", "내릴 곳을 지나쳐 두 정거장 더 간 날, 우연히 옛 친구를 만났습니다. 때로 운은 계획대로 되지 않을 때 열립니다. 오늘의 어긋남을 너무 빨리 나쁘다고 정하지 마세요."),
        ("내일은 제가 먼저", "늘 받기만 하던 사람이 처음으로 먼저 안부를 물었습니다. 관계의 운은 주는 쪽이 바뀔 때 함께 바뀝니다. 오늘 한 사람에게 먼저 연락해 보세요."),
        ("작은 불씨", "겨울밤 작은 불씨 하나가 방 전체를 데웁니다. 사주의 화(火)가 약한 사람에게 따뜻한 말 한마디는 개운법입니다. 오늘 누군가의 불씨가 되어 주세요."),
        ("강물은 돌아간다", "강은 바위를 만나면 부수지 않고 돌아갑니다. 막힌 운 앞에서 필요한 건 힘이 아니라 방향일 때가 많습니다. 돌아가는 길이 늦는 길은 아닙니다."),
        ("별은 낮에도 있다", "낮에도 별은 떠 있지만 보이지 않을 뿐입니다. 지금 보이지 않는다고 당신의 빛이 없는 건 아닙니다. 어두워질 때까지, 조금만 더 가 보세요."),
    ]
    _today = _now_kst().date()
    _story = _stories[_today.toordinal() % len(_stories)]
    _tomorrow = _stories[(_today.toordinal() + 1) % len(_stories)]
    st.markdown(
        "<div class='saju-card'>"
        f"<div class='saju-title'><span>🌙 오늘의 이야기 · {_story[0]}</span><span class='nawoon-badge'>1분</span></div>"
        f"<div style='color:#dbe4f5; font-size:14.5px; line-height:1.85;'>{_story[1]}</div>"
        f"<div style='color:#8fa3c4; font-size:12.5px; margin-top:10px;'>내일 이야기 예고 · 「{_tomorrow[0]}」 — 내일 아침, 여기서 이어집니다.</div>"
        "</div>",
        unsafe_allow_html=True,
    )

    # --- 오늘의 행동지침 · 위로 · 궁금증 해소 ---
    _comfort = [
        "오늘 하루가 뜻대로 안 풀려도, 당신이 부족해서가 아닙니다. 흐름이 느린 날도 있는 겁니다.",
        "비교하지 마세요. 남의 대운과 내 대운은 계절이 다릅니다. 내 계절은 내 속도로 옵니다.",
        "불안한 마음은 잘못된 신호가 아닙니다. 중요한 결정을 앞두고 있다는 뜻일 뿐입니다.",
        "어제 못한 일은 오늘의 짐이 아닙니다. 오늘 할 수 있는 한 가지만 정하면 됩니다.",
        "관계가 어긋날 때는 상대가 나빠서가 아니라, 서로의 흐름이 다른 날일 수 있습니다.",
        "돈 걱정이 클수록 큰 결정은 하루 미루세요. 흐름이 가라앉으면 판단이 맑아집니다.",
        "쉬는 것도 운을 모으는 일입니다. 비어 있어야 새 기운이 들어옵니다.",
        "오늘의 작은 실천 하나가, 석 달 뒤에는 방향이 되어 있습니다.",
        "마음이 급할수록 결정은 천천히. 운은 급한 사람보다 준비된 사람에게 붙습니다.",
        "잘 안 풀리는 날에도 밥은 챙겨 드세요. 몸이 버텨야 운도 버팁니다.",
        "누군가의 한마디에 하루를 맡기지 마세요. 오늘의 주인공은 당신입니다.",
        "기다림이 길다고 해서 오지 않는 것은 아닙니다. 계절은 반드시 바뀝니다.",
        "오늘 못한 사과, 오늘 못한 감사. 짧은 문자 하나면 충분합니다.",
        "돈은 흐름이고, 흐름은 정리에서 시작됩니다. 지갑부터 가볍게 하세요.",
        "사랑은 확인하려 들수록 멀어지고, 믿어줄수록 가까워집니다.",
        "몸이 보내는 신호를 무시하지 마세요. 쉬라는 뜻일 때가 많습니다.",
        "어제의 실수는 오늘의 교재입니다. 같은 페이지를 반복하지 않으면 됩니다.",
        "귀인은 멀리 있지 않습니다. 오늘 만나는 사람 중 한 명이 그럴 수 있습니다.",
        "결정을 미루는 것도 결정입니다. 다만 기한은 스스로 정하세요.",
        "웃을 일이 없어도 웃어보세요. 표정이 흐름을 먼저 바꿉니다.",
        "오늘 하루, 당신 편은 당신입니다. 그 사실 하나로 충분한 날도 있습니다.",
    ]
    _micro = [
        "물 한 잔 마시고 창밖을 1분 보세요.",
        "미뤄둔 연락 한 통을 오늘 끝내세요.",
        "지갑과 가방을 3분만 정리하세요.",
        "오늘 할 일 3가지만 적고 하나를 지우세요.",
        "고마운 사람 한 명에게 짧게 인사하세요.",
        "결정 하나를 내일로 미루고 이유를 적어두세요.",
        "10분 걷고 나서 다시 생각하세요.",
    ]
    _actions = {
        "비견": ("내 기준을 먼저 정하세요", "남의 속도에 맞추지 말고, 오늘 할 일 1순위를 스스로 정해 끝내세요.", "충동적인 경쟁·비교는 피하세요."),
        "식상": ("말하고 보여주세요", "미뤄둔 연락, 제안, 글을 오늘 밖으로 꺼내세요. 표현이 기회를 부릅니다.", "말이 앞서는 약속은 한 번 더 확인하세요."),
        "재성": ("챙기고 정리하세요", "미수금·영수증·계약서를 정리하고, 받을 것을 챙기세요. 작은 결실이 큰 흐름을 엽니다.", "큰 지출·투자는 내일로 미루세요."),
        "관성": ("원칙대로 처리하세요", "해야 할 일을 순서대로 처리하면 신뢰가 쌓이는 날입니다. 서류·기한을 확인하세요.", "감정 섞인 대답은 피하고 한 박자 쉬세요."),
        "인성": ("채우고 배우세요", "읽고, 쉬고, 몸을 돌보세요. 오늘 채운 에너지가 내일의 결정력이 됩니다.", "무리한 일정 추가는 피하세요."),
    }
    _row = st.session_state.get("profile_row") or {}
    if _row.get("day_stem"):
        _fort = get_daily_fortune(_row["day_stem"], row=_row)
        _theme = _fort.get("theme", "")
        _ten = {"주체·경쟁": "비견", "성장·표현": "식상", "결실·재물": "재성", "책임·결단": "관성", "안정·휴식": "인성"}.get(_theme, "인성")
        _act = _actions[_ten]
        _guide = f"오늘은 <b>{_theme}</b>의 날, {_fort.get('score', '')}점입니다.<br/><b>✔ 할 것:</b> {_act[0]} — {_act[1]}<br/><b>✘ 피할 것:</b> {_act[2]}<br/><b>🌱 오늘의 작은 실천:</b> {_micro[_today.toordinal() % len(_micro)]}"
    else:
        _common = list(_actions.values())[_today.toordinal() % len(_actions)]
        _guide = f"오늘 모두에게 맞는 지침입니다.<br/><b>✔ 할 것:</b> {_common[0]} — {_common[1]}<br/><b>✘ 피할 것:</b> {_common[2]}<br/><b>🌱 오늘의 작은 실천:</b> {_micro[_today.toordinal() % len(_micro)]}<br/>사주를 등록하면 이 지침이 <b>내 일간 기준</b>으로 매일 바뀝니다. 등록은 1분이면 됩니다."
    st.markdown(
        "<div class='saju-card'>"
        "<div class='saju-title'><span>🧭 오늘의 행동지침</span><span class='nawoon-badge'>매일 아침 확인</span></div>"
        f"<div style='color:#dbe4f5; font-size:14.5px; line-height:1.85;'>{_guide}</div>"
        f"<div style='color:#f7dc9c; font-size:14px; line-height:1.8; margin-top:10px;'>💛 {_comfort[_today.toordinal() % len(_comfort)]}</div>"
        "</div>",
        unsafe_allow_html=True,
    )
    st.markdown("**✅ 오늘 체크리스트** — 하나씩 지워보세요")
    _checks = ["오늘 운세 확인했다", "행동지침 중 하나를 실천했다", "궁금한 것 하나를 물어봤다", "내일 이야기 예고를 봤다"]
    _done = sum(1 for i, c in enumerate(_checks) if st.checkbox(c, key=f"daily_check_{_today}_{i}"))
    if _done == len(_checks):
        st.success("오늘 흐름을 다 챙기셨네요. 내일 아침, 새 행동지침으로 만나요.")
    elif _done:
        st.caption(f"{_done}/{len(_checks)} 완료 — 나머지도 천천히 챙겨보세요.")

    # 저녁 회고: 하루 두 번째 방문 이유 (아침 지침 → 저녁 확인)
    if _now_kst().hour >= 18:
        st.markdown("**🌙 오늘 저녁 회고** — 행동지침, 실천하셨나요?")
        _ev1, _ev2 = st.columns(2)
        if _ev1.button("✔ 실천했어요", use_container_width=True, key="evening_yes"):
            st.session_state[f"evening_{_today}"] = "yes"
        if _ev2.button("아직 못 했어요", use_container_width=True, key="evening_no"):
            st.session_state[f"evening_{_today}"] = "no"
        _ev = st.session_state.get(f"evening_{_today}")
        if _ev == "yes":
            st.success("잘하셨습니다. 작은 실천이 쌓이면 흐름이 바뀝니다. 내일 아침 새 지침으로 만나요.")
        elif _ev == "no":
            st.info("괜찮습니다. 지금 작은 실천 하나만 해보세요. 그것으로 오늘은 충분합니다.")

    st.markdown(
        "<div class='saju-card'>"
        "<div class='saju-title'><span>❓ 요즘 가장 궁금한 것, 바로 물어보세요</span></div>"
        "<div style='color:#dbe4f5; font-size:14px; line-height:1.8;'>돈이 언제 풀릴지, 그 사람과 이어질지, 이직해도 될지. 혼자 검색하며 불안해하지 말고, 내 명식 기준으로 답을 들어보세요.</div>"
        "</div>",
        unsafe_allow_html=True,
    )
    # 명식 저장한 사람에게는 매일 바뀌는 질문을 보여주고, 답은 이 페이지에서 바로 보여준다
    _daily_qs = {
        "💰 돈·재물운": [
            "제 사주에서 돈·재물운은 언제부터 풀리나요? 지금 조심할 것과 챙길 것을 알려주세요.",
            "오늘 제 재물 흐름에서 놓치지 말아야 할 기회는 무엇인가요?",
            "돈이 새는 습관이 제 사주에 보이나요? 막는 방법을 알려주세요.",
            "이번 달 큰 지출을 해도 되는 시기인가요?",
            "제 사주에 맞는 돈 버는 방식은 무엇인가요?",
            "지금 하는 일이 돈으로 이어지려면 무엇이 필요한가요?",
            "재물운을 여는 오늘의 작은 실천 하나를 알려주세요.",
        ],
        "💗 연애·인연": [
            "제 사주에서 연애·인연운은 어떤 흐름인가요? 지금 관계에서 조심할 점을 알려주세요.",
            "오늘 인연운에서 제가 먼저 해야 할 행동은 무엇인가요?",
            "그 사람과의 관계, 기다려야 할까요 움직여야 할까요?",
            "제 사주에 맞는 인연의 모습은 어떤 사람인가요?",
            "반복되는 연애 패턴이 제 사주에 보이나요?",
            "결혼 시기를 볼 때 제 사주에서 중요한 신호는 무엇인가요?",
            "오늘 관계에서 오해를 풀 수 있는 한마디를 알려주세요.",
        ],
        "💼 일·이직": [
            "제 사주에서 일·이직운은 어떤가요? 움직여도 되는 시기와 조심할 점을 알려주세요.",
            "오늘 일에서 성과를 내는 제 사주만의 방식은 무엇인가요?",
            "지금 직장에서 버텨야 할까요, 옮겨야 할까요?",
            "제 사주에 맞는 일의 방향과 피해야 할 환경은 무엇인가요?",
            "승진·인정받기 위해 지금 챙겨야 할 것은 무엇인가요?",
            "사업·부업을 시작해도 되는 흐름인가요?",
            "오늘 업무에서 실수를 줄이는 행동지침을 알려주세요.",
        ],
    }
    _q_idx = _today.toordinal() % 7
    # 명식이 없는 첫 방문자에게도 답을 먼저 보여준다 (페이지 이동으로 답을 못 보는 문제 방지)
    _general_a = {
        "💰 돈·재물운": "돈 걱정이 크다는 건, 그만큼 삶을 책임지고 있다는 뜻입니다. 오늘은 큰 결정보다 새는 돈 하나를 막는 날로 삼아보세요. 받을 것, 미뤄둔 정산, 자동결제 목록을 확인하는 작은 정리가 흐름을 바꿉니다. 다만 이 답은 모두에게 맞는 일반 답입니다. 내 명식을 등록하면 돈이 풀리는 시기와 조심할 때를 내 일간 기준으로 정확히 볼 수 있습니다.",
        "💗 연애·인연": "인연 앞에서 조급해지는 마음은 자연스러운 일입니다. 오늘은 상대의 답을 재촉하기보다, 내 마음을 짧고 따뜻하게 전하는 한마디가 관계를 움직입니다. 기다림과 움직임 중 어느 쪽이 맞는지는 사람마다 다릅니다. 내 명식을 등록하면 내 인연의 흐름과 지금 관계에서 조심할 점을 정확히 볼 수 있습니다.",
        "💼 일·이직": "일을 두고 흔들리는 건, 더 나은 방향을 찾고 있다는 신호입니다. 오늘은 감정으로 결정하지 말고, 지금 자리에서 얻을 것과 옮겼을 때 얻을 것을 종이에 나눠 적어보세요. 움직여도 되는 시기는 명식마다 다릅니다. 내 명식을 등록하면 이직·사업의 시기와 조심할 점을 내 흐름 기준으로 볼 수 있습니다.",
    }
    qq1, qq2, qq3 = st.columns(3)
    for _col, (_label, _qs) in zip((qq1, qq2, qq3), _daily_qs.items()):
        if _col.button(_label, use_container_width=True, key=f"home_q_{_label}"):
            st.session_state["home_q"] = _qs[_q_idx]
            st.session_state["home_q_label"] = _label
        _col.caption(_qs[_q_idx])
    if st.session_state.get("home_q"):
        _hq = st.session_state["home_q"]
        _hl = st.session_state.get("home_q_label", "💰 돈·재물운")
        if _row.get("day_stem"):
            if st.session_state.get("home_q_done") != _hq:
                with st.spinner("답변을 준비하고 있습니다..."):
                    _ctx = f"사주팔자: {st.session_state.profile_pillars}, 일간: {_row.get('day_stem', '')}, 월지: {_row.get('month_branch', '')}"
                    _ans, _ = chat_like_human(_hq, _ctx, mode="chat", row=_row)
                st.session_state["home_q_done"] = _hq
                st.session_state["home_a"] = _ans
            _shown_a = st.session_state.get("home_a", "")
        else:
            _shown_a = _general_a.get(_hl, "")
        st.markdown(
            "<div class='saju-card'><div class='saju-title'><span>✨ 오늘의 답</span></div>"
            f"<div style='color:#f7dc9c;font-size:13px;margin-bottom:10px;'>Q. {_hq}</div>"
            f"<div style='color:#f3efe6;font-size:15px;line-height:1.9;word-break:keep-all;'>{format_answer_html(_shown_a)}</div></div>",
            unsafe_allow_html=True,
        )
        if st.checkbox("✔ 이 답을 확인했어요", key=f"home_a_check_{_today}_{sum(ord(c) for c in _hq) % 99999}"):
            st.success("확인 완료! 내일은 다른 질문이 기다리고 있어요.")
        if not _row.get("day_stem"):
            if st.button("🔮 내 명식으로 정확히 보기 (1분 등록)", type="primary", use_container_width=True, key="home_q_register"):
                go("birth")

    # --- 전환 퍼널: 머물 이유 · 전자책 이유 · 상담 이유 ---
    st.markdown(
        "<div class='saju-card'>"
        "<div class='saju-title'><span>🔮 왜 자꾸 다시 보게 될까요?</span></div>"
        "<div style='color:#dbe4f5; font-size:14px; line-height:1.75;'>"
        "운세는 한 번 보고 끝나는 정보가 아닙니다. <b>오늘의 흐름</b>이 바뀌고, <b>대운의 방향</b>이 조금씩 드러나고, "
        "어제 놓친 신호가 오늘 다시 보입니다.<br/>"
        "① 아침에 오늘 운세 확인 → ② 내 명식에서 이유 찾기 → ③ 궁금한 한 가지를 AI에게 묻기 → "
        "④ 그래도 걸리는 문제는 선생님과 직접 상담하기.<br/>"
        "이 네 단계가 매일 이어지도록 만들었습니다. 한 번 등록한 사주는 보관되니, 내일도 바로 이어서 볼 수 있습니다."
        "</div></div>",
        unsafe_allow_html=True,
    )
    f1, f2 = st.columns(2)
    if f1.button("☀ 오늘 흐름부터 확인하기", type="primary", use_container_width=True, key="funnel_daily"):
        go("daily" if st.session_state.profile_pillars else "birth")
    if f2.button("💬 궁금한 것 하나 묻기", use_container_width=True, key="funnel_chat"):
        go("chat")

    st.markdown(
        "<div class='saju-card'>"
        "<div class='saju-title'><span>📖 전자책을 사야 하는 이유</span><span class='nawoon-badge'>1,000원부터</span></div>"
        "<div style='color:#dbe4f5; font-size:14px; line-height:1.75;'>"
        "무료 운세는 <b>오늘</b>을 보여줍니다. 전자책은 <b>왜 이런 흐름이 반복되는지</b>를 보여줍니다.<br/>"
        "• 내 사주의 약한 고리와 채우는 법을 스스로 확인할 수 있습니다<br/>"
        "• 상담 전에 읽으면 질문이 정확해져 상담 시간이 아깝지 않습니다<br/>"
        "• 커피 한 잔보다 싼 1,000원·5,000원, 한 번 사면 계속 다시 읽습니다<br/>"
        "미리보기 3쪽을 먼저 읽어보세요. 궁금증이 남으면 그게 살 이유입니다."
        "</div></div>",
        unsafe_allow_html=True,
    )
    if st.button("📖 전자책 미리보기 · 구매하기", type="primary", use_container_width=True, key="funnel_ebook"):
        go("ebook")

    st.markdown(
        "<div class='saju-card'>"
        "<div class='saju-title'><span>📞 상담을 받아야 하는 이유</span><span class='nawoon-badge'>29년 경력</span></div>"
        "<div style='color:#dbe4f5; font-size:14px; line-height:1.75;'>"
        "AI와 전자책은 <b>일반적인 해석</b>까지입니다. 이직·연애·돈·가족처럼 <b>내 사정</b>이 얽힌 결정은 "
        "명식만으로 답이 안 나옵니다.<br/>"
        "• 29년 임상 경험의 선생님이 내 상황까지 듣고 판단합니다<br/>"
        "• 10분 12,000원부터, 입금 순으로 예약이 확정됩니다<br/>"
        "• 총운 PDF 20,000원은 내 사주 전체를 문서로 남겨 다시 볼 수 있습니다<br/>"
        "혼자 며칠 고민할 일을, 한 번의 상담으로 정리하세요."
        "</div></div>",
        unsafe_allow_html=True,
    )
    r1, r2 = st.columns(2)
    if r1.button("📞 선생님 상담 예약하기", type="primary", use_container_width=True, key="funnel_reserve"):
        go("reserve")
    if r2.button("📄 총운 PDF 20,000원 주문", use_container_width=True, key="funnel_pdf"):
        go("pdf")

    # 2026-12-25 후기·실전사례·친추 전환 강화: 크몽 실제 후기 + 익명 예시 사례 3선 + 큰 글씨 CTA + 후기 안내
    st.markdown(_lounge.review_trust_html(), unsafe_allow_html=True)
    st.markdown(_lounge.review_write_html(), unsafe_allow_html=True)

    with st.expander("❓ 자주 묻는 질문"):
        st.markdown(
            "**무료로 어디까지 볼 수 있나요?** 오늘 운세, 명식, AI 상담 하루 3회까지 무료입니다.\n\n"
            "**전자책과 상담, 뭐가 다른가요?** 전자책은 스스로 공부하는 책, 상담은 내 사정에 맞춘 판단입니다. "
            "책을 먼저 읽고 상담하면 질문이 정확해집니다.\n\n"
            "**상담은 어떻게 확정되나요?** 예약 접수 후 입금 순으로 확정되고, 확정 문자·메일이 발송됩니다.\n\n"
            "**회원은 어떤 기준인가요?** 이메일·비밀번호 등록과 개인정보 수집·이용 필수 동의를 마친 가입 완료 계정만 회원입니다. "
            "회원 혜택은 명식 저장, 오늘운세 개인화, 상담예약 10% 할인·우선 확인, 전자책 회원 맛보기(분량이 적은 책은 전권 열람)입니다.\n\n"
            "**마케팅 안내는 누구에게 가나요?** 마케팅 수신에 별도로 동의한 회원에게만 활용합니다. 동의는 선택이며 회원 페이지에서 언제든 철회할 수 있습니다.\n\n"
            "**결과가 보장되나요?** 사주는 흐름을 읽는 도구입니다. 결정은 본인이 하되, 판단 재료는 충분히 드립니다."
        )

    if st.session_state.get("is_admin"):
        with st.expander("🛠️ 연구소 관리자 메뉴"):
            if st.button("관리자 설정 페이지 열기", use_container_width=True):
                go("admin")



# 후반전 돈복 TOP7: 출생년 입력 공개 페이지 (2026-12-23)
TOP7_DATA = [
    {"rank": 1, "animal": "돼지띠", "hanja": "亥", "years": [1971, 1983, 1995],
     "flow": "해수(亥水)는 재물을 품는 큰 물. 베풀고 나누는 성품이 후반전엔 사람 복으로 돌아와 돈길이 넓어지는 경향이 가장 두드러집니다.",
     "care": "정이 많아 빌려준 돈이 묶이기 쉽습니다. 보증·동업·큰돈 대여는 문서로 확인하고 한도를 먼저 정하세요."},
    {"rank": 2, "animal": "소띠", "hanja": "丑", "years": [1973, 1985, 1997],
     "flow": "축토(丑土)는 묵묵히 쌓는 창고의 흙. 전반전의 꾸준함이 후반전에 자산과 신용으로 굳어지는 경향이 강합니다.",
     "care": "한곳에 오래 묶어 두는 돈은 점검 주기를 정하세요. 고집으로 버티는 투자는 흐름을 늦출 수 있습니다."},
    {"rank": 3, "animal": "말띠", "hanja": "午", "years": [1978, 1990, 2002],
     "flow": "오화(午火)는 멀리 뻗는 불의 기운. 활동 반경과 사람을 넓힐수록 후반전 수입의 문이 열리는 경향이 있습니다.",
     "care": "속도가 붙을수록 지출도 빨라집니다. 큰 결정은 하루 쉬고, 계약 조건을 다시 읽어 보세요."},
    {"rank": 4, "animal": "뱀띠", "hanja": "巳", "years": [1977, 1989, 2001],
     "flow": "사화(巳火)는 안으로 모으는 불. 정보와 안목을 쌓아 두었다가 후반전에 정확한 한 수로 바꾸는 경향이 있습니다.",
     "care": "혼자 판단이 길어지면 기회를 놓칠 수 있습니다. 믿을 사람 한 명과 숫자를 나눠 확인하세요."},
    {"rank": 5, "animal": "닭띠", "hanja": "酉", "years": [1981, 1993, 2005],
     "flow": "유금(酉金)은 다듬어 값어치를 만드는 금. 전문성과 꼼꼼함이 후반전에 이름값과 수입으로 이어지는 경향이 있습니다.",
     "care": "완벽하게 준비하다 시작이 늦어질 수 있습니다. 작은 규모로 먼저 열고 다듬어 가세요."},
    {"rank": 6, "animal": "개띠", "hanja": "戌", "years": [1970, 1982, 1994],
     "flow": "술토(戌土)는 지키고 책임지는 흙. 신뢰를 쌓은 만큼 후반전에 맡겨지는 일과 돈이 늘어나는 경향이 있습니다.",
     "care": "남의 책임까지 떠안으면 내 몫이 줄어듭니다. 도움의 범위와 대가를 먼저 분명히 하세요."},
    {"rank": 7, "animal": "토끼띠", "hanja": "卯", "years": [1975, 1987, 1999],
     "flow": "묘목(卯木)은 부드럽게 자라는 나무. 관계와 감각을 살릴수록 후반전에 작은 수입이 여러 갈래로 열리는 경향이 있습니다.",
     "care": "부탁을 거절하지 못해 새는 돈이 생기기 쉽습니다. 정기 지출부터 정리해 보세요."},
]
ZODIAC_ANIMALS = ["쥐띠", "소띠", "호랑이띠", "토끼띠", "용띠", "뱀띠",
                  "말띠", "양띠", "원숭이띠", "닭띠", "개띠", "돼지띠"]


def page_top7():
    nav_bar()
    st.markdown(
        "<div style='border:1px solid rgba(247,220,156,.8);border-radius:22px;padding:22px 16px;margin:8px 0 14px;"
        "background:linear-gradient(160deg,#3b0764,#7c2d12 58%,#0b1530);text-align:center;"
        "box-shadow:0 16px 40px rgba(0,0,0,.5),0 0 30px rgba(230,193,122,.28);'>"
        "<div style='color:#fde68a;font-size:12.5px;font-weight:800;letter-spacing:1px;'>✦ AI 생성 콘텐츠 · 나운명리 since 1998</div>"
        "<div style='color:#fff;font-size:25px;font-weight:900;line-height:1.35;margin:10px 0 6px;word-break:keep-all;'>"
        "앞날의 고생이 뒷날의 복으로 돌아오는 사람</div>"
        "<div style='color:#f7dc9c;font-size:20px;font-weight:900;'>후반전 돈복 흐름 TOP7</div>"
        "<div style='color:#e5e7eb;font-size:13.5px;line-height:1.65;margin-top:10px;word-break:keep-all;'>"
        "태어난 해를 넣으면 내 띠와 TOP7 순위를 바로 찾아 드려요.<br/>"
        "입춘 전(대체로 1월~2월 초) 출생은 전년도 띠로 보기도 합니다.</div></div>",
        unsafe_allow_html=True,
    )

    with st.form("top7_birth_year_form"):
        birth_year = st.number_input(
            "태어난 해 (네 자리)", min_value=1930, max_value=2026,
            value=int(st.session_state.get("top7_birth_year", 1985)), step=1,
            help="예) 1985",
        )
        submitted = st.form_submit_button("내 순위 찾기", type="primary", use_container_width=True)
    if submitted:
        st.session_state["top7_birth_year"] = int(birth_year)
        st.session_state["top7_checked"] = True

    my_animal = None
    if st.session_state.get("top7_checked"):
        year = int(st.session_state.get("top7_birth_year", 0) or 0)
        if 1930 <= year <= 2026:
            my_animal = ZODIAC_ANIMALS[(year - 4) % 12]
            mine = next((x for x in TOP7_DATA if x["animal"] == my_animal), None)
            if mine:
                st.markdown(
                    "<div style='border:2px solid #f7dc9c;border-radius:20px;padding:18px 16px;margin:12px 0;"
                    "background:linear-gradient(160deg,#7f1d1d,#3b0764);text-align:center;'>"
                    "<div style='color:#fde68a;font-weight:900;'>★ 내 띠가 여기 있어요 ★</div>"
                    f"<div style='color:#fff;font-size:24px;font-weight:900;margin:8px 0;'>{year}년생 {my_animal} · {mine['rank']}위</div>"
                    f"<div style='color:#e5e7eb;font-size:14px;line-height:1.75;text-align:left;'><b style='color:#f7dc9c;'>흐름</b> {mine['flow']}<br/>"
                    f"<b style='color:#f7dc9c;'>조심할 것</b> {mine['care']}</div></div>",
                    unsafe_allow_html=True,
                )
                share_text = f"후반전 돈복 TOP7에서 {year}년생 {my_animal}은 {mine['rank']}위래요. 내 순위도 확인해 보세요 https://nawoon.onrender.com/?tab=top7"
            else:
                st.info(f"{year}년생 {my_animal}은 이번 TOP7에는 없지만, 띠는 큰 흐름일 뿐이에요. "
                        "내 사주 전체의 재물 흐름은 무료 오늘 운세와 카카오 채널에서 이어서 보실 수 있어요.")
                share_text = f"후반전 돈복 TOP7, 내 출생년 순위를 확인해 보세요 https://nawoon.onrender.com/?tab=top7"
            st.caption("가족에게 공유할 문장")
            st.code(share_text, language=None)

    st.markdown("### 7위부터 한 장씩 공개해 보세요")
    st.caption("1위는 맨 마지막에 열립니다. 내 띠가 있을까요?")
    revealed = int(st.session_state.get("top7_revealed", 0) or 0)
    c1, c2 = st.columns(2)
    if c1.button("다음 순위 공개", use_container_width=True, key="top7_reveal_next", disabled=revealed >= 7):
        st.session_state["top7_revealed"] = min(7, revealed + 1)
        st.rerun()
    if c2.button("순서대로 전부 공개", use_container_width=True, key="top7_reveal_all"):
        st.session_state["top7_revealed"] = 7
        st.rerun()
    st.progress(revealed / 7, text=f"공개 {revealed}/7장")

    ordered = sorted(TOP7_DATA, key=lambda x: x["rank"], reverse=True)
    for idx, item in enumerate(ordered):
        is_mine = my_animal == item["animal"]
        is_open = idx < revealed or is_mine
        years_text = " · ".join(f"{y}년생" for y in item["years"])
        if is_open:
            border = "#f7dc9c" if is_mine else "rgba(230,193,122,.45)"
            badge = " ★ 내 띠" if is_mine else ""
            st.markdown(
                f"<div style='border:1.5px solid {border};border-radius:18px;padding:16px;margin:10px 0;"
                "background:linear-gradient(160deg,#16265a,#0b1530);'>"
                f"<div style='color:#f7dc9c;font-size:20px;font-weight:900;'>{item['rank']}위 {item['animal']} {item['hanja']}{badge}</div>"
                f"<div style='color:#c9d4ea;font-size:13px;margin:5px 0 10px;'>대표 출생년 {years_text}</div>"
                f"<div style='color:#e5e7eb;font-size:14px;line-height:1.75;'><b style='color:#f7dc9c;'>흐름</b> {item['flow']}<br/>"
                f"<b style='color:#f7dc9c;'>조심할 것</b> {item['care']}</div></div>",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                "<div style='border:1px solid rgba(230,193,122,.35);border-radius:18px;padding:18px;margin:10px 0;"
                "background:rgba(230,193,122,.08);text-align:center;color:#f7dc9c;font-weight:800;'>"
                f"{item['rank']}위는 누구일까요? 위 버튼으로 공개해 보세요</div>",
                unsafe_allow_html=True,
            )

    st.markdown(
        "<div style='text-align:center;color:#e5e7eb;font-size:14.5px;line-height:1.75;margin:18px 0 10px;'>"
        "전반전의 땀은 사라지지 않습니다.<br/><b style='color:#f7dc9c;'>후반전, 흐름을 읽는 사람이 복을 지킵니다.</b></div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<div style='text-align:center;margin:12px 0;'>"
        "<a href='https://pf.kakao.com/_wDjDX' target='_blank' style='display:inline-block;background:#fee500;color:#191919;"
        "font-weight:900;text-decoration:none;border-radius:14px;padding:13px 20px;'>💛 카카오 채널 친구 추가 · 검색 ID nawoon</a></div>"
        "<div style='text-align:center;font-size:13px;color:#c9d4ea;'>"
        "<a href='?tab=daily' target='_self' style='color:#f7dc9c;font-weight:800;'>무료 오늘 운세 이어서 보기 →</a></div>",
        unsafe_allow_html=True,
    )
    st.caption("이 화면의 글은 AI 생성 콘텐츠입니다. 띠별 경향으로 보는 재미 콘텐츠이며, 부자가 된다는 보장이나 단정이 아닙니다. "
               "정확한 재물 흐름은 생년월일시 전체 명식으로 확인하세요.")


# 띠별 2027 랜딩 퍼널 (2026-12-26, 오리지널 문구)
TTI2027 = [
    ("쥐띠", "子", "rat", "자미해(子未害)·원진", "관계에서 작은 어긋남이 생기기 쉬운 해", "가까운 사람과의 약속은 말보다 글로 남기세요. 돈거래는 한 번 더 확인하면 흐름이 안정됩니다."),
    ("소띠", "丑", "ox", "축미충(丑未沖)", "자리와 방향이 흔들리며 다시 정하는 해", "이사·이직·계약 변경은 서두르지 말고 조건을 비교하세요. 흔들림 뒤에 맞는 자리가 보입니다."),
    ("호랑이띠", "寅", "tiger", "인오술 화국과 가까운 흐름", "활동 반경이 넓어지며 이름이 알려지는 해", "새로운 모임과 발표 자리가 복이 됩니다. 체력 관리를 함께 챙기세요."),
    ("토끼띠", "卯", "rabbit", "해묘미 삼합(亥卯未)", "사람의 도움으로 일이 풀리는 해", "혼자 해결하려 하지 말고 먼저 손을 내미세요. 관계에서 기회가 옵니다."),
    ("용띠", "辰", "dragon", "진토와 미토의 비화", "쌓아 온 것을 정리하고 굳히는 해", "벌인 일을 줄이고 핵심 하나에 집중하면 성과가 남습니다."),
    ("뱀띠", "巳", "snake", "사오미 방합(巳午未)", "준비한 실력이 밖으로 드러나는 해", "자격·공부·포트폴리오를 보여 줄 자리를 만드세요."),
    ("말띠", "午", "horse", "오미육합(午未六合)", "합이 들어 인연과 협력이 붙는 해", "함께하는 사람과 역할을 분명히 나누면 돈과 일이 같이 움직입니다."),
    ("양띠", "未", "sheep", "본명년 · 정미년 주인공", "내 해, 방향을 새로 잡는 전환의 해", "큰 결정은 입춘 이후 흐름을 보고 정하세요. 건강과 휴식을 먼저 챙기세요."),
    ("원숭이띠", "申", "monkey", "신금과 미토의 상생", "아이디어가 수입으로 연결되기 쉬운 해", "작게 테스트하고 반응이 오는 것만 키우세요."),
    ("닭띠", "酉", "rooster", "유금과 미토의 상생", "꼼꼼함이 인정받는 해", "문서·숫자·마감 관리가 곧 신뢰와 수입으로 이어집니다."),
    ("개띠", "戌", "dog", "술미파(戌未破)·삼형 주의", "맡은 책임을 다시 나누는 해", "남의 일까지 떠안지 마세요. 도움의 범위와 대가를 먼저 정하세요."),
    ("돼지띠", "亥", "pig", "해묘미 삼합(亥卯未)", "베푼 만큼 사람 복으로 돌아오는 해", "나눔은 좋지만 보증과 큰돈 대여는 문서로 확인하세요."),
]
_BRANCH_HANJA = [x[1] for x in TTI2027]
_YUKHAP = {frozenset(p) for p in [("子","丑"),("寅","亥"),("卯","戌"),("辰","酉"),("巳","申"),("午","未")]}
_SAMHAP = [set("申子辰"), set("亥卯未"), set("寅午戌"), set("巳酉丑")]
_CHUNG = {frozenset(p) for p in [("子","午"),("丑","未"),("寅","申"),("卯","酉"),("辰","戌"),("巳","亥")]}
_HAE = {frozenset(p) for p in [("子","未"),("丑","午"),("寅","巳"),("卯","辰"),("申","亥"),("酉","戌")]}
_PA = {frozenset(p) for p in [("子","酉"),("午","卯"),("辰","丑"),("戌","未"),("寅","亥"),("巳","申")]}

def _branch_relation(a, b):
    if a == b:
        return ("같은 기운", 4)
    pair = frozenset((a, b))
    if pair in _YUKHAP:
        return ("육합", 5)
    if any(a in g and b in g for g in _SAMHAP):
        return ("삼합", 5)
    if pair in _CHUNG:
        return ("충", 2)
    if pair in _HAE:
        return ("해", 2)
    if pair in _PA:
        return ("파", 3)
    return ("무난한 흐름", 3)


def _tti2027_relation_label(reason):
    """띠별 2027 관계 근거 문구를 55+ 단톡방 공유용 짧은 말로 바꾼다."""
    r = str(reason or "")
    if any(k in r for k in ("육합", "삼합", "방합", "상생", "비화")):
        return "합이 드는 띠"
    if any(k in r for k in ("충", "해", "파", "형", "원진")):
        return "한 번 살펴볼 띠"
    if "본명년" in r or "본인" in r:
        return "내 띠의 해"
    return "무난한 띠"


def page_tti2027():
    nav_bar()
    st.markdown(
        "<div style='text-align:center;padding:11px 10px;border:1px solid rgba(230,193,122,.7);border-radius:12px;"
        "background:linear-gradient(90deg,rgba(185,70,58,.28),rgba(230,193,122,.16));color:#ffe9b8;font-weight:900;"
        "font-size:16px;line-height:1.55;margin:6px 0 12px;'>"
        "🐑 2027년, 내 띠는 합일까 주의일까?<br/>"
        "<span style='font-size:14.5px;font-weight:700;'>내 띠 3초 무료 확인 · 정통 고전 심층 풀이 · 크몽 일주 전자책</span></div>",
        unsafe_allow_html=True,
    )
    st.caption("12띠 중 내 띠를 고르면 2027 정미년 합·충과 참고 포인트를 바로 보여 드려요. 생일만 넣으면 무료 맛보기까지 바로 확인됩니다.")
    sel = st.session_state.get("tti2027_animal", "horse")
    cur = next((x for x in TTI2027 if x[2] == sel or x[0] == sel), TTI2027[6])
    years = [y for y in range(1954, 2015) if ZODIAC_ANIMALS[(y - 4) % 12] == cur[0]][-5:]
    years_text = " · ".join(str(y) for y in years) + "년생"
    st.markdown(
        "<div style='border:1px solid rgba(247,220,156,.8);border-radius:22px;padding:22px 16px;margin:8px 0 14px;"
        "background:linear-gradient(160deg,#1b1035,#3b0764 55%,#0b1530);text-align:center;'>"
        "<div style='color:#fde68a;font-size:12.5px;font-weight:800;'>AI 생성 콘텐츠 · 나운명리 since 1998</div>"
        "<div style='color:#c9d4ea;font-size:13px;margin-top:8px;'>2027 정미년 · 붉은 양의 해</div>"
        f"<div style='color:#fff;font-size:26px;font-weight:900;line-height:1.4;margin:8px 0;word-break:keep-all;'>"
        f"2027년, {cur[0]}는<br/>「{cur[4]}」</div>"
        f"<div style='display:inline-block;border:1.5px solid #f472b6;border-radius:999px;padding:6px 14px;color:#fff;font-weight:800;'>"
        f"🔴 {cur[3]}</div>"
        f"<div style='color:#fff;font-size:19px;font-weight:900;margin:14px 0 6px;'>{years_text}</div>"
        "<div style='color:#c9d4ea;font-size:13px;line-height:1.65;'>※ 띠는 입춘(2월 4일 무렵) 기준이에요. "
        "1월이나 2월 초에 태어났다면 앞 해 띠일 수 있어요.</div>"
        f"<div style='color:#e5e7eb;font-size:14.5px;line-height:1.75;margin-top:12px;text-align:left;'>{cur[5]}</div></div>",
        unsafe_allow_html=True)
    # 2026-12-26 바이럴 좋아요·공유 엔진: 55+ 카톡 단톡방 원탭 공유 + 1080 카드 + ❤️ 복 받아가기
    _tti_rel = _tti2027_relation_label(cur[3])
    _tti_share = (
        f"2027 정미년, 나는 {cur[0]} · {_tti_rel}래요! 2027 키워드 — {cur[4]}. "
        f"너는 어떤 띠야? 3초 무료 확인 👉 {_lounge.PWA_URL}"
    )
    _render_html_frame(
        _lounge.viral_share_html(
            _tti_share,
            share_title=f"나운명리 · 2027 {cur[0]} 운세",
            card_eyebrow="2027 정미년 · 띠별 운세",
            card_title=f"{cur[0]} · {_tti_rel}",
            card_sub=f"2027 정미년 · {cur[3]}",
            card_body=cur[4],
            card_body2=cur[5],
            card_kind="zodiac2027",
            heading=f"{cur[0]} 2027 결과, 가족·친구 단톡방에 보여 주세요",
            desc="카톡 단톡방·밴드·문자로 한 번에 보내세요. 보낸 사람도 복 받아 가세요.",
            invite_line="💛 가족·친구 띠도 3초면 확인돼요 — 단톡방에 한 번 눌러 보내 보세요",
        ),
        height=900,
    )
    st.markdown("### 🐍 내 띠 한눈에 고르기 — 12띠")
    cols = st.columns(4)
    for i, item in enumerate(TTI2027):
        if cols[i % 4].button(f"{item[1]} {item[0]}", use_container_width=True, key=f"tti_pick_{item[2]}"):
            st.session_state["tti2027_animal"] = item[2]
            st.rerun()
    st.divider()
    st.markdown("### 🎁 내 생일로 2027년 정밀 보기 (무료 맛보기)")
    st.caption("맛보기는 무료예요. 전체 풀이는 아래 상품에서 이어 보실 수 있어요.")
    with st.form("tti2027_birth_form"):
        c1, c2, c3 = st.columns(3)
        by = c1.number_input("연도", min_value=1930, max_value=2026, value=1990, step=1)
        bm = c2.number_input("월", min_value=1, max_value=12, value=6, step=1)
        bd = c3.number_input("일", min_value=1, max_value=31, value=15, step=1)
        cal = st.radio("달력", ["양력", "음력", "음력 윤달"], horizontal=True)
        submitted = st.form_submit_button("내 생일로 2027년 정밀 보기 ›", type="primary", use_container_width=True)
    if submitted:
        animal = ZODIAC_ANIMALS[(int(by) - 4) % 12]
        item = next(x for x in TTI2027 if x[0] == animal)
        st.session_state["tti2027_animal"] = item[2]
        st.success(f"{int(by)}년생 {animal} · 2027년은 「{item[4]}」 흐름으로 봅니다. 근거는 {item[3]}입니다.")
        st.info(item[5] + " (띠별 경향으로 보는 재미 콘텐츠이며, 보장·단정이 아닙니다. 정확한 흐름은 생년월일시 전체 명식으로 확인하세요.)")
    st.divider()
    st.markdown("### 📚 전체 풀이 이어 보기")
    st.markdown(
        f"<a href='{_lounge.KMONG_GIG_ILJU}' target='_blank' rel='noopener noreferrer' "
        "style='display:block;text-align:center;text-decoration:none;padding:15px 14px;margin:6px 0 12px;"
        "border-radius:16px;border:2px solid #fbe9bd;background:linear-gradient(180deg,#f8e0a6,#e9c678 46%,#d4a94e);"
        "color:#1a2338;font-weight:900;font-size:18px;line-height:1.45;'>"
        "📘 크몽 일주 전자책 바로 보기 · 10,000원~<br/>"
        "<span style='font-size:13.5px;font-weight:700;'>갑자·을축 입문 / 5권 세트 / 60갑자 60권 세트</span></a>",
        unsafe_allow_html=True,
    )
    cards = [
        ("📖 일주 전자책", "내 일주 한 권으로 깊이 보기", "1,000원", "ebook"),
        ("🌿 개운법 전자책", "타고난 사주팔자 내편으로 만드는 법", "5,000원", "ebook"),
        ("🔮 총운 PDF", "명식·대운·세운을 담은 PDF 감정서 소장", "20,000원", "pdf"),
        ("📞 선생님 상담예약", "10분 집중상담부터, 입금 순 확정", "12,000원부터", "reserve"),
    ]
    cc = st.columns(2)
    for i, (title, desc, price, tab) in enumerate(cards):
        with cc[i % 2]:
            st.markdown(
                f"<div style='border:1px solid rgba(230,193,122,.45);border-radius:16px;padding:14px;margin:6px 0;"
                f"background:linear-gradient(160deg,#16265a,#0b1530);min-height:118px;'>"
                f"<div style='color:#fff;font-weight:900;font-size:16px;'>{title}</div>"
                f"<div style='color:#c9d4ea;font-size:13px;line-height:1.6;margin:6px 0;'>{desc}</div>"
                f"<div style='color:#f7dc9c;font-weight:900;font-size:18px;'>{price}</div></div>",
                unsafe_allow_html=True)
            if st.button("보러 가기", use_container_width=True, key=f"tti_card_{i}"):
                go(tab)
    st.caption("크몽 공식 판매자 나운명리 · 누적 거래 824건 · 리뷰 655개 · 4.9★ (2026-12-25 크몽 공개 페이지에서 확인). 후기를 지어내지 않습니다.")
    st.divider()
    # 오늘의 띠 별점 그리드: 오늘 일지와 각 띠 지지의 관계로 결정적 계산
    now = _now_kst()
    try:
        day_gz = (Solar.fromYmdHms(now.year, now.month, now.day, 12, 0, 0).getLunar().getEightChar().getDay() or "甲子").strip()
        day_branch = day_gz[-1]
    except Exception:
        day_branch = _BRANCH_HANJA[now.timetuple().tm_yday % 12]
    scored = []
    for item in TTI2027:
        rel, stars = _branch_relation(item[1], day_branch)
        scored.append((stars, item, rel))
    best = max(s[0] for s in scored)
    best_names = " · ".join(f"{s[1][1]} {s[1][0]}" for s in scored if s[0] == best)
    st.markdown(f"### ⭐ 오늘 가장 좋은 띠")
    st.markdown(
        f"<div style='text-align:center;border:1px solid rgba(247,220,156,.7);border-radius:18px;padding:16px;"
        f"background:linear-gradient(160deg,#3b0764,#0b1530);'>"
        f"<div style='color:#f7dc9c;font-size:21px;font-weight:900;'>{best_names}</div>"
        f"<div style='color:#fde68a;font-size:18px;'>{'★' * best}{'☆' * (5 - best)}</div>"
        f"<div style='color:#c9d4ea;font-size:12.5px;'>오늘 일지 {day_branch}와의 합·충 관계로 계산했어요</div></div>",
        unsafe_allow_html=True)
    gcols = st.columns(3)
    for i, (stars, item, rel) in enumerate(scored):
        with gcols[i % 3]:
            if st.button(f"{item[1]} {item[0]} {'★' * stars}{'☆' * (5 - stars)} {rel}",
                         use_container_width=True, key=f"tti_today_{item[2]}"):
                st.session_state["tti2027_animal"] = item[2]
                st.rerun()
    st.divider()
    # 놀이터: 기억 타로 짝맞추기
    st.markdown("### 🎴 놀이터 · 기억 타로 짝맞추기")
    st.caption("같은 그림 두 장을 찾아보세요. 다 맞히면 오늘의 한 줄을 드려요.")
    symbols = ["🌙", "⭐", "🔮"]
    if "tti_game_deck" not in st.session_state:
        deck = symbols * 2
        random.Random(now.strftime("%Y%m%d")).shuffle(deck)
        st.session_state["tti_game_deck"] = deck
        st.session_state["tti_game_open"] = []
        st.session_state["tti_game_done"] = []
    deck = st.session_state["tti_game_deck"]
    opened = st.session_state.get("tti_game_open", [])
    done = st.session_state.get("tti_game_done", [])
    g2 = st.columns(3)
    for i, sym in enumerate(deck):
        label = sym if (i in opened or i in done) else "🎴"
        if g2[i % 3].button(label, use_container_width=True, key=f"tti_game_{i}", disabled=i in done):
            if i not in opened:
                opened = opened + [i]
                if len(opened) == 2:
                    if deck[opened[0]] == deck[opened[1]]:
                        done = done + opened
                    opened = []
                st.session_state["tti_game_open"] = opened
                st.session_state["tti_game_done"] = done
                st.rerun()
    if len(done) == 6:
        st.success("다 맞혔어요! 오늘의 한 줄: 서두르지 않는 사람이 흐름을 잡습니다.")
        if st.button("다시 섞기", key="tti_game_reset"):
            for k in ("tti_game_deck", "tti_game_open", "tti_game_done"):
                st.session_state.pop(k, None)
            st.rerun()
    st.divider()
    # 감정서/PDF 진본 확인: 기존 총운 PDF 주문 조회와 연결
    st.markdown("### 🔎 감정서·총운 PDF 주문 확인")
    st.caption("총운 PDF 주문번호와 주문 시 연락처를 넣으면 접수·발송 상태를 확인할 수 있어요.")
    v_id = st.number_input("주문번호", min_value=0, step=1, key="tti_verify_id")
    v_phone = st.text_input("주문 시 연락처", key="tti_verify_phone")
    if st.button("확인하기", use_container_width=True, key="tti_verify_btn"):
        order = get_pdf_order(int(v_id)) if v_id else None
        if order and re.sub(r"\D", "", v_phone) == re.sub(r"\D", "", order["phone"] or ""):
            st.success(f"{order['name']}님 · 총운 PDF {int(order['price']):,}원 · 상태: {order['status']}")
        else:
            st.warning("주문번호와 연락처가 일치하는 주문을 찾지 못했습니다.")
    st.markdown(
        "<div style='text-align:center;margin:16px 0;'>"
        "<a href='https://pf.kakao.com/_wDjDX' target='_blank' style='display:inline-block;background:#fee500;color:#191919;"
        "font-weight:900;text-decoration:none;border-radius:14px;padding:13px 20px;'>💛 카카오 채널 친구 추가 · 검색 ID nawoon</a></div>",
        unsafe_allow_html=True)
    st.caption("이 화면의 글은 AI 생성 콘텐츠입니다. 띠별 경향으로 보는 재미 콘텐츠이며 보장·단정이 아닙니다.")

def page_daily():
    nav_bar()
    if is_current_member() and not st.session_state.profile_pillars:
        load_member_profile()
    row = st.session_state.profile_row
    if not st.session_state.profile_pillars or not isinstance(row, dict) or not row.get("day_stem"):
        st.warning("사주를 먼저 등록해주세요.")
        if st.button("+ 사주 등록하기", type="primary", use_container_width=True):
            go("birth")
        return
    fort = get_daily_fortune(row["day_stem"], row=row)
    if is_current_member():
        _mrec = get_user_record(st.session_state.get("email", ""))
        st.markdown(
            "<div class='saju-card'><div class='saju-title'><span>⭐ 회원 개인화 오늘운세</span>"
            "<span class='nawoon-badge'>내 명식 기준</span></div>"
            "<div style='color:#dbe4f5;font-size:14.5px;line-height:1.8;'>"
            f"{_mrec.get('member_name') or '회원'}님의 저장 명식 <b>{st.session_state.profile_pillars}</b>와 "
            f"일간 <b>{STEM_HANGUL.get(row.get('day_stem',''), row.get('day_stem',''))}</b> 기준으로 계산했습니다. "
            f"오늘은 <b>{fort.get('theme','')}</b> 흐름, 종합 <b>{fort.get('score','')}점</b>입니다. "
            "아래 바이오리듬·생활 지침도 이 명식을 기준으로 개인화됩니다."
            "</div></div>", unsafe_allow_html=True)
    else:
        st.info("비회원도 오늘운세를 볼 수 있습니다. 무료 회원가입을 완료하면 명식이 계정에 저장되고, 다시 로그인해도 내 명식 기준 개인화 오늘운세를 이어볼 수 있습니다.")
        if st.button("⭐ 무료 회원가입하고 명식 저장하기", type="primary", use_container_width=True, key="daily_member_join"):
            go("member")
    render_daily_hero(fort)
    # 무료 오늘 운세를 다 본 뒤 유료 상담·총운 PDF로 이어지는 버튼
    _render_upsell_cta("daily")


def page_birth():
    nav_bar()
    if st.button("← 홈으로 돌아가기", key="birth_back_home"):
        go("home")
    st.markdown(
        "<div class='saju-card'><div class='saju-title'><span>☯ 사주 명식 등록</span><span style='font-size:12px;color:#b5bfd3;'>만세력 정밀 산출</span></div>"
        "<div style='font-size:12.5px; color:#b5bfd3;'>생년월일시를 입력하시면 사주팔자 원국과 대운 타임라인·오늘의 운세를 즉시 분석하며 안전하게 보관됩니다.</div></div>",
        unsafe_allow_html=True,
    )

    cur_row = st.session_state.get("profile_row") or {}
    cur_meta = st.session_state.get("profile_meta") or {}

    default_gender_idx = 1 if cur_row.get("gender") == "여" else 0
    try:
        default_date = (
            date(int(cur_row["birth_year"]), int(cur_row["birth_month"]), int(cur_row["birth_day"]))
            if cur_row.get("birth_year") and cur_row.get("birth_month") and cur_row.get("birth_day")
            else date(1990, 5, 15)
        )
    except Exception:
        default_date = date(1990, 5, 15)

    default_hour = min(23, max(0, int(cur_meta.get("birth_hour", 12) or 0)))
    default_minute = min(59, max(0, int(cur_meta.get("birth_minute", 0) or 0)))

    with st.form("birth_form"):
        gender = st.radio("성별", ["남", "여"], index=default_gender_idx, horizontal=True)
        birth = st.date_input("생년월일 (양력)", default_date, date(1920, 1, 1), date(2030, 12, 31))
        h1, h2 = st.columns(2)
        hour = h1.number_input("출생 시 (0~23시)", 0, 23, default_hour)
        minute = h2.number_input("출생 분 (0~59분)", 0, 59, default_minute)
        yaja_birth = st.checkbox(
            "야자시 적용 (보정 후 23시대: 당일 일주 유지 + 다음날 자시 천간)",
            value=(cur_meta.get("jasi") == "yaja"),
            key="birth_yaja",
            help="기본값은 조자시(표준)입니다.",
        )
        st.caption("한국 출생 기준으로 태양시(−30분, 1954~1961년 동경 127.5° 표준시 기간은 0분)와 "
                   "역사적 서머타임(−60분)을 자동 보정해 만세력과 같게 계산합니다.")
        auto_email = auto_pw = auto_pw2 = auto_name = auto_phone = ""
        auto_age14 = auto_terms = auto_privacy = auto_m_email = auto_m_sms = False
        if is_current_member():
            st.caption("⭐ 가입 완료 회원: 등록한 명식은 회원 계정에 자동 저장되어 다시 로그인해도 불러올 수 있습니다.")
        else:
            st.markdown("---")
            st.markdown("#### ⭐ 무료 회원가입 (명식 등록과 함께 자동 가입)")
            st.info("아래 이메일·비밀번호를 입력하고 **개인정보 동의 등 필수 항목에 체크**하시면, "
                    "**명식 등록과 동시에 자동으로 무료 회원가입이 완료**되고 명식이 회원 계정에 저장됩니다. "
                    "회원가입은 0원이며 유료 구독(PLUS·PRO)과 별개입니다. "
                    "가입하지 않으려면 아래 칸을 비워 두세요. 비회원 명식은 계정에 저장되지 않습니다.")
            auto_email = st.text_input("무료 회원가입 이메일",
                                       placeholder="예: customer@example.com", key="birth_auto_email")
            auto_name = st.text_input("이름 (선택)", key="birth_auto_name")
            auto_phone = st.text_input("연락처 (선택, 휴대폰)", placeholder="010-0000-0000", key="birth_auto_phone")
            auto_pw = st.text_input("무료 회원가입 비밀번호 (6자 이상)", type="password", key="birth_auto_pw")
            auto_pw2 = st.text_input("비밀번호 확인", type="password", key="birth_auto_pw2")
            st.markdown("**개인정보 동의 체크** — 필수와 선택을 나눠 각각 체크해 주세요. 미리 체크되어 있지 않습니다.")
            auto_age14 = st.checkbox("(필수) 만 14세 이상입니다.", value=False, key="birth_auto_age14")
            auto_terms = st.checkbox("(필수) 이용약관에 동의합니다. 명식 등록 시 자동으로 무료 회원가입이 완료되며, "
                                     "PLUS·PRO는 별도 유료 구독임을 확인했습니다.", value=False, key="birth_auto_terms")
            auto_privacy = st.checkbox(
                "(필수) 개인정보 수집·이용에 동의합니다. 이메일·이름·연락처·생년월일시·명식 정보를 회원 식별, "
                "명식 저장, 오늘운세 개인화, 상담예약·전자책 혜택 제공에 사용합니다.",
                value=False, key="birth_auto_privacy")
            auto_m_email = st.checkbox("(선택) 마케팅 안내를 이메일로 받는 데 동의합니다.",
                                       value=False, key="birth_auto_marketing_email")
            auto_m_sms = st.checkbox("(선택) 마케팅 안내를 문자(휴대폰)로 받는 데 동의합니다.",
                                     value=False, key="birth_auto_marketing_sms")
            st.caption("마케팅 동의는 선택이며 동의하지 않아도 자동 회원가입·혜택에 불이익이 없고 언제든 철회할 수 있습니다. "
                       "동의 시각과 문안 버전이 함께 저장됩니다.")
        submitted = st.form_submit_button("사주 저장하고 오늘 운세 보기", type="primary", use_container_width=True)

    if submitted:
        _jasi_birth = "yaja" if yaja_birth else "joja"
        row, pillars = calculate_chart(birth, time(int(hour), int(minute)), jasi=_jasi_birth)
        row["gender"] = gender
        row["birth_hour"] = int(hour)
        row["birth_minute"] = int(minute)
        row["jasi"] = _jasi_birth
        dayun, forward = compute_dayun(row, birth.year, gender, birth_hour=int(hour), birth_minute=int(minute))
        st.session_state.profile_pillars = pillars
        st.session_state.profile_row = row
        st.session_state.profile_meta = {
            "dayun": dayun,
            "forward": forward,
            "birth_year": birth.year,
            "birth_hour": int(hour),
            "birth_minute": int(minute),
            "jasi": _jasi_birth,
            "time_correction": row.get("time_correction"),
        }
        st.session_state.chat = []
        _save_saju_persistence()
        if is_current_member():
            save_member_profile()
            go("daily")
        elif any([(auto_email or "").strip(), auto_pw, auto_pw2, auto_age14, auto_terms,
                  auto_privacy, auto_m_email, auto_m_sms]):
            # 명식 등록과 함께 자동 무료 회원가입: 필수 동의 없이는 가입하지 않는다.
            if (auto_pw or "") != (auto_pw2 or ""):
                st.error("비밀번호와 비밀번호 확인이 서로 다릅니다. 명식은 이 화면에 보관됐으니, 고쳐서 다시 등록해 주세요.")
            else:
                ok, msg = register_member(auto_email, auto_pw, auto_name, auto_phone, auto_privacy,
                                          terms_consent=auto_terms, age14_confirmed=auto_age14,
                                          marketing_email_consent=auto_m_email,
                                          marketing_sms_consent=auto_m_sms)
                if ok:
                    save_member_profile()
                    st.toast("⭐ 명식 등록과 함께 자동으로 무료 회원가입이 완료됐습니다. 명식이 회원 계정에 저장됐습니다.")
                    go("daily")
                else:
                    st.error(msg + " 명식은 이 화면에 보관됐습니다. 필수 동의 체크와 입력 내용을 확인해 다시 등록해 주세요.")
        else:
            go("daily")


def page_result():
    nav_bar()
    row = st.session_state.profile_row
    meta = st.session_state.profile_meta or {}
    pillars = st.session_state.profile_pillars

    if not pillars or not isinstance(row, dict) or not row.get("day_stem"):
        st.warning("사주를 먼저 등록해주세요.")
        if st.button("+ 사주 등록하기", type="primary", use_container_width=True):
            go("birth")
        return

    result_banner = (
        f"<div class='profile-banner'><div style='color:#e6c17a; font-size:12px;'>사주 원국 명식</div>"
        f"<div class='profile-pillars'>{pillars}</div>"
        f"<p style='margin:6px 0 0; color:#b5bfd3; font-size:12.5px;'>{analyze_saju(row)}</p></div>"
    )
    st.markdown(result_banner, unsafe_allow_html=True)
    _render_time_correction_badge(row, meta, meta.get("has_hour", True))

    render_myeongshik_simple(row)
    render_dayun_simple(meta.get("dayun", []), meta.get("forward", True), show_detail=False)
    _render_seun_card("📅 세운 (연도별 흐름)")

    st.markdown("### 📜 전통 간명지(看命紙) 리포트")
    st.markdown(
        "<div style='color:#dbe4f5; font-size:15.5px; line-height:1.7; margin-bottom:10px;'>"
        "전통 간명지(看命紙) 리포트 · <b style='color:#f7dc9c;'>무료</b> "
        "(사주를 등록한 상태라면 바로 받아볼 수 있고, AI 상담 이용 횟수도 차감되지 않습니다)<br/>"
        "더 길고 깊은 풀이는 1:1 상담 예약(10분 12,000원~)이나 2027년 신년 총운 PDF(20,000원)로 이어집니다.</div>",
        unsafe_allow_html=True,
    )

    if st.button("간명지 받기 (무료)", type="primary", use_container_width=True):
        with st.spinner("붓을 들어 간명지를 작성하고 있습니다..."):
            saju_context = f"사주팔자: {pillars}, 일간: {row.get('day_stem', '')}, 월지: {row.get('month_branch', '')}"
            result_text, is_fallback = chat_like_human("사주 종합 분석", saju_context, mode="report", row=row)
            ganmyeongji_html = result_text if is_fallback else format_to_ganmyeongji(result_text)
            st.session_state.ai_result = ganmyeongji_html

    if st.session_state.get("ai_result"):
        full_html = (
            f"<div class='ganmyeongji-card'><div class='ganmyeongji-title'>看命紙 (간명지)</div>"
            f"{st.session_state.ai_result}"
            f"<div class='ganmyeongji-footer'>나운명리 연구소 · 당신의 빛나는 내일을 응원합니다</div></div>"
        )
        st.markdown(full_html, unsafe_allow_html=True)

    st.divider()
    if st.button("💬 이 사주로 고민 상담하기", type="primary", use_container_width=True):
        go("chat")


def page_timeline():
    nav_bar()
    st.markdown("### 🌊 대운 기록 타임라인")
    row = st.session_state.profile_row
    meta = st.session_state.profile_meta or {}
    pillars = st.session_state.profile_pillars

    if not pillars or not isinstance(row, dict) or not row.get("day_stem"):
        st.info("사주명식을 먼저 입력하시면 대운 기록 타임라인 결과가 표시됩니다.")
        if st.button("+ 사주 등록하기", type="primary", use_container_width=True):
            go("birth")
        return

    dayun = meta.get("dayun", [])
    forward = meta.get("forward", True)

    if not dayun and row.get("birth_year"):
        dayun, forward = compute_dayun(
            row,
            int(row["birth_year"]),
            row.get("gender", "남"),
            birth_hour=int(meta.get("birth_hour", 12) or 12),
            birth_minute=int(meta.get("birth_minute", 0) or 0),
        )
        meta["dayun"] = dayun
        meta["forward"] = forward
        st.session_state.profile_meta = meta
        _save_saju_persistence()

    st.markdown(
        f"<div class='profile-banner'>"
        f"<div style='color:#e6c17a; font-size:12px;'>등록된 사주명식 대운 분석</div>"
        f"<div class='profile-pillars'>{pillars}</div>"
        f"<div style='color:#b5bfd3; font-size:12.5px;'>대운 진행 방향: <b>{'순행(順行)' if forward else '역행(逆行)'}</b> · {analyze_saju(row)}</div>"
        f"</div>",
        unsafe_allow_html=True,
    )

    render_dayun_simple(dayun, forward, show_detail=True)
    _render_seun_card(
        "📅 주요 세운(歲運) 연계 흐름",
        "현재 10년 대운의 기운 위에 매년 세운이 더해지며 구체적인 사건과 기회가 형성됩니다.",
    )


def page_chat():
    nav_bar()
    st.markdown("### 💬 나운명리 사주 AI 상담")
    row = st.session_state.profile_row
    pillars = st.session_state.profile_pillars

    if not pillars or not isinstance(row, dict) or not row.get("day_stem"):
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

    if tier != "PRO" and usage >= limit:
        st.session_state.redirect_reason = f"오늘 {tier} 플랜의 상담 한도({limit}회)를 모두 사용하셨습니다. 구독 플랜을 확인해 주세요."
        go("premium")

    rem_display = "무제한" if tier == "PRO" else f"{max(0, limit - usage)}회 (사용 {usage}/{limit}회 · {tier})"
    st.caption(f"등록 사주: {pillars} · 오늘 남은 채팅 {rem_display}")

    fort = get_daily_fortune(row["day_stem"], row=row)
    st.info(f"오늘 · **{fort['theme']}** — {fort['desc']}")

    if not st.session_state.chat:
        st.session_state.chat = [
            {
                "role": "assistant",
                "text": f"안녕하세요! 사주 **{pillars}**를 가진 당신의 이야기를 들려주는 상담가입니다.\n\n오늘은 **{fort['theme']}**의 기운이 흐르는 날이네요. 어떤 고민이 있으신가요? 편하게 말씀해 주세요.",
            }
        ]

    if st.session_state.get("last_qa"):
        _lq, _la = st.session_state["last_qa"]
        st.markdown(
            "<div class='saju-card'><div class='saju-title'><span>✨ 방금 질문의 답</span></div>"
            f"<div style='color:#f7dc9c;font-size:13px;margin-bottom:8px;'>Q. {_lq}</div>"
            f"<div style='color:#f3efe6;font-size:15px;line-height:1.9;word-break:keep-all;'>{format_answer_html(_la)}</div></div>",
            unsafe_allow_html=True,
        )

    if st.session_state.get("last_qa"):
        _lq3, _la3 = st.session_state["last_qa"]
        _fb_key = hashlib.sha256((_lq3 + "|" + _la3).encode("utf-8")).hexdigest()[:16]
        _fb_done = st.session_state.get("feedback_done_key") == _fb_key
        _scols = st.columns(3)
        if _scols[0].button("😊 도움이 됐어요", key="sat_yes", use_container_width=True, disabled=_fb_done):
            log_answer_feedback("도움됨", _lq3, pillars)
            st.session_state["feedback_done_key"] = _fb_key
            st.success("다행입니다. 다른 궁금증도 편하게 물어보세요.")
        if _scols[1].button("😕 답이 아쉬워요", key="sat_no", use_container_width=True, disabled=_fb_done):
            log_answer_feedback("아쉬움", _lq3, pillars)
            st.session_state["feedback_done_key"] = _fb_key
            st.session_state["show_consult_guide"] = True
            st.info("아쉬우셨군요. 이런 질문은 명식 전체와 상황을 함께 봐야 정확합니다.")
        if _scols[2].button("🔍 더 깊이 알고 싶어요", key="sat_deep", use_container_width=True, disabled=_fb_done):
            log_answer_feedback("더깊이", _lq3, pillars)
            st.session_state["feedback_done_key"] = _fb_key
            st.session_state["show_consult_guide"] = True
        if st.session_state.get("show_consult_guide"):
            st.markdown(
                "<div class='saju-card'><div class='saju-title'><span>📞 선생님 1:1 상담</span></div>"
                "<div style='color:#f3efe6;font-size:15px;line-height:1.9;'>"
                "AI 답으로 부족하시면, 선생님이 명식 전체와 대운·세운을 놓고 직접 봐드립니다.<br>"
                "10분 12,000원 · 30분 30,000원 · 60분 50,000원 · 총운 PDF 20,000원<br>"
                "<a href='?tab=reserve' target='_self' style='color:#f7dc9c;font-weight:800;'>상담 예약하기 →</a>"
                "</div></div>",
                unsafe_allow_html=True,
            )

    # 상담 답변 행간·문단 간격 (가독성)
    st.markdown(
        "<style>"
        "[data-testid='stChatMessage'] p{line-height:1.95 !important;margin:0 0 14px !important;"
        "font-size:15.5px !important;word-break:keep-all;}"
        "[data-testid='stChatMessage']{padding-top:14px !important;padding-bottom:6px !important;}"
        "</style>",
        unsafe_allow_html=True,
    )
    _chat_msgs = list(st.session_state.chat)
    # '방금 질문의 답' 카드와 같은 마지막 문답은 아래 기록에서 중복 표시하지 않는다
    if st.session_state.get("last_qa") and len(_chat_msgs) >= 2:
        _lq2, _la2 = st.session_state["last_qa"]
        if _chat_msgs[-1].get("text") == _la2 and _chat_msgs[-2].get("text") == _lq2:
            _chat_msgs = _chat_msgs[:-2]
    for msg in _chat_msgs:
        with st.chat_message(msg["role"]):
            if msg["role"] == "assistant":
                st.markdown(
                    f"<div style='color:#f3efe6;font-size:15.5px;line-height:1.95;'>{format_answer_html(msg['text'])}</div>",
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(msg["text"])

    fcols = st.columns(2)
    for i, q_preset in enumerate(["결혼 시기", "재물·투자", "이직·승진", "올해 건강"]):
        if fcols[i % 2].button(q_preset, key=f"cq_{i}", use_container_width=True):
            st.session_state["_chat_q"] = q_preset

    q = st.session_state.pop("_chat_q", None) or st.chat_input("예: 요즘 너무 힘든데, 제 사주에 희망이 있을까요?")
    if q:
        if not check_user(email, "use"):
            st.session_state.redirect_reason = "상담 이용 한도를 모두 사용하여 플랜 페이지로 이동했습니다."
            go("premium")

        st.session_state.chat.append({"role": "user", "text": q})
        saju_context = f"사주팔자: {pillars}, 일간: {row.get('day_stem', '')}, 월지: {row.get('month_branch', '')}"
        with st.spinner("답변을 준비하고 있습니다..."):
            reply, _ = chat_like_human(q, saju_context, mode="chat", row=row)
        st.session_state.chat.append({"role": "assistant", "text": reply})
        st.session_state["last_qa"] = (q, reply)
        st.rerun()

    # AI 챗봇 대화 아래: 1:1 상담 예약·2027년 신년 총운 PDF 로 이어지는 버튼
    _render_upsell_cta("chat")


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
        f"{bank_account_box_html()}"
        f"<div style='font-size:15px; color:#fff6df; font-weight:700; line-height:1.6; text-align:center; margin-bottom:10px;'>"
        f"입금 후 <b>카카오톡 ‘{KAKAO_CHANNEL_ID}’</b> 또는 <b>문자 {RESERVATION_PHONE}</b>로 <b>입금자명·신청 내용</b>을 남겨 주세요."
        f"</div>"
        f"<div class='purchase-email-box'>📩 구매 의사 발송 메일: {PURCHASE_CONTACT_EMAIL}</div>"
        f"<div style='font-size:12px; color:#b5bfd3; line-height:1.55;'>"
        f"• 메일 제목에 <b>[{title}]</b> 구매 의사를 적어 <b>{PURCHASE_CONTACT_EMAIL}</b>으로 보내주시면 결제 및 이용 안내를 드립니다.<br/>"
        f"• 본문에 원하시는 플랜/전자책명과 회신받으실 연락처 또는 이메일을 함께 남겨주세요."
        f"</div></div>"
    )
    st.markdown(card_html, unsafe_allow_html=True)


def create_subscription_request(email, plan, name, phone, memo,
                                privacy_consent=False, terms_consent=False,
                                marketing_email_consent=False, marketing_sms_consent=False):
    """유료 구독 요청. 무료 회원가입과 별개이며, 필수 동의 없이는 접수하지 않는다.
    마케팅 동의는 선택이며 구독 요청과 묶지 않는다. 동의 시각·버전을 함께 저장한다."""
    if not privacy_consent or not terms_consent:
        return False, "유료 구독 요청에는 개인정보 수집·이용 동의와 구독 약관 동의가 필요합니다."
    now = _now_kst().strftime("%Y-%m-%d %H:%M:%S")
    conn = _get_conn(); c = conn.cursor()
    c.execute(
        """INSERT INTO subscription_requests
           (email, plan, name, phone, memo, status, created_at,
            privacy_consent_at, privacy_consent_version,
            terms_consent_at, terms_consent_version,
            marketing_email_consent, marketing_sms_consent, marketing_consent_version)
           VALUES (?,?,?,?,?,'대기',?,?,?,?,?,?,?,?)""",
        ((email or "").strip().lower(), plan, name, phone, memo, now,
         now, SUBSCRIPTION_CONSENT_VERSION, now, SUBSCRIPTION_CONSENT_VERSION,
         1 if marketing_email_consent else 0, 1 if marketing_sms_consent else 0,
         SUBSCRIPTION_CONSENT_VERSION))
    conn.commit(); conn.close()
    # 마케팅 채널 동의는 회원 레코드에도 반영해 철회·대상 관리가 한 곳에서 되게 한다.
    if marketing_email_consent or marketing_sms_consent:
        rec = get_user_record(email)
        update_marketing_consent(
            email_consent=bool(marketing_email_consent or rec.get("marketing_email_consent")),
            sms_consent=bool(marketing_sms_consent or rec.get("marketing_sms_consent")))
    log_conversion("구독 신청", plan)
    return True, "유료 구독 요청이 접수됐습니다. 결제·입금 확인 후 관리자 승인으로 적용되며, 요청만으로 자동 결제·자동 갱신되지 않습니다."


def list_subscription_requests():
    conn = _get_conn(); c = conn.cursor()
    try:
        c.execute("SELECT * FROM subscription_requests ORDER BY id DESC LIMIT 50")
        rows = [dict(r) for r in c.fetchall()]
    except Exception:
        rows = []
    conn.close(); return rows

def approve_subscription_request(req_id, email, plan):
    set_user_subscription(email, plan)
    conn = _get_conn(); c = conn.cursor()
    c.execute("UPDATE subscription_requests SET status='승인' WHERE id=?", (req_id,))
    conn.commit(); conn.close()



def render_free_member_signup_form(prefix="reg", show_heading=True):
    """무료 회원가입란(공통). 필수·선택 동의를 분리해 각각 체크받는다."""
    if show_heading:
        st.markdown("#### ⭐ 무료 회원가입 (0원)")
    st.caption("무료 회원가입은 유료 구독(PLUS·PRO)과 별개입니다. 가입하면 명식 저장·개인화 오늘운세·"
               "상담예약 10% 할인/우선·전자책 회원 맛보기 혜택이 적용됩니다.")
    with st.form(f"{prefix}_member_register_form"):
        reg_email = st.text_input("이메일 *", value=st.session_state.get("email", ""),
                                  placeholder="예: customer@example.com", key=f"{prefix}_email")
        reg_name = st.text_input("이름 (선택)", placeholder="혜택 안내와 예약 확인에 사용합니다", key=f"{prefix}_name")
        reg_phone = st.text_input("연락처 (선택, 휴대폰)", placeholder="010-0000-0000", key=f"{prefix}_phone")
        reg_pw = st.text_input("비밀번호 * (6자 이상)", type="password", key=f"{prefix}_pw")
        reg_pw2 = st.text_input("비밀번호 확인 *", type="password", key=f"{prefix}_pw2")
        st.markdown("**개인정보 동의 확인** — 필수와 선택을 나눠 각각 체크해 주세요. 미리 체크되어 있지 않습니다.")
        age14_ok = st.checkbox("(필수) 만 14세 이상입니다.", value=False, key=f"{prefix}_age14")
        terms_ok = st.checkbox("(필수) 이용약관에 동의합니다. 회원가입은 무료이며 PLUS·PRO는 별도 유료 구독임을 확인했습니다.",
                               value=False, key=f"{prefix}_terms")
        privacy_ok = st.checkbox(
            "(필수) 개인정보 수집·이용에 동의합니다. 이메일·이름·연락처·명식 정보를 회원 식별, 명식 저장, "
            "오늘운세 개인화, 상담예약·전자책 혜택 제공에 사용합니다.",
            value=False, key=f"{prefix}_privacy")
        marketing_email_ok = st.checkbox(
            "(선택) 상담·전자책·이벤트 등 마케팅 안내를 이메일로 받는 데 동의합니다.",
            value=False, key=f"{prefix}_marketing_email")
        marketing_sms_ok = st.checkbox(
            "(선택) 상담·전자책·이벤트 등 마케팅 안내를 문자(휴대폰)로 받는 데 동의합니다.",
            value=False, key=f"{prefix}_marketing_sms")
        st.caption("필수 동의를 하지 않으면 회원가입은 완료되지 않지만 비회원으로 이용할 수 있습니다. "
                   "마케팅 동의는 채널별 선택이며, 동의하지 않아도 가입·혜택에 불이익이 없고 가입 후 언제든 철회할 수 있습니다. "
                   "이름·연락처는 선택 입력이며 입력하지 않으면 수집하지 않습니다. 동의 시각과 문안 버전이 함께 저장됩니다.")
        reg_submit = st.form_submit_button("동의하고 무료 회원가입 완료", type="primary", use_container_width=True)
    with st.expander("이용약관·개인정보·마케팅 동의 상세 안내"):
        st.markdown(TERMS_NOTICE_MD)
        st.markdown(PRIVACY_NOTICE_MD)
        st.markdown(MARKETING_NOTICE_MD)
        st.caption(f"동의 문안 버전: {MEMBER_CONSENT_VERSION}")
    if reg_submit:
        if (reg_pw or "") != (reg_pw2 or ""):
            st.error("비밀번호와 비밀번호 확인이 서로 다릅니다.")
            return False
        ok, msg = register_member(reg_email, reg_pw, reg_name, reg_phone, privacy_ok,
                                  terms_consent=terms_ok, age14_confirmed=age14_ok,
                                  marketing_email_consent=marketing_email_ok,
                                  marketing_sms_consent=marketing_sms_ok)
        if ok:
            st.success(msg)
            st.rerun()
        else:
            st.error(msg)
    return False


def page_member():
    nav_bar()
    st.markdown("### ⭐ 나운명리 회원")
    st.markdown(
        "<div class='saju-card'><div class='saju-title'><span>회원 기준과 혜택</span>"
        "<span class='nawoon-badge'>무료 가입</span></div>"
        "<div style='color:#dbe4f5;font-size:14px;line-height:1.8;'>"
        "<b>회원 기준:</b> 이메일·비밀번호 등록과 개인정보 수집·이용 <b>필수 동의</b>를 모두 마친 "
        "<b>가입 완료 계정</b>만 회원입니다. 단순 방문, 이메일 조회, 상담 예약, 전자책·총운 PDF 주문만으로는 회원이 되지 않습니다.<br><br>"
        "<b>회원 혜택</b><br>"
        "① <b>명식 저장</b> — 계정에 저장해 다시 로그인해도 이어보기<br>"
        "② <b>오늘운세 개인화</b> — 저장 명식·일간 기준 바이오리듬과 생활 지침<br>"
        "③ <b>상담예약 할인·우선</b> — 상담료 10% 할인과 회원 우선 확인 표시<br>"
        "④ <b>전자책 회원 맛보기</b> — 미구매 전자책을 회원 한도(최대 10쪽·분량 적은 책은 전권)까지 열람<br><br>"
        "PLUS·PRO 구독은 회원가입과 별개인 유료 플랜입니다."
        "</div></div>", unsafe_allow_html=True)

    if is_current_member():
        rec = get_user_record(st.session_state.get("email", ""))
        st.success(f"⭐ 가입 완료 회원으로 로그인 중입니다. ({st.session_state.get('email','')})")
        st.write(
            f"무료 회원가입 완료: {rec.get('joined_at') or '-'} · 약관 동의: {rec.get('terms_consent_at') or '-'} · "
            f"개인정보 필수 동의: {rec.get('privacy_consent_at') or '-'} · "
            f"마케팅 이메일: {'동의함' if rec.get('marketing_email_consent') else '동의 안 함'} · "
            f"마케팅 문자: {'동의함' if rec.get('marketing_sms_consent') else '동의 안 함'} "
            f"(동의 문안 {MEMBER_CONSENT_VERSION})"
        )
        c1, c2 = st.columns(2)
        if c1.button("내 명식 계정에 저장", type="primary", use_container_width=True, key="member_save_profile"):
            if save_member_profile():
                st.success("현재 명식을 회원 계정에 저장했습니다.")
            else:
                st.warning("먼저 사주 명식을 등록해 주세요.")
        if c2.button("저장 명식 불러오기", use_container_width=True, key="member_load_profile"):
            if load_member_profile():
                st.success("저장된 명식을 불러왔습니다.")
                go("daily")
            else:
                st.warning("계정에 저장된 명식이 아직 없습니다.")
        b1, b2, b3 = st.columns(3)
        if b1.button("☀ 개인화 오늘운세", use_container_width=True, key="member_daily"):
            go("daily" if st.session_state.profile_pillars else "birth")
        if b2.button("📞 회원 상담예약", use_container_width=True, key="member_reserve"):
            go("reserve")
        if b3.button("📖 전자책 맛보기", use_container_width=True, key="member_ebook"):
            go("ebook")

        st.divider()
        st.markdown("#### 📣 마케팅 수신 동의 관리")
        st.caption("마케팅 안내는 아래에 동의한 회원에게만 활용합니다. 동의하지 않거나 철회해도 회원 혜택에는 불이익이 없습니다.")
        marketing_email_now = st.checkbox(
            "(선택) 상담·전자책·이벤트 등 마케팅 안내를 이메일로 받는 데 동의합니다.",
            value=bool(rec.get("marketing_email_consent")), key="member_marketing_email_toggle")
        marketing_sms_now = st.checkbox(
            "(선택) 상담·전자책·이벤트 등 마케팅 안내를 문자(휴대폰)로 받는 데 동의합니다.",
            value=bool(rec.get("marketing_sms_consent")), key="member_marketing_sms_toggle")
        if st.button("마케팅 동의 상태 저장", type="primary", use_container_width=True, key="member_marketing_save"):
            ok, msg = update_marketing_consent(email_consent=marketing_email_now, sms_consent=marketing_sms_now)
            (st.success if ok else st.error)(msg)
            if ok:
                st.rerun()
        with st.expander("이용약관·개인정보·마케팅 동의 안내"):
            st.markdown(TERMS_NOTICE_MD)
            st.markdown(PRIVACY_NOTICE_MD)
            st.markdown(MARKETING_NOTICE_MD)
            st.caption(f"동의 문안 버전: {MEMBER_CONSENT_VERSION} · 열람·정정·삭제·탈퇴 요청: {PURCHASE_CONTACT_EMAIL}")
        if st.button("회원 로그아웃", use_container_width=True, key="member_logout"):
            mark_user_unlocked(st.session_state.get("email", ""), False)
            st.session_state["_logged_out"] = True
            st.session_state.email = ""
            st.session_state.is_admin = False
            st.session_state.profile_pillars = ""
            st.session_state.profile_row = {}
            st.session_state.profile_meta = {}
            st.rerun()
        return

    render_free_member_signup_form(prefix="reg")

    st.divider()
    st.markdown("#### 🔐 회원 로그인")
    with st.form("member_login_form"):
        login_email = st.text_input("가입 이메일", value=st.session_state.get("email", ""), key="member_login_email")
        login_pw = st.text_input("비밀번호", type="password", key="member_login_pw")
        login_submit = st.form_submit_button("회원 로그인하고 혜택 적용", type="primary", use_container_width=True)
    if login_submit:
        ok, msg = login_member(login_email, login_pw)
        if ok:
            st.success(msg)
            st.rerun()
        else:
            st.error(msg)



def page_premium():
    nav_bar()

    if st.session_state.get("redirect_reason"):
        st.warning(st.session_state.redirect_reason)
        st.session_state.redirect_reason = None

    st.markdown(
        "<div class='saju-card'><div class='saju-title'><span>무료 회원가입 ≠ 유료 구독</span>"
        "<span class='nawoon-badge'>구분 안내</span></div>"
        "<div style='color:#dbe4f5;font-size:14px;line-height:1.8;'>"
        "<b>① 무료 회원가입</b> — 0원. 명식 저장·개인화 오늘운세·상담 10% 할인/우선·전자책 회원 맛보기.<br>"
        "<b>② 유료 구독 PLUS·PRO</b> — 회원가입과 별개로 신청·결제하는 유료 플랜입니다. "
        "구독 요청만으로 자동 결제·자동 갱신되지 않으며, 결제·입금 확인 후 적용됩니다.<br>"
        "개인정보 필수 동의와 마케팅 선택 동의는 각각 따로 받으며, 마케팅에 동의하지 않아도 가입·구독에 불이익이 없습니다."
        "</div></div>", unsafe_allow_html=True)
    if is_current_member():
        st.success("⭐ 무료 가입 완료 회원 혜택이 적용 중입니다. 명식 저장·개인화 오늘운세·상담 10% 할인/우선·전자책 회원 맛보기")
        if st.button("⭐ 회원 혜택·마케팅 동의 관리", use_container_width=True, key="premium_member_manage"):
            go("member")
    else:
        st.info("아래 무료 회원가입란에서 먼저 가입해 주세요. 가입 완료 후 로그인한 회원만 아래 유료 구독을 요청할 수 있습니다.")
        render_free_member_signup_form(prefix="premium_reg")
        if st.button("이미 회원이에요 · 회원 로그인", use_container_width=True, key="premium_member_join"):
            go("member")
    st.markdown("#### ✉️ 구독 회원 인증 · 잠금 해제 / 구독 해지")
    with st.form("email_account_form"):
        user_email_in = st.text_input(
            "구독 등록된 이메일 주소",
            value=st.session_state.get("email", ""),
            placeholder="예: customer@example.com",
        )
        submitted_email = st.form_submit_button("이메일 계정 불러오기", use_container_width=True)

    if submitted_email:
        norm_e = (user_email_in or "").strip().lower()
        st.session_state.email = norm_e
        check_admin(norm_e)
        st.rerun()

    email = st.session_state.get("email", "")
    rec = get_user_record(email)
    unlocked = is_user_unlocked(email)
    usage = rec["usage_count"]
    limit = rec["chat_limit"]
    _is_admin_now = bool(email and email.strip().lower() in get_admin_emails())
    plan_label = "PRO" if _is_admin_now else rec["plan_tier"]
    _status_title, _status_next = _subscription_status(email)
    st.markdown(
        f"<div class='saju-card'><div class='saju-title'><span>현재 상태: {_status_title}</span>"
        f"<span class='nawoon-badge'>{plan_label}</span></div>"
        f"<div style='color:#dbe4f5;font-size:14px;line-height:1.8;'>{_status_next}</div></div>",
        unsafe_allow_html=True)

    if email:
        if rec["has_password"]:
            if unlocked:
                st.success(f"🔓 인증 완료된 계정입니다. ({email} · 상태: {_status_title})")
            else:
                st.warning("🔒 비밀번호 보호가 설정된 계정입니다. 등록된 비밀번호를 입력해 구독/전자책 잠금을 해제하세요.")
        else:
            st.info("💡 아직 고객 비밀번호가 설정되지 않았습니다. 아래에서 비밀번호를 등록하시면 구독 잠금 해제 및 구독 해지 시 본인 확인에 사용됩니다.")

        pw_col1, pw_col2 = st.columns([2, 1])
        cust_pw_in = pw_col1.text_input(
            "고객 비밀번호 입력",
            type="password",
            placeholder="비밀번호 입력 (4자 이상 권장)",
            key="premium_cust_pw",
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


    st.markdown("#### 📩 유료 구독 요청하기")
    st.caption("무료 회원가입을 완료하고 로그인한 회원만 유료 구독을 요청할 수 있습니다. "
               "요청 접수만으로 결제되거나 자동 갱신되지 않으며, 결제·입금 확인 후 관리자 승인으로 적용됩니다.")
    with st.form("subscription_request_form"):
        req_email = st.text_input("회원 이메일 (가입 이메일과 같아야 합니다)", value=st.session_state.get("email", ""), key="req_email")
        req_plan = st.selectbox("신청 플랜", ["PLUS · 월 9,900원", "PRO · 연 79,000원", "전자책 1,000원", "개운법 전자책 5,000원"], key="req_plan")
        req_name = st.text_input("이름 (선택)", key="req_name")
        req_phone = st.text_input("연락처 (선택, 입금 확인 안내용)", key="req_phone")
        req_memo = st.text_area("메모 (입금자명 등)", key="req_memo")
        st.markdown("**동의 확인** — 필수와 선택을 나눠 각각 체크해 주세요. 미리 체크되어 있지 않습니다.")
        req_terms_ok = st.checkbox(
            "(필수) 유료 구독 약관에 동의합니다. 가격·기간, 자동 갱신 없음, 결제·입금 확인 후 적용, "
            "이용 시작 전 환불 문의 절차를 확인했습니다.", value=False, key="req_terms")
        req_privacy_ok = st.checkbox(
            "(필수) 개인정보 수집·이용에 동의합니다. 이메일·이름·연락처·신청 기록을 구독 신청 확인, "
            "결제·입금 확인, 플랜 적용과 문의 응대에 사용합니다.", value=False, key="req_privacy")
        req_marketing_email_ok = st.checkbox(
            "(선택) 마케팅 안내를 이메일로 받는 데 동의합니다.", value=False, key="req_marketing_email")
        req_marketing_sms_ok = st.checkbox(
            "(선택) 마케팅 안내를 문자(휴대폰)로 받는 데 동의합니다.", value=False, key="req_marketing_sms")
        st.caption("마케팅 동의는 선택이며 동의하지 않아도 구독 요청에 불이익이 없습니다. 동의 시각과 문안 버전이 함께 저장됩니다.")
        req_submit = st.form_submit_button("유료 구독 요청 보내기", type="primary", use_container_width=True)
    with st.expander("유료 구독·개인정보·마케팅 동의 상세 안내"):
        st.markdown(TERMS_NOTICE_MD); st.markdown(PRIVACY_NOTICE_MD); st.markdown(MARKETING_NOTICE_MD)
        st.caption(f"동의 문안 버전: {SUBSCRIPTION_CONSENT_VERSION}")
    if req_submit:
        norm_req_email = (req_email or "").strip().lower()
        if "@" not in norm_req_email:
            st.error("올바른 이메일을 입력해 주세요.")
        elif not is_current_member(norm_req_email):
            st.error("먼저 무료 회원가입을 완료하고 같은 이메일로 회원 로그인한 뒤 유료 구독을 요청해 주세요.")
            if st.button("⭐ 무료 회원가입 / 회원 로그인으로 이동", key="req_go_member"):
                go("member")
        else:
            plan_code = "PLUS" if req_plan.startswith("PLUS") else ("PRO" if req_plan.startswith("PRO") else req_plan)
            ok, msg = create_subscription_request(
                norm_req_email, plan_code, req_name, req_phone, req_memo,
                privacy_consent=req_privacy_ok, terms_consent=req_terms_ok,
                marketing_email_consent=req_marketing_email_ok,
                marketing_sms_consent=req_marketing_sms_ok)
            if not ok:
                st.error(msg)
            else:
                subject = f"[나운명리 유료 구독 요청] {req_plan} - {norm_req_email}"
                body = f"플랜: {req_plan}\n이메일: {norm_req_email}\n이름: {req_name}\n연락처: {req_phone}\n메모: {req_memo}"
                from urllib.parse import quote as _q
                st.success("✅ " + msg)
                st.markdown(f"[📧 요청 메일도 보내기](mailto:{PURCHASE_CONTACT_EMAIL}?subject={_q(subject)}&body={_q(body)})")


    st.markdown("#### 💳 자동 결제 (토스페이먼츠)")
    st.caption("결제 완료 후 플랜이 자동 전환되고 전자책 열람이 열립니다.")
    pay_plan = st.selectbox("결제 상품", ["PLUS · 월 9,900원", "PRO · 연 79,000원", "전자책 1,000원", "개운법 전자책 5,000원"], key="pay_plan")
    pay_terms_ok = st.checkbox("(필수) 유료 구독·구매 약관에 동의합니다. 가격·기간과 자동 갱신 없음을 확인했습니다.",
                               value=False, key="pay_terms")
    pay_privacy_ok = st.checkbox("(필수) 결제·플랜 적용을 위한 개인정보 수집·이용에 동의합니다.",
                                 value=False, key="pay_privacy")
    pay_email = (st.session_state.get("email", "") or "").strip().lower()
    amount_map = {"PLUS · 월 9,900원": 9900, "PRO · 연 79,000원": 79000, "전자책 1,000원": 1000, "개운법 전자책 5,000원": 5000}
    import streamlit.components.v1 as components
    toss_client_key = os.environ.get("TOSS_CLIENT_KEY", "")
    amount = amount_map[pay_plan]
    order_id = "nawoon-" + _now_kst().strftime("%Y%m%d%H%M%S")
    if not is_current_member(pay_email):
        st.warning("자동 결제는 무료 회원가입을 완료하고 로그인한 회원만 이용할 수 있습니다. 먼저 회원가입/로그인해 주세요.")
    elif not (pay_terms_ok and pay_privacy_ok):
        st.warning("결제 전 필수 동의(약관·개인정보)에 각각 체크해 주세요. 마케팅 동의는 결제에 필요하지 않습니다.")
    elif toss_client_key and "@" in (pay_email or ""):
        components.html(f"""
        <script src="https://js.tosspayments.com/v1/payment"></script>
        <button id="pay" style="width:100%;padding:14px;background:#3182f6;color:white;border:0;border-radius:8px;font-size:16px;">토스페이먼츠로 결제하기</button>
        <script>
        const tossPayments = TossPayments("{toss_client_key}");
        document.getElementById("pay").onclick = async () => {{
          await tossPayments.requestPayment("카드", {{
            method: "CARD",
            amount: {amount},
            orderId: "{order_id}",
            orderName: "{pay_plan}",
            successUrl: window.location.origin + "/?payment=success&plan={pay_plan}&email={pay_email}",
            failUrl: window.location.origin + "/?payment=fail",
            customerEmail: "{pay_email}"
          }});
        }};
        </script>
        """, height=70)
    else:
        # 온라인 카드 결제가 준비되지 않은 상태: 개발자 문구 대신 카톡·문자 안내로 대체
        st.markdown(
            payment_guide_html(
                "💳 결제 안내",
                note=f"{pay_plan} · {amount:,}원",
                body=("온라인 카드 결제를 준비하고 있으며, 지금은 <b>구매·입금 계좌 보기</b>를 눌러 "
                      "확인하신 계좌로 입금해 주시면 확인 후 플랜을 적용해 드립니다."),
            ),
            unsafe_allow_html=True,
        )
        render_account_expander()
    # success callback handling
    try:
        qp = st.query_params
        if qp.get("payment") == "success":
            _plan = qp.get("plan", "")
            _email = qp.get("email", "")
            if _email and _plan.startswith("PLUS"):
                set_user_subscription(_email, "PLUS"); st.success("결제 완료, PLUS 플랜으로 전환됐습니다.")
            elif _email and _plan.startswith("PRO"):
                set_user_subscription(_email, "PRO"); st.success("결제 완료, PRO 플랜으로 전환됐습니다.")
            elif _email:
                st.success("결제 완료, 전자책 열람이 열렸습니다.")
    except Exception:
        pass

    st.markdown(f"### 🧭 플랜·구독 <span class='nawoon-badge'>{plan_label}</span>", unsafe_allow_html=True)

    limit_display = "무제한" if plan_label == "PRO" else f"{limit}"
    st.markdown(
        f"<div class='profile-banner'><div style='color: #f7dc9c; font-size: 1.1rem; font-weight: 700; margin-bottom: 6px;'>오늘 사용량 ({plan_label})</div>"
        f"<div style='color: #b5bfd3; font-size: 0.95rem;'>채팅 {usage}/{limit_display} · 보유 전자책 {len(rec['purchased_ebooks'])}권</div></div>",
        unsafe_allow_html=True,
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("<div class='plan-card'><div class='plan-title'>무료 회원<br/>FREE · 0원</div><div class='plan-desc'>회원가입 무료<br/>데일리 운세<br/>채팅 3회/일<br/>전자책 미리보기</div></div>", unsafe_allow_html=True)
        if st.button("이용 중" if plan_label == "FREE" else "FREE 전환", use_container_width=True, key="btn_free", disabled=(plan_label == "FREE")):
            if rec["has_password"] and not unlocked:
                st.warning("비밀번호 잠금 해제 후 또는 아래 [구독 해지하기]에서 비밀번호를 입력해 해지해 주세요.")
            else:
                set_user_subscription(email, "FREE")
                st.success("✅ FREE 등급으로 전환(구독 해지)되었습니다.")
                st.rerun()
    with c2:
        st.markdown("<div class='plan-card'><div class='plan-title'>유료 구독<br/>PLUS · 월 9,900원</div><div class='plan-desc'>데일리 운세<br/>채팅 30회/일<br/>심층 명식 분석</div></div>", unsafe_allow_html=True)
        if st.button("PLUS 유료 구독 요청", use_container_width=True, type="primary", key="btn_plus"):
            st.session_state.selected_plan_notice = {
                "type": "유료 구독 플랜",
                "title": "PLUS 플랜",
                "price": "월 9,900원",
                "desc": "위 '유료 구독 요청하기'에서 필수 동의를 확인하고 요청해 주세요. 요청만으로 결제·자동 갱신되지 않으며 결제·입금 확인 후 적용됩니다.",
            }
            st.rerun()
    with c3:
        st.markdown("<div class='plan-card'><div class='plan-title'>유료 구독<br/>PRO · 연 79,000원</div><div class='plan-desc'>채팅 무제한<br/>전자책 전권 열람<br/>우선 업데이트</div></div>", unsafe_allow_html=True)
        if st.button("PRO 유료 구독 요청", use_container_width=True, type="primary", key="btn_pro"):
            st.session_state.selected_plan_notice = {
                "type": "유료 구독 플랜",
                "title": "PRO 플랜",
                "price": "연 79,000원",
                "desc": "위 '유료 구독 요청하기'에서 필수 동의를 확인하고 요청해 주세요. 요청만으로 결제·자동 갱신되지 않으며 결제·입금 확인 후 적용됩니다.",
            }
            st.rerun()

    if plan_label in ("PLUS", "PRO"):
        st.markdown(
            "<div class='saju-card'><div class='saju-title'><span>🛑 구독 해지 (비밀번호 본인 확인)</span><span style='font-size:11.5px;color:#fca5a5;'>즉시 FREE 등급 전환</span></div>"
            "<div style='font-size:12.5px; color:#b5bfd3; line-height:1.55; margin-bottom:8px;'>"
            "구독 신청 시 설정한 고객 비밀번호를 입력하시면 구매한 구독(<b>PLUS / PRO</b>)이 즉시 해제되어 <b>FREE</b> 등급으로 전환됩니다."
            "</div></div>",
            unsafe_allow_html=True,
        )
        cancel_pw = st.text_input(
            "해지 확인용 고객 비밀번호",
            type="password",
            placeholder="구독 비밀번호를 입력하세요",
            key="cancel_sub_pw",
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

    st.info(f"결제 및 구매 문의는 {PURCHASE_CONTACT_EMAIL} 로 구매 의사를 보내주시면 안내해 드립니다. 표시 가격은 부가세 포함 금액이며, 구독은 자동 갱신되지 않습니다. 결제 후 이용을 시작하지 않은 경우 환불 문의는 같은 메일로 보내주세요.")


def page_ebook():
    nav_bar()
    st.markdown("### 📖 나운명리 비전 전자책")
    st.caption("AI 상담의 지식베이스가 되는 실전 명리학 강의록 및 PDF 열람실")

    email = st.session_state.get("email", "")
    rec = get_user_record(email)
    member_now = is_current_member(email)
    existing_pdfs = [f for f in PDF_FILES if os.path.exists(f)]
    pdf_labels = {"전자책.pdf": "나운명리 비전 전자책 (1,000원)", "전자책-1.pdf": "2027년 개운법 전자책 (5,000원)"}
    pdf_names = {"전자책.pdf": "나운명리 비전 전자책", "전자책-1.pdf": "2027년 개운법 전자책"}
    # 책마다 실제 페이지 수를 읽어 맛보기 안내를 책 분량에 맞춘다.
    # (예: 전체 7쪽뿐인 책에 ‘회원 맛보기 최대 10쪽 … 전체 7쪽’처럼 모순되게 쓰지 않는다)
    ebook_page_counts = {}
    for _pdf in existing_pdfs:
        try:
            _r = PdfReader(_pdf)
            if _r.is_encrypted:
                _r.decrypt("")
            ebook_page_counts[_pdf] = max(1, len(_r.pages))
        except Exception:
            ebook_page_counts[_pdf] = 0
    _preview_lines = ""
    for _pdf in existing_pdfs:
        _tp = ebook_page_counts.get(_pdf, 0)
        if _tp <= 0:
            continue
        _mlim = min(MEMBER_EBOOK_PREVIEW_PAGES, _tp)
        _glim = min(3, _tp)
        _full_note = " (분량이 맛보기 한도보다 적어 회원은 전권 열람)" if _mlim >= _tp else ""
        _preview_lines += (
            f"• <b>{pdf_names.get(_pdf, _pdf)}</b> · 전체 {_tp}쪽<br/>"
            f"&nbsp;&nbsp;미구매 시: 비회원 최대 {_glim}쪽 · 가입 완료 회원 최대 {_mlim}쪽{_full_note}<br/>"
        )
    if member_now:
        st.success("⭐ 가입 완료 회원 혜택: 미구매 전자책도 회원 맛보기 한도(최대 10쪽)까지 열람할 수 있습니다. 책 분량이 10쪽보다 적으면 전권이 열립니다.")
    else:
        st.info("비회원은 전자책 최대 3쪽, 무료 회원가입 완료 회원은 최대 10쪽(분량이 더 적은 책은 전권)까지 맛보기로 열람할 수 있습니다.")
        if st.button("⭐ 무료 회원가입하고 맛보기 늘리기", type="primary", use_container_width=True, key="ebook_member_join"):
            go("member")
    if email and rec["has_password"] and not is_user_unlocked(email):
        st.warning("🔒 비밀번호 보호 중입니다. '회원' 탭에서 로그인하시면 구매한 전자책 전페이지와 회원 맛보기 혜택을 이용할 수 있습니다.")

    st.markdown(
        f"<div class='saju-card'>"
        f"<div class='saju-title'><span>🛒 전자책 구매 안내</span><span class='nawoon-badge'>{'회원 맛보기' if member_now else '비회원 최대 3쪽 · 회원 맛보기'}</span></div>"
        f"<div style='font-size:13px; color:#f3efe6; line-height:1.65; margin-bottom:10px;'>"
        f"• <b>나운명리 비전 전자책</b> : <b>1,000원</b><br/>"
        f"• <b>2027년 타고난 사주팔자 내편으로 만드는 개운법</b> : <b>5,000원</b><br/>"
        f"{_preview_lines}"
        f"• 맛보기 범위를 넘는 전체 페이지는 구매 후 열람하거나 <b>카카오톡 ‘nawoon’</b>·문자 {RESERVATION_PHONE}·<b>{PURCHASE_CONTACT_EMAIL}</b> 로 구매 의사를 보내주세요."
        f"</div></div>",
        unsafe_allow_html=True,
    )

    eb1, eb2 = st.columns(2)
    if eb1.button("전자책 구매 (1,000원)", type="primary", use_container_width=True, key="buy_ebook_1"):
        st.session_state.selected_ebook_notice = {
            "type": "전자책 구매",
            "title": "나운명리 비전 전자책",
            "price": "1,000원",
            "desc": "나운명리 비전 전자책 (1,000원) 구매를 원하시면 아래 메일로 구매 의사를 보내주세요.",
        }
        st.rerun()

    if eb2.button("개운법 전자책 구매 (5,000원)", type="primary", use_container_width=True, key="buy_ebook_2"):
        st.session_state.selected_ebook_notice = {
            "type": "전자책 구매",
            "title": "2027년 타고난 사주팔자 내편으로 만드는 개운법",
            "price": "5,000원",
            "desc": "2027년 타고난 사주팔자 내편으로 만드는 개운법 (5,000원) 구매를 원하시면 아래 메일로 구매 의사를 보내주세요.",
        }
        st.rerun()

    # 2026-12-25 전자책 안내 흐름 신뢰 섹션: 실제 후기·CTA (간단형)
    st.markdown(_lounge.review_trust_html(compact=True), unsafe_allow_html=True)

    st.markdown("#### 💳 전자책 자동 결제")
    eb_pay_email = st.session_state.get("email", "") or "guest@nawoon.onrender.com"
    eb_product = st.selectbox("결제 전자책", ["전자책 1,000원", "개운법 전자책 5,000원"], key="eb_product")
    import streamlit.components.v1 as components
    _key = os.environ.get("TOSS_CLIENT_KEY", "")
    _amt = 1000 if eb_product.startswith("전자책") else 5000
    if _key and "@" in (eb_pay_email or ""):
        components.html(f"""
        <script src="https://js.tosspayments.com/v1/payment"></script>
        <button id="ebpay" style="width:100%;padding:14px;background:#3182f6;color:white;border:0;border-radius:8px;font-size:16px;">토스페이먼츠로 전자책 결제하기</button>
        <script>
        const tossPayments = TossPayments("{_key}");
        document.getElementById("ebpay").onclick = async () => {{
          await tossPayments.requestPayment("카드", {{method:"CARD", amount:{{currency:"KRW", value:{_amt}}}, orderId:"nawoon-eb-" + Date.now(), orderName:"{eb_product}", successUrl: window.location.origin + "/?payment=success&plan={eb_product}&email={eb_pay_email}", failUrl: window.location.origin + "/?payment=fail", customerEmail:"{eb_pay_email}"}});
        }};
        </script>""", height=70)
    else:
        st.markdown(
            payment_guide_html(
                "💳 전자책 결제 안내",
                note=eb_product,
                body=("온라인 카드 결제를 준비하고 있으며, 지금은 <b>구매·입금 계좌 보기</b>를 눌러 "
                      "확인하신 계좌로 입금해 주시면 확인 후 전자책 열람을 열어 드립니다."),
            ),
            unsafe_allow_html=True,
        )
        render_account_expander()

    if st.session_state.get("selected_ebook_notice"):
        _render_purchase_notice_card(st.session_state.selected_ebook_notice)

    if existing_pdfs:
        selected_pdf = st.selectbox("열람할 전자책 선택", existing_pdfs, format_func=lambda x: pdf_labels.get(x, x))
        try:
            reader = PdfReader(selected_pdf)
            if reader.is_encrypted:
                reader.decrypt("")
            total_pages = max(1, len(reader.pages))
            purchased = is_ebook_purchased(email, selected_pdf)

            if purchased:
                max_viewable_page = total_pages
                status_badge = "전체 열람 가능 (구매/구독 확인됨)"
            else:
                preview_limit = MEMBER_EBOOK_PREVIEW_PAGES if member_now else 3
                max_viewable_page = min(preview_limit, total_pages)
                if member_now and max_viewable_page >= total_pages:
                    status_badge = f"회원 맛보기 · 전체 {total_pages}쪽 열람 가능"
                elif member_now:
                    status_badge = f"회원 맛보기 (최대 {max_viewable_page}쪽 / 전체 {total_pages}쪽)"
                else:
                    status_badge = f"미구매 미리보기 ({max_viewable_page}/{total_pages}쪽)"

            page_num = st.number_input(
                f"페이지 선택 (열람 가능: 1 ~ {max_viewable_page}페이지 / 전체 {total_pages}쪽)",
                min_value=1,
                max_value=max(1, max_viewable_page),
                value=1,
                key=f"ebook_page_{selected_pdf}",
            )

            safe_page_num = min(max(1, int(page_num)), max_viewable_page)
            page_text = reader.pages[safe_page_num - 1].extract_text() or "해당 페이지에서 추출된 텍스트가 없습니다."
            st.markdown(
                "<div style='max-width:680px;margin:0 auto;background:linear-gradient(180deg,#1b2133,#151a29);"
                "border:1px solid rgba(230,193,122,.35);border-radius:14px;padding:30px 28px 22px;"
                "box-shadow:0 14px 40px rgba(0,0,0,.45);'>"
                f"<div style='font-family:var(--font-serif);font-size:20px;font-weight:800;color:#f7dc9c;"
                f"line-height:1.45;text-align:center;'>{pdf_labels.get(selected_pdf, selected_pdf)}</div>"
                f"<div style='font-size:12.5px;color:#b5bfd3;text-align:center;margin:8px 0 4px;'>"
                f"{safe_page_num} / {total_pages} 쪽 · {status_badge}</div>"
                "<div style='border-top:1px solid rgba(230,193,122,.3);margin:14px 0 22px;'></div>"
                f"<div style='font-size:16.5px;color:#f6f1e3;word-break:keep-all;'>{reflow_ebook_text(page_text)}</div>"
                f"<div style='text-align:center;color:#8b94a7;font-size:12px;margin-top:10px;'>— {safe_page_num} —</div>"
                "</div>",
                unsafe_allow_html=True,
            )
            _nav = st.columns(2)
            _page_key = f"ebook_page_{selected_pdf}"
            _nav[0].button("← 이전 쪽", key=f"eb_prev_{selected_pdf}", use_container_width=True,
                           disabled=safe_page_num <= 1,
                           on_click=lambda k=_page_key, v=safe_page_num - 1: st.session_state.__setitem__(k, v))
            _nav[1].button("다음 쪽 →", key=f"eb_next_{selected_pdf}", use_container_width=True,
                           disabled=safe_page_num >= max_viewable_page,
                           on_click=lambda k=_page_key, v=safe_page_num + 1: st.session_state.__setitem__(k, v))

            if not purchased and total_pages > max_viewable_page:
                if member_now:
                    st.warning(f"🔒 회원 맛보기는 최대 {max_viewable_page}페이지까지 표시됩니다. 전체 {total_pages}쪽 열람을 원하시면 {PURCHASE_CONTACT_EMAIL} 로 구매 의사를 보내주세요.")
                else:
                    st.warning(f"🔒 비회원은 최대 3페이지까지만 표시됩니다. 무료 회원가입을 완료하면 최대 {MEMBER_EBOOK_PREVIEW_PAGES}쪽까지 맛볼 수 있고, 전체 {total_pages}쪽 열람은 {PURCHASE_CONTACT_EMAIL} 로 구매 의사를 보내주세요.")
        except Exception as exc:
            st.error(f"PDF 파일을 여는 중 오류가 발생했습니다: {exc}")
    else:
        chapters = [
            ("CHAPTER 01 · 陰陽五行", "천간과 지지의 생극제화 원리", "목·화·토·금·수 오행의 순환 구조와 내 사주에서 가장 필요한 용신(用神)을 찾는 실전 기준을 다룹니다."),
            ("CHAPTER 02 · 十星論", "십성(十星)으로 읽는 재능과 재물 그릇", "비겁·식상·재성·관성·인성의 균형을 통해 조직 생활과 사업 중 유리한 길을 판별하는 법을 정리했습니다."),
            ("CHAPTER 03 · 調候와 開運", "계절의 한난조습과 일상 개운법", "태어난 월지(月支)의 계절적 온도와 습도를 조절하여 운의 막힘을 뚫는 생활 습관과 방위 활용법입니다."),
            ("CHAPTER 04 · 大運과 歲運", "운이 들어올 때와 지킬 때의 처세술", "원국과 대운의 관계를 이해하고, 상승운에는 확장하며 조후가 흔들릴 때는 내실을 다지는 지혜입니다."),
        ]
        for ch_num, ch_title, ch_desc in chapters[:4 if member_now else 3]:
            st.markdown(
                f"<div class='saju-card'><div style='font-size:11px; font-weight:700; color:#e6c17a; margin-bottom:4px;'>{ch_num}</div>"
                f"<div style='font-family:var(--font-serif); font-size:16px; font-weight:700; color:#f7dc9c; margin-bottom:6px;'>{ch_title}</div>"
                f"<div style='font-size:13px; color:#b5bfd3; line-height:1.55;'>{ch_desc}</div></div>",
                unsafe_allow_html=True,
            )


# ==========================================
# [6-1] 상담 예약 (입금 순 확정 · 자동 알림 · 스케줄)
# ==========================================
def create_reservation(name, phone, email, consult_type, reserve_date, reserve_time, memo, member_email="", member_benefit=False):
    info = RESERVATION_TYPES.get(consult_type, {"price": 0, "minutes": 30})
    base_price = int(info["price"] or 0)
    # 회원 10% 할인은 상담 상품에만 적용하고 총운 PDF 상품 가격은 유지한다.
    member_benefit = bool(member_benefit and not consult_type.startswith("총운 PDF"))
    final_price = int(round(base_price * (1 - MEMBER_CONSULT_DISCOUNT_RATE))) if member_benefit else base_price
    discount_amount = base_price - final_price
    conn = _get_conn(); c = conn.cursor()
    c.execute(
        """INSERT INTO reservations
           (name, phone, email, consult_type, price, duration_min, reserve_date, reserve_time, memo, status, created_at,
            member_email, is_member, discount_amount, priority)
           VALUES (?,?,?,?,?,?,?,?,?,'입금대기',?,?,?,?,?)""",
        (name, phone, email, consult_type, final_price, info["minutes"],
         str(reserve_date), str(reserve_time), memo, _now_kst().strftime("%Y-%m-%d %H:%M:%S"),
         (member_email or "").strip().lower() if member_benefit else "",
         1 if member_benefit else 0, discount_amount, 1 if member_benefit else 0),
    )
    rid = c.lastrowid
    order_id = f"RES-{rid}-{int(_now_kst().timestamp())}"
    c.execute("UPDATE reservations SET order_id=? WHERE id=?", (order_id, rid))
    conn.commit(); conn.close()
    log_conversion("상담 예약", consult_type)
    _ok, _detail = notify_owner_sms(
        f"[나운명리 새 상담예약 #{rid}]\n"
        f"{name} · {phone}\n"
        f"{consult_type} · 희망 {reserve_date} {str(reserve_time)[:5]}\n"
        + (f"⭐ 가입 완료 회원 우선 예약 · 10% 할인 적용 {final_price:,}원 (할인 {discount_amount:,}원)\n" if member_benefit else "")
        + f"입금 확인 후 관리자 메뉴에서 '입금확인·확정'을 눌러 주세요."
    )
    try:
        _log_notification(rid, "문자(선생님)", RESERVATION_PHONE,
                          "발송완료" if _ok else "발송대기", _detail)
    except Exception:
        pass
    try:
        _ok_m, _detail_m = send_email_smtp(
            DEFAULT_ADMIN_EMAILS[0], f"[나운명리 새 상담예약 #{rid}]",
            f"{name} · {phone}\n{consult_type} · 희망 {reserve_date} {str(reserve_time)[:5]}\n"
            f"예약번호 {rid} · 주문번호 {order_id}\n입금 확인 후 관리자 메뉴에서 확정해 주세요.")
        _log_notification(rid, "메일(선생님)", DEFAULT_ADMIN_EMAILS[0],
                          "발송완료" if _ok_m else "발송대기", _detail_m)
    except Exception:
        pass
    return rid, order_id


def list_reservations(limit=100):
    conn = _get_conn(); c = conn.cursor()
    try:
        c.execute("SELECT * FROM reservations ORDER BY reserve_date, reserve_time, COALESCE(priority,0) DESC, id LIMIT ?", (limit,))
        rows = [dict(r) for r in c.fetchall()]
    except Exception:
        rows = []
    conn.close(); return rows


def get_reservation(rid):
    conn = _get_conn(); c = conn.cursor()
    c.execute("SELECT * FROM reservations WHERE id=?", (rid,))
    row = c.fetchone(); conn.close()
    return dict(row) if row else None


def _res_start(res):
    try:
        return datetime.strptime(f"{res['reserve_date']} {res['reserve_time']}", "%Y-%m-%d %H:%M:%S").replace(tzinfo=KST)
    except Exception:
        try:
            return datetime.strptime(f"{res['reserve_date']} {res['reserve_time']}", "%Y-%m-%d %H:%M").replace(tzinfo=KST)
        except Exception:
            return None


def _slot_conflict(res):
    """같은 시간대에 이미 확정된 예약이 있으면 그 예약을 반환 (입금 순 우선)."""
    start = _res_start(res)
    if not start:
        return None
    end = start + timedelta(minutes=int(res.get("duration_min") or 30))
    for other in list_reservations():
        if other["id"] == res["id"] or other["status"] != "예약확정":
            continue
        o_start = _res_start(other)
        if not o_start:
            continue
        o_end = o_start + timedelta(minutes=int(other.get("duration_min") or 30))
        if start < o_end and o_start < end:
            return other
    return None


def _log_notification(rid, channel, target, status, detail):
    conn = _get_conn(); c = conn.cursor()
    c.execute(
        "INSERT INTO notification_logs (reservation_id, channel, target, status, detail, created_at) VALUES (?,?,?,?,?,?)",
        (rid, channel, target, status, str(detail)[:500], _now_kst().strftime("%Y-%m-%d %H:%M:%S")),
    )
    conn.commit(); conn.close()


def list_notification_logs(limit=50):
    conn = _get_conn(); c = conn.cursor()
    try:
        c.execute("SELECT * FROM notification_logs ORDER BY id DESC LIMIT ?", (limit,))
        rows = [dict(r) for r in c.fetchall()]
    except Exception:
        rows = []
    conn.close(); return rows


def send_email_smtp(to_email, subject, body, attachment_bytes=None, attachment_name=None):
    """SMTP 환경변수가 있을 때만 실제 발송. 없으면 (False, 사유)."""
    host = os.environ.get("SMTP_HOST", ""); user = os.environ.get("SMTP_USER", "")
    pw = os.environ.get("SMTP_PASS", ""); sender = os.environ.get("SMTP_FROM", user)
    port = int(os.environ.get("SMTP_PORT", "587") or 587)
    if not (host and user and pw and sender and to_email):
        return False, "SMTP 환경변수 미설정 (발송 대기)"
    msg = EmailMessage(); msg["Subject"] = subject; msg["From"] = sender; msg["To"] = to_email
    msg.set_content(body)
    if attachment_bytes:
        msg.add_attachment(attachment_bytes, maintype="application", subtype="pdf",
                           filename=attachment_name or "nawoon-report.pdf")
    try:
        with smtplib.SMTP(host, port, timeout=15) as server:
            server.starttls(context=ssl.create_default_context())
            server.login(user, pw); server.send_message(msg)
        return True, "발송 완료"
    except Exception as e:
        return False, f"발송 실패: {e}"


def send_sms_solapi(to_phone, text):
    """Solapi 환경변수가 있을 때만 실제 발송. 없으면 (False, 사유)."""
    api_key = os.environ.get("SOLAPI_API_KEY", "")
    secret = os.environ.get("SOLAPI_API_SECRET", "") or os.environ.get("SOLAPI_SECRET", "")
    sender = re.sub(r"\D", "", os.environ.get("SOLAPI_SENDER", ""))
    to = re.sub(r"\D", "", to_phone or "")
    if not (api_key and secret and sender and to):
        return False, "Solapi 환경변수 미설정 (발송 대기)"
    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    salt = base64.b64encode(os.urandom(16)).decode()
    signature = hmac.new(secret.encode(), (date_str + salt).encode(), hashlib.sha256).hexdigest()
    payload = json.dumps({"message": {"to": to, "from": sender, "text": text}}).encode()
    req = urllib.request.Request(
        "https://api.solapi.com/messages/v4/send", data=payload, method="POST",
        headers={"Content-Type": "application/json",
                 "Authorization": f"HMAC-SHA256 apiKey={api_key}, date={date_str}, salt={salt}, signature={signature}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return True, f"발송 완료 ({resp.status})"
    except Exception as e:
        return False, f"발송 실패: {e}"



def notify_owner_sms(text):
    """새 주문·예약이 들어오면 선생님 휴대폰(RESERVATION_PHONE)으로 알림 문자.
    실패해도 주문 접수는 막지 않는다. 반환: (성공여부, 사유)"""
    try:
        return send_sms_solapi(RESERVATION_PHONE, text)
    except Exception as e:
        return False, f"발송 실패: {e}"


def _confirmation_text(res):
    return (
        f"[나운명리] {res['name']}님 상담 예약이 확정되었습니다.\n"
        f"일시: {res['reserve_date']} {str(res['reserve_time'])[:5]}\n"
        f"상담: {res['consult_type']}\n"
        f"예약번호: {res['id']}\n문의: {RESERVATION_PHONE}"
    )


def notify_reservation_confirmed(res):
    """확정 메일+문자 발송 시도 후 로그 기록. 환경변수 없으면 발송 대기로 기록."""
    text = _confirmation_text(res)
    ok_m, detail_m = send_email_smtp(res.get("email", ""), "[나운명리] 상담 예약 확정 안내", text)
    _log_notification(res["id"], "메일", res.get("email", ""), "발송완료" if ok_m else "발송대기", detail_m)
    ok_s, detail_s = send_sms_solapi(res.get("phone", ""), text)
    _log_notification(res["id"], "문자", res.get("phone", ""), "발송완료" if ok_s else "발송대기", detail_s)
    return ok_m, ok_s


def confirm_reservation(rid, source="관리자 입금확인"):
    """입금확인 → 시간 충돌 검사 → 예약확정 + 확정 메일/문자 자동 발송.
    반환: (성공여부, 안내문구)"""
    res = get_reservation(rid)
    if not res:
        return False, "예약을 찾을 수 없습니다."
    if res["status"] == "예약확정":
        return True, "이미 확정된 예약입니다."
    conflict = _slot_conflict(res)
    now = _now_kst().strftime("%Y-%m-%d %H:%M:%S")
    conn = _get_conn(); c = conn.cursor()
    if conflict:
        c.execute("UPDATE reservations SET status='입금확인', paid_at=? WHERE id=?", (now, rid))
        conn.commit(); conn.close()
        return False, (f"같은 시간대에 먼저 입금·확정된 예약(#{conflict['id']})이 있어 대기 상태입니다. "
                       "입금 순 확정이므로 시간 변경 안내가 필요합니다.")
    c.execute("UPDATE reservations SET status='예약확정', paid_at=?, confirmed_at=? WHERE id=?", (now, now, rid))
    conn.commit(); conn.close()
    res = get_reservation(rid)
    ok_m, ok_s = notify_reservation_confirmed(res)
    return True, (f"예약 확정 완료 ({source}). 메일 {'발송' if ok_m else '발송대기'}, "
                  f"문자 {'발송' if ok_s else '발송대기'} (환경변수 설정 시 실제 발송)")


def update_reservation_status(rid, status):
    if status not in RESERVATION_STATUSES:
        return
    conn = _get_conn(); c = conn.cursor()
    c.execute("UPDATE reservations SET status=? WHERE id=?", (status, rid))
    conn.commit(); conn.close()


def handle_toss_payment_success(params):
    """토스페이먼츠 결제 성공 콜백 연동 지점.
    orderId가 RES-{예약id}-... 이고 금액이 예약 금액과 일치하면 자동 확정한다.
    주의: 운영 시 토스 서버 승인 API(시크릿 키)로 paymentKey 검증을 반드시 추가할 것."""
    order_id = str(params.get("orderId", "") or "")
    pm = re.match(r"PDF-(\d+)-", order_id)
    if pm:
        porder = get_pdf_order(int(pm.group(1)))
        if not porder:
            return None
        try:
            pamount = int(float(params.get("amount", 0) or 0))
        except Exception:
            pamount = 0
        if pamount and pamount != int(porder["price"]):
            return (False, f"결제 금액({pamount:,}원)이 총운 PDF 금액({int(porder['price']):,}원)과 달라 자동 발송하지 않았습니다.")
        return confirm_pdf_order(porder["id"], source="토스페이먼츠 결제")
    m = re.match(r"RES-(\d+)-", order_id)
    if not m:
        return None
    res = get_reservation(int(m.group(1)))
    if not res:
        return None
    try:
        amount = int(float(params.get("amount", 0) or 0))
    except Exception:
        amount = 0
    if amount and amount != int(res["price"]):
        return (False, f"결제 금액({amount:,}원)이 예약 금액({int(res['price']):,}원)과 달라 자동 확정하지 않았습니다.")
    return confirm_reservation(res["id"], source="토스페이먼츠 결제")


def make_reservation_ics(res):
    start = _res_start(res) or _now_kst()
    end = start + timedelta(minutes=int(res.get("duration_min") or 30))
    fmt = "%Y%m%dT%H%M%S"
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//nawoon//reservation//KO",
        "BEGIN:VEVENT", f"UID:nawoon-res-{res['id']}@nawoon.onrender.com",
        f"DTSTAMP:{_now_kst().strftime(fmt)}",
        f"DTSTART;TZID=Asia/Seoul:{start.strftime(fmt)}",
        f"DTEND;TZID=Asia/Seoul:{end.strftime(fmt)}",
        f"SUMMARY:나운명리 상담 예약 - {res['name']}님 ({res['consult_type']})",
        f"DESCRIPTION:예약번호 {res['id']} / 문의 {RESERVATION_PHONE}",
        "BEGIN:VALARM", "TRIGGER:-PT30M", "ACTION:DISPLAY", "DESCRIPTION:나운명리 상담 30분 전 알림", "END:VALARM",
        "END:VEVENT", "END:VCALENDAR",
    ]
    return "\r\n".join(lines).encode("utf-8")


def page_reserve():
    nav_bar()
    st.markdown("### 📞 선생님과 상담예약")
    st.info(
        "예약은 **입금 순으로 확정**됩니다. 아래 폼으로 접수하시거나, 문자·메일로 예약해 주세요. "
        "입금이 확인되면 예약 확정 메일과 문자가 발송됩니다."
    )
    st.markdown(
        payment_guide_html(
            "💳 입금 안내 · 입금 순 확정",
            note="10분 12,000원 · 30분 30,000원 · 60분 50,000원",
        ),
        unsafe_allow_html=True,
    )
    render_account_expander()
    member_now = is_current_member()
    if member_now:
        st.success("⭐ 가입 완료 회원 혜택 적용: 상담료 10% 할인과 회원 우선 확인 표시가 예약에 함께 접수됩니다. 예약 이메일은 가입 이메일과 같아야 합니다.")
        _price_lines = " · ".join(
            f"{label.split(' (')[0]} {int(round(info['price'] * (1 - MEMBER_CONSULT_DISCOUNT_RATE))):,}원"
            for label, info in RESERVATION_TYPES.items() if not label.startswith("총운 PDF")
        )
        st.caption("회원 할인가: " + _price_lines)
    else:
        st.info("무료 회원가입을 완료하면 상담예약 10% 할인과 회원 우선 확인 혜택을 받을 수 있습니다.")
        if st.button("⭐ 무료 회원가입 / 회원 로그인", type="primary", use_container_width=True, key="reserve_member_join"):
            go("member")
    sms_body = urllib.parse.quote("[나운명리 상담예약] 이름 / 희망 일시 / 상담 종류를 적어 보내주세요.")
    mail_subject = urllib.parse.quote("[나운명리 상담예약]")
    mail_body = urllib.parse.quote("이름:\n연락처:\n희망 일시:\n상담 종류:\n메모:")
    c1, c2 = st.columns(2)
    _btn_style = "width:100%;padding:14px 10px;background:#101a30;color:#f5ecd7;border:1px solid rgba(230,193,122,.55);border-radius:10px;font-weight:700;font-size:16px;cursor:pointer;"
    c1.markdown(f'<a href="sms:{RESERVATION_PHONE.replace("-", "")}?body={sms_body}"><button style="{_btn_style}">💬 문자 예약 {RESERVATION_PHONE}</button></a>', unsafe_allow_html=True)
    c2.markdown(f'<a href="mailto:{PURCHASE_CONTACT_EMAIL}?subject={mail_subject}&body={mail_body}"><button style="{_btn_style}">✉️ 메일 예약</button></a>', unsafe_allow_html=True)

    # 2026-12-25 상담 안내 흐름 신뢰 섹션: 실제 후기·CTA (간단형)
    st.markdown(_lounge.review_trust_html(compact=True), unsafe_allow_html=True)

    st.divider()
    with st.form("reservation_form"):
        name = st.text_input("이름 *")
        phone = st.text_input("연락처 (휴대폰) *", placeholder="010-0000-0000")
        email = st.text_input("이메일 (확정 메일 수신) *", value=st.session_state.get("email", "") if member_now else "")
        consult_type = st.selectbox("상담 종류 *", RESERVATION_CONSULT_CHOICES)
        st.caption("※ 총운 PDF(20,000원) 주문은 위 ‘총운 PDF 20,000원’ 링크의 별도 주문 페이지에서 접수합니다.")
        col_d, col_t = st.columns(2)
        rdate = col_d.date_input("희망 날짜 *", value=_now_kst().date())
        rtime = col_t.time_input("희망 시간 *", value=time(10, 0))
        memo = st.text_area("메모 (궁금한 주제 등)")
        submitted = st.form_submit_button("상담 예약 접수하기", type="primary", use_container_width=True)
    if submitted:
        if not (name.strip() and phone.strip() and "@" in email):
            st.error("이름, 연락처, 이메일을 정확히 입력해 주세요.")
        elif member_now and email.strip().lower() != (st.session_state.get("email", "") or "").strip().lower():
            st.error("회원 할인·우선 혜택을 받으려면 예약 이메일을 가입 이메일과 같게 입력해 주세요.")
        else:
            rid, order_id = create_reservation(
                name.strip(), phone.strip(), email.strip(), consult_type, rdate, rtime, memo.strip(),
                member_email=st.session_state.get("email", "") if member_now else "",
                member_benefit=member_now,
            )
            st.session_state["last_reservation_id"] = rid
            st.success(
                f"예약 접수 완료! 예약번호 **{rid}** · 주문번호 {order_id}\n\n"
                f"{BANK_NAME} {BANK_ACCOUNT_NUMBER} (예금주 {BANK_ACCOUNT_HOLDER})로 입금하시고, 입금 후 "
                f"카카오톡 ‘{KAKAO_CHANNEL_ID}’ 또는 문자({RESERVATION_PHONE})로 입금자명·신청 내용을 남겨 주세요. "
                "입금 순으로 확정되며, 입금 확인 후 확정 메일과 문자가 발송됩니다."
                + ("\n\n⭐ 회원 10% 할인과 우선 확인이 적용됐습니다." if member_now and not consult_type.startswith("총운 PDF") else "")
            )

    st.divider()
    st.markdown("#### 🔎 내 예약 조회")
    q_id = st.number_input("예약번호", min_value=0, step=1, value=int(st.session_state.get("last_reservation_id", 0) or 0))
    q_phone = st.text_input("예약 시 연락처", key="reserve_lookup_phone")
    if st.button("조회하기"):
        res = get_reservation(int(q_id)) if q_id else None
        if res and re.sub(r"\D", "", q_phone) == re.sub(r"\D", "", res["phone"] or ""):
            st.write(f"**{res['name']}님** · {res['reserve_date']} {str(res['reserve_time'])[:5]} · {res['consult_type']} · 상태: **{res['status']}**")
            if res["status"] == "예약확정":
                st.download_button("📅 캘린더 일정(.ics) 다운로드", data=make_reservation_ics(res),
                                   file_name=f"nawoon-reservation-{res['id']}.ics", mime="text/calendar")
        else:
            st.warning("예약번호와 연락처가 일치하는 예약을 찾지 못했습니다.")


# ==========================================
# [6-2] 총운 PDF 20,000원 주문 · 자동 제작 · 발송
# ==========================================
def create_pdf_order(name, phone, email, birth_date, birth_time, gender, concern):
    conn = _get_conn(); c = conn.cursor()
    c.execute(
        """INSERT INTO pdf_orders
           (name, phone, email, birth_date, birth_time, gender, concern, price, status, created_at)
           VALUES (?,?,?,?,?,?,?,?, '입금대기', ?)""",
        (name, phone, email, str(birth_date), str(birth_time), gender, concern,
         PDF_PRICE, _now_kst().strftime("%Y-%m-%d %H:%M:%S")),
    )
    oid = c.lastrowid
    order_id = f"PDF-{oid}-{int(_now_kst().timestamp())}"
    c.execute("UPDATE pdf_orders SET order_id=? WHERE id=?", (order_id, oid))
    conn.commit(); conn.close()
    log_conversion("총운 PDF 주문", "20000원")
    _ok, _detail = notify_owner_sms(
        f"[나운명리 총운 PDF 새 주문 #{oid}]\n"
        f"{name} · {phone}\n"
        f"20,000원 입금 안내를 보내고, 입금 확인 후 관리자 메뉴에서 "
        f"'입금확인·PDF 생성·발송'을 눌러 주세요."
    )
    try:
        _log_pdf_notification(oid, "문자(선생님)", RESERVATION_PHONE,
                              "발송완료" if _ok else "발송대기", _detail)
    except Exception:
        pass
    return oid, order_id


def list_pdf_orders(limit=100):
    conn = _get_conn(); c = conn.cursor()
    try:
        c.execute("SELECT * FROM pdf_orders ORDER BY id DESC LIMIT ?", (limit,))
        rows = [dict(r) for r in c.fetchall()]
    except Exception:
        rows = []
    conn.close(); return rows


def get_pdf_order(oid):
    conn = _get_conn(); c = conn.cursor()
    try:
        c.execute("SELECT * FROM pdf_orders WHERE id=?", (oid,))
        row = c.fetchone()
    except Exception:
        row = None
    conn.close()
    return dict(row) if row else None


def _log_pdf_notification(oid, channel, target, status, detail):
    conn = _get_conn(); c = conn.cursor()
    c.execute(
        "INSERT INTO pdf_notification_logs (pdf_order_id, channel, target, status, detail, created_at) VALUES (?,?,?,?,?,?)",
        (oid, channel, target, status, str(detail)[:500], _now_kst().strftime("%Y-%m-%d %H:%M:%S")),
    )
    conn.commit(); conn.close()


def list_pdf_notification_logs(limit=50):
    conn = _get_conn(); c = conn.cursor()
    try:
        c.execute("SELECT * FROM pdf_notification_logs ORDER BY id DESC LIMIT ?", (limit,))
        rows = [dict(r) for r in c.fetchall()]
    except Exception:
        rows = []
    conn.close(); return rows


def build_pdf_report_text(order):
    """기존 사주 계산(명식·대운·세운·오행 분석) + 고민 맞춤 템플릿으로 총운 리포트 본문 생성."""
    bdate = datetime.strptime(str(order["birth_date"])[:10], "%Y-%m-%d").date()
    try:
        btime = datetime.strptime(str(order["birth_time"])[:5], "%H:%M").time()
    except Exception:
        btime = time(12, 0)
    row, pillars = calculate_chart(bdate, btime)
    gender = order.get("gender") or "남"
    dayun, forward = compute_dayun(row, bdate.year, gender, btime.hour, btime.minute)
    seun = get_seun_list()
    analysis = analyze_saju(row)
    dm = row.get("day_stem", "")
    dm_elem = ELEMENT.get(dm, "")
    now = _now_kst()
    age = now.year - bdate.year
    cur_dayun = None
    for d in dayun:
        if d["start_age"] <= age <= d["end_age"]:
            cur_dayun = d
    lines = []
    lines.append("나운명리 총운 PDF")
    lines.append(f"{order['name']}님 · {now.strftime('%Y년 %m월 %d일')} 작성")
    lines.append("")
    lines.append("1. 사주 명식")
    lines.append(f"생년월일시: {bdate} {btime.strftime('%H:%M')} ({gender})")
    _tc_pdf = row.get("time_correction") or {}
    if _tc_pdf.get("badge"):
        lines.append(f"시각 보정: {_tc_pdf['badge']}")
    lines.append(f"사주팔자: {pillars}")
    lines.append(f"일간: {dm}({dm_elem}) — 나를 나타내는 중심 기운입니다.")
    lines.append("")
    lines.append("2. 원국 분석")
    lines.append(analysis)
    lines.append(_mulsang_scene(row))
    lines.append("")
    lines.append("3. 조심할 것")
    for _c in _caution_list(row):
        lines.append(f"- {_c}")
    lines.append("")
    lines.append("4. 대운 흐름 (10년 단위)")
    for d in dayun:
        mark = " ← 현재" if cur_dayun and d is cur_dayun else ""
        lines.append(f"{d['start_age']}~{d['end_age']}세 ({d['start_year']}년~) {d['ganzhi']}({d['hangul']}) 대운{mark}")
    if cur_dayun:
        lines.append(f"지금은 {cur_dayun['ganzhi']}({cur_dayun['hangul']}) 대운 구간입니다. "
                     "대운이 바뀌는 시기에는 일·관계·거주 환경의 방향 전환이 함께 오는 경우가 많으니, "
                     "무리한 확장보다 다음 10년의 축을 정하는 데 집중하시면 좋습니다.")
    lines.append("")
    lines.append("5. 세운 (연도별 흐름)")
    for s in seun:
        lines.append(f"{s['year']}년 {s['ganzhi']}({s['hangul']})")
    lines.append("세운은 그해의 날씨와 같습니다. 대운이라는 계절 안에서 해마다 강약이 달라지므로, "
                 "중요한 결정은 대운의 방향과 세운의 타이밍을 함께 보고 정하시면 좋습니다.")
    lines.append("")
    lines.append("6. 고민에 대한 안내")
    concern = (order.get("concern") or "").strip()
    if concern:
        lines.append(f"남겨 주신 고민: {concern}")
    lines.append("고민의 답은 명식의 강약과 현재 대운·세운의 조합에서 찾습니다. "
                 "지금 구간에서는 조급한 단정보다, 내가 바꿀 수 있는 조건(환경·습관·관계의 거리)을 먼저 정리하는 것이 "
                 "운의 흐름을 내 편으로 만드는 가장 빠른 방법입니다. 구체적인 선택지가 있다면 상담에서 함께 좁혀 드립니다.")
    lines.append("")
    lines.append("7. 개운 습관")
    _elem, _god = _yongsin(row)
    lines.append(f"이 명식은 {_elem}({_god}) 기운을 채우는 것이 개운의 핵심입니다. "
                 "아침에 오늘 할 일 한 가지를 정하고, 저녁에 짧게 돌아보는 루틴을 권합니다. "
                 "부족한 오행은 색·방향·음식·활동으로 일상에서 채울 수 있으며, 자세한 방법은 개운법 전자책과 상담에서 안내드립니다.")
    lines.append("")
    lines.append("이 리포트는 명리 해석을 바탕으로 한 참고 자료이며, 건강·투자·법률 판단의 근거로 사용할 수 없습니다.")
    lines.append(f"문의: 문자 {RESERVATION_PHONE} · https://nawoon.onrender.com/")
    return "\n".join(lines)


def _wrap_pdf_line(line, width=38):
    if not line:
        return [""]
    out, cur = [], ""
    for ch in line:
        cur += ch
        if len(cur) >= width:
            out.append(cur); cur = ""
    if cur:
        out.append(cur)
    return out


def generate_pdf_bytes(order):
    """외부 라이브러리 없이 한국어 CID 폰트(UniKS-UCS2-H)로 텍스트 PDF 생성."""
    text = build_pdf_report_text(order)
    wrapped = []
    for line in text.split("\n"):
        wrapped.extend(_wrap_pdf_line(line))
    per_page = 42
    pages = [wrapped[i:i + per_page] for i in range(0, len(wrapped), per_page)] or [[""]]
    objects = []
    def add(obj):
        objects.append(obj if isinstance(obj, bytes) else obj.encode("latin-1"))
        return len(objects)
    font_id = add("<< /Type /Font /Subtype /Type0 /BaseFont /HYGoThic-Medium "
                  "/Encoding /UniKS-UCS2-H /DescendantFonts [<< /Type /Font /Subtype /CIDFontType0 "
                  "/BaseFont /HYGoThic-Medium /CIDSystemInfo << /Registry (Adobe) /Ordering (Korea1) /Supplement 0 >> "
                  "/FontDescriptor << /Type /FontDescriptor /FontName /HYGoThic-Medium /Flags 4 "
                  "/FontBBox [0 -120 1000 880] /Ascent 880 /Descent -120 /CapHeight 700 /StemV 80 >> "
                  "/DW 1000 >>] >>")
    page_ids = []
    content_ids = []
    for page_lines in pages:
        stream_lines = ["BT /F1 12 Tf 16 TL 48 794 Td"]
        for i, ln in enumerate(page_lines):
            hexs = ln.encode("utf-16-be").hex()
            stream_lines.append(f"<{hexs}> Tj" if i == 0 else f"T* <{hexs}> Tj")
        stream_lines.append("ET")
        stream = "\n".join(stream_lines).encode("ascii")
        cid = add(b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream")
        content_ids.append(cid)
    pages_id_placeholder = len(objects) + len(pages) + 1
    for cid in content_ids:
        pid = add(f"<< /Type /Page /Parent {pages_id_placeholder} 0 R /MediaBox [0 0 595 842] "
                  f"/Resources << /Font << /F1 {font_id} 0 R >> >> /Contents {cid} 0 R >>")
        page_ids.append(pid)
    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    pages_id = add(f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>")
    assert pages_id == pages_id_placeholder
    catalog_id = add(f"<< /Type /Catalog /Pages {pages_id} 0 R >>")
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for off in offsets[1:]:
        out += f"{off:010d} 00000 n \n".encode()
    out += (f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\n"
            f"startxref\n{xref}\n%%EOF").encode()
    return bytes(out)


def confirm_pdf_order(oid, source="관리자 입금확인"):
    """입금확인 → PDF 생성 → 이메일 첨부 발송 + 문자 알림. 환경변수 없으면 발송대기 기록."""
    order = get_pdf_order(oid)
    if not order:
        return False, "주문을 찾을 수 없습니다."
    if order["status"] == "발송완료":
        return True, "이미 발송 완료된 주문입니다."
    now = _now_kst().strftime("%Y-%m-%d %H:%M:%S")
    conn = _get_conn(); c = conn.cursor()
    c.execute("UPDATE pdf_orders SET status='입금확인', paid_at=? WHERE id=?", (now, oid))
    conn.commit(); conn.close()
    order = get_pdf_order(oid)
    try:
        pdf_bytes = generate_pdf_bytes(order)
    except Exception as e:
        return False, f"PDF 생성 실패: {e}"
    body = (f"[나운명리] {order['name']}님, 총운 PDF를 보내드립니다.\n"
            f"주문번호: {order['order_id']}\n첨부 파일을 확인해 주세요.\n문의: {RESERVATION_PHONE}")
    ok_m, detail_m = send_email_smtp(order.get("email", ""), "[나운명리] 총운 PDF 발송 안내", body,
                                     attachment_bytes=pdf_bytes,
                                     attachment_name=f"nawoon-total-{oid}.pdf")
    _log_pdf_notification(oid, "메일", order.get("email", ""), "발송완료" if ok_m else "발송대기", detail_m)
    sms_text = (f"[나운명리] {order['name']}님 총운 PDF가 이메일({order.get('email','')})로 발송되었습니다. "
                f"문의: {RESERVATION_PHONE}")
    ok_s, detail_s = send_sms_solapi(order.get("phone", ""), sms_text)
    _log_pdf_notification(oid, "문자", order.get("phone", ""), "발송완료" if ok_s else "발송대기", detail_s)
    if ok_m:
        conn = _get_conn(); c = conn.cursor()
        c.execute("UPDATE pdf_orders SET status='발송완료', sent_at=? WHERE id=?",
                  (_now_kst().strftime("%Y-%m-%d %H:%M:%S"), oid))
        conn.commit(); conn.close()
    return True, (f"총운 PDF 생성 완료 ({source}). 메일 {'발송' if ok_m else '발송대기'}, "
                  f"문자 {'발송' if ok_s else '발송대기'} (환경변수 설정 시 실제 발송)")


def update_pdf_order_status(oid, status):
    if status not in PDF_ORDER_STATUSES:
        return
    conn = _get_conn(); c = conn.cursor()
    c.execute("UPDATE pdf_orders SET status=? WHERE id=?", (status, oid))
    conn.commit(); conn.close()


def page_pdf_order():
    nav_bar()
    st.markdown("### 📄 나운명리 총운 PDF · 20,000원")
    st.info(
        "사주 명식, 원국 분석, 대운·세운 흐름과 고민 안내를 담은 총운 PDF를 이메일로 보내드립니다. "
        "**입금이 확인되면** PDF가 제작되어 발송되고, 문자 알림이 함께 갑니다."
    )
    st.markdown(
        payment_guide_html("💳 입금 안내 · 입금이 확인되면 PDF 제작", note=f"{PDF_PRODUCT_NAME} · {PDF_PRICE:,}원"),
        unsafe_allow_html=True,
    )
    render_account_expander()
    with st.form("pdf_order_form"):
        name = st.text_input("이름 *")
        phone = st.text_input("연락처 (휴대폰) *", placeholder="010-0000-0000")
        email = st.text_input("이메일 (PDF 수신) *")
        col_d, col_t = st.columns(2)
        bdate = col_d.date_input("생년월일 *", value=date(1990, 1, 1),
                                 min_value=date(1920, 1, 1), max_value=_now_kst().date())
        btime = col_t.time_input("태어난 시간 *", value=time(12, 0))
        gender = st.radio("성별 *", ["남", "여"], horizontal=True)
        concern = st.text_area("고민 / 궁금한 점", placeholder="예: 올해 이직을 해도 될까요?")
        submitted = st.form_submit_button("총운 PDF 주문하기 (20,000원)", type="primary", use_container_width=True)
    if submitted:
        if not (name.strip() and phone.strip() and "@" in email):
            st.error("이름, 연락처, 이메일을 정확히 입력해 주세요.")
        else:
            oid, order_id = create_pdf_order(name.strip(), phone.strip(), email.strip(),
                                             bdate, btime, gender, concern.strip())
            st.session_state["last_pdf_order_id"] = oid
            st.success(
                f"주문 접수 완료! 주문번호 **{oid}** · {order_id}\n\n"
                f"{BANK_NAME} {BANK_ACCOUNT_NUMBER} (예금주 {BANK_ACCOUNT_HOLDER})로 입금하시고, 입금 후 "
                f"카카오톡 ‘{KAKAO_CHANNEL_ID}’ 또는 문자({RESERVATION_PHONE})로 입금자명·신청 내용을 남겨 주세요. "
                "입금자명은 주문자 이름과 같게 해 주시면 확인이 빠릅니다. 입금 확인 후 총운 PDF가 이메일로 발송되고 문자 알림이 갑니다."
            )
    st.divider()
    st.markdown("#### 🔎 내 주문 조회")
    q_id = st.number_input("주문번호", min_value=0, step=1,
                           value=int(st.session_state.get("last_pdf_order_id", 0) or 0), key="pdf_lookup_id")
    q_phone = st.text_input("주문 시 연락처", key="pdf_lookup_phone")
    if st.button("주문 조회하기"):
        order = get_pdf_order(int(q_id)) if q_id else None
        if order and re.sub(r"\D", "", q_phone) == re.sub(r"\D", "", order["phone"] or ""):
            st.write(f"**{order['name']}님** · 총운 PDF {int(order['price']):,}원 · 상태: **{order['status']}**")
        else:
            st.warning("주문번호와 연락처가 일치하는 주문을 찾지 못했습니다.")


def page_admin():
    nav_bar()
    st.markdown("### 🛠️ 관리자 설정")
    st.caption("이 페이지는 관리자 전용입니다. 관리자 메일 설정, 고객 구독/전자책 락 해제 및 비밀번호 관리, API 키 및 지식베이스를 관리할 수 있습니다.")

    st.markdown("#### 👤 관리자 인증")
    with st.form("admin_login_form"):
        email_in = st.text_input("관리자 이메일", value=st.session_state.get("email", ""), placeholder=PURCHASE_CONTACT_EMAIL)
        login_btn = st.form_submit_button("관리자 계정 확인", use_container_width=True)
    if login_btn:
        st.session_state.email = (email_in or "").strip().lower()
        check_admin(st.session_state.email)
        st.rerun()

    if st.session_state.get("is_admin"):
        st.success(f"✅ 관리자 권한이 확인되었습니다. ({st.session_state.email})")
    else:
        st.session_state["admin_pin_ok"] = False
        st.warning("⚠️ 등록된 관리자 이메일을 입력해주세요.")
        return

    # --- 2단계 인증: 6자리 비밀번호 ---
    if not st.session_state.get("admin_pin_ok"):
        st.markdown("#### 🔐 2단계 인증")
        st.caption("관리자 비밀번호 6자리를 입력해야 통계·예약 관리가 보입니다.")
        with st.form("admin_pin_form"):
            pin_in = st.text_input("관리자 비밀번호 6자리", type="password", max_chars=6, placeholder="6자리 숫자")
            pin_btn = st.form_submit_button("확인", use_container_width=True)
        if pin_btn:
            if verify_admin_pin(pin_in):
                st.session_state["admin_pin_ok"] = True
                st.session_state["admin_pin_fails"] = 0
                st.rerun()
            else:
                st.session_state["admin_pin_fails"] = int(st.session_state.get("admin_pin_fails", 0)) + 1
                st.error("비밀번호가 맞지 않습니다. 6자리 숫자를 다시 확인해 주세요.")
        return
    if st.button("🔒 관리자 잠그기", key="admin_lock_btn"):
        st.session_state["admin_pin_ok"] = False
        st.rerun()

    # --- 관리자 비밀번호 변경 ---
    with st.expander("🔑 관리자 비밀번호 변경"):
        st.caption("현재 비밀번호와 새 6자리 비밀번호를 입력하면 바로 바뀌고, 자동으로 영구 저장됩니다.")
        with st.form("admin_pin_change_form"):
            cur_pin = st.text_input("현재 비밀번호 6자리", type="password", max_chars=6, placeholder="현재 6자리 숫자")
            new_pin = st.text_input("새 비밀번호 6자리", type="password", max_chars=6, placeholder="새 6자리 숫자")
            new_pin2 = st.text_input("새 비밀번호 확인", type="password", max_chars=6, placeholder="새 번호를 한 번 더")
            change_btn = st.form_submit_button("비밀번호 변경", use_container_width=True)
        if change_btn:
            if (new_pin or "").strip() != (new_pin2 or "").strip():
                st.error("새 비밀번호와 확인 입력이 서로 다릅니다.")
            else:
                _ok, _msg, _rec = change_admin_pin(cur_pin, new_pin)
                if _ok:
                    st.session_state["admin_pin_changed_rec"] = _rec
                    st.success(_msg + " 다음 로그인부터 새 번호를 사용하세요.")
                else:
                    st.error(_msg)
        if st.session_state.get("admin_pin_changed_rec"):
            st.success("✅ 새 비밀번호가 자동으로 영구 저장됩니다. 사이트를 다시 배포해도 그대로 유지됩니다.")

    st.markdown("#### 📩 구독 요청 승인")
    for _r in list_subscription_requests():
        st.write(f"#{_r['id']} {_r['created_at']} · {_r['email']} · {_r['plan']} · {_r['name']} · {_r['phone']} · {_r['memo']} · 상태: {_r['status']} · 필수동의 {_r.get('privacy_consent_at') or '기록 없음'} · 마케팅 이메일 {'동의' if _r.get('marketing_email_consent') else '미동의'}/문자 {'동의' if _r.get('marketing_sms_consent') else '미동의'}")
        if _r['status'] == '대기' and _r['plan'] in ('PLUS', 'PRO'):
            if st.button(f"승인 #{_r['id']}", key=f"approve_req_{_r['id']}"):
                approve_subscription_request(_r['id'], _r['email'], _r['plan'])
                st.success("승인 완료"); st.rerun()

    # --- 방문자·이용 통계 ---
    st.divider()
    st.markdown("#### 📊 방문자 · 이용 통계")
    try:
        _conn = _get_conn()
        _today = _today_str()
        _v_today = _conn.execute("SELECT COUNT(*) FROM visits WHERE visit_date=?", (_today,)).fetchone()[0]
        _v_total = _conn.execute("SELECT COUNT(*) FROM visits").fetchone()[0]
        _v_7 = _conn.execute("SELECT visit_date, COUNT(*) FROM visits GROUP BY visit_date ORDER BY visit_date DESC LIMIT 7").fetchall()
        _users = _conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        _members = _conn.execute(
            "SELECT COUNT(*) FROM users WHERE COALESCE(joined_at,'')<>'' "
            "AND COALESCE(privacy_consent_at,'')<>'' AND COALESCE(password_hash,'')<>''"
        ).fetchone()[0]
        _marketing_members = _conn.execute(
            "SELECT COUNT(*) FROM users WHERE COALESCE(joined_at,'')<>'' "
            "AND COALESCE(privacy_consent_at,'')<>'' AND COALESCE(password_hash,'')<>'' "
            "AND COALESCE(marketing_consent,0)=1"
        ).fetchone()[0]
        _res = _conn.execute("SELECT COUNT(*) FROM reservations").fetchone()[0]
        _pdf = _conn.execute("SELECT COUNT(*) FROM pdf_orders").fetchone()[0]
        st.write(f"오늘 방문 {_v_today} · 전체 방문 {_v_total} · 가입 완료 회원 {_members}명 · 예약 {_res}건 · 총운 PDF 주문 {_pdf}건")
        st.caption(
            f"회원 기준: 이메일·비밀번호 등록과 개인정보 수집·이용 필수 동의를 마친 가입 완료 계정만 셉니다. "
            f"단순 이메일 조회·예약·주문으로 생긴 계정 기록은 전체 {_users}건 중 회원 수에서 제외됩니다. "
            f"마케팅 활용 가능 회원은 별도 동의한 {_marketing_members}명뿐입니다."
        )
        _marketing_rows = list_marketing_members()
        with st.expander(f"📣 마케팅 동의 회원만 보기 ({len(_marketing_rows)}명)"):
            st.caption("아래 목록은 가입 완료 + 개인정보 필수 동의 + 마케팅 수신 동의를 유지한 회원만 포함합니다. 미동의·철회 회원은 마케팅에 활용하지 않습니다.")
            if not _marketing_rows:
                st.caption("현재 마케팅 동의 회원이 없습니다.")
            for _mr in _marketing_rows:
                st.write(f"· {_mr.get('member_name') or '-'} · {_mr.get('email') or '-'} · {_mr.get('member_phone') or '-'} · 가입 {_mr.get('joined_at') or '-'} · 마케팅 이메일 {'동의' if _mr.get('marketing_email_consent') else '미동의'} · 문자 {'동의' if _mr.get('marketing_sms_consent') else '미동의'} · 동의 {_mr.get('marketing_consent_at') or '-'}")
            if _marketing_rows:
                _csv_lines = ["email,name,phone,joined_at,marketing_email_consent,marketing_sms_consent,marketing_consent_at"]
                for _mr in _marketing_rows:
                    _vals = [str(_mr.get(k) or "").replace('"', '""') for k in ("email", "member_name", "member_phone", "joined_at", "marketing_email_consent", "marketing_sms_consent", "marketing_consent_at")]
                    _csv_lines.append(",".join(f'"{v}"' for v in _vals))
                st.download_button(
                    "마케팅 동의 회원 CSV 다운로드",
                    data="\n".join(_csv_lines).encode("utf-8-sig"),
                    file_name="nawoon-marketing-consent-members.csv",
                    mime="text/csv",
                    key="admin_marketing_csv",
                )
        for _d, _n in _v_7:
            st.caption(f"{_d}: {_n} 방문")

        # --- 유입 출처 분석 ---
        _ensure_analytics_tables(_conn)
        st.markdown("##### 🔗 어디서 왔나요? (유입 출처)")
        _src_rows = _conn.execute(
            "SELECT COALESCE(NULLIF(source, ''), '기록 전 방문') AS src, COUNT(*) AS n,"
            " SUM(CASE WHEN visit_date=? THEN 1 ELSE 0 END) AS today_n"
            " FROM visits GROUP BY src ORDER BY n DESC",
            (_today,),
        ).fetchall()
        if _src_rows:
            for _src, _n, _tn in _src_rows:
                _pct = (_n / _v_total * 100) if _v_total else 0
                st.write(f"· **{_src}** — 전체 {_n}회 ({_pct:.0f}%) · 오늘 {_tn or 0}회")
        else:
            st.caption("아직 유입 기록이 없습니다.")
        st.caption("홍보 링크에 ?utm_source=instagram 처럼 붙이면 출처가 정확히 잡힙니다. 이름·연락처·IP 원문은 저장하지 않습니다.")

        # --- 페이지별 체류 분석 ---
        st.markdown("##### ⏱️ 어디에 오래 머물렀나요? (페이지별 체류)")
        _page_rows = _conn.execute(
            "SELECT tab, COUNT(*) AS views,"
            " AVG(CASE WHEN duration_sec > 0 THEN duration_sec END) AS avg_sec,"
            " SUM(duration_sec) AS total_sec,"
            " SUM(CASE WHEN visit_date=? THEN 1 ELSE 0 END) AS today_views"
            " FROM page_views GROUP BY tab ORDER BY total_sec DESC, views DESC",
            (_today,),
        ).fetchall()
        if _page_rows:
            for _tab, _views, _avg, _total_sec, _tviews in _page_rows:
                _label = PAGE_LABELS.get(_tab, _tab or "알 수 없음")
                _avg_txt = f"{_avg:.0f}초" if _avg else "측정 중"
                _total_txt = f"{(_total_sec or 0) / 60:.1f}분" if (_total_sec or 0) >= 60 else f"{(_total_sec or 0):.0f}초"
                st.write(f"· **{_label}** — 방문 {_views}회 (오늘 {_tviews or 0}회) · 평균 체류 {_avg_txt} · 총 체류 {_total_txt}")
            st.caption("체류 시간은 페이지 진입부터 다음 페이지로 넘어가거나 마지막으로 화면을 조작한 때까지의 추정값입니다.")
        else:
            st.caption("아직 페이지 체류 기록이 없습니다. 배포 후 방문부터 쌓입니다.")
        # --- 유입 출처별 퍼널: 인원 · 체류 · 구독/전자책/예약 전환 ---
        st.markdown("##### 🎯 어디서 온 사람이 구독·전자책으로 이어지나요? (출처별 퍼널)")
        _conn.execute(
            "CREATE TABLE IF NOT EXISTS conversion_events ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, event_date TEXT, event_type TEXT, "
            "detail TEXT DEFAULT '', source TEXT DEFAULT '', session_hash TEXT DEFAULT '', "
            "created_at TEXT DEFAULT '')"
        )
        _funnel_rows = _conn.execute(
            "SELECT COALESCE(NULLIF(v.source, ''), '기록 전 방문') AS src,"
            " COUNT(*) AS visits,"
            " COUNT(DISTINCT NULLIF(v.session_hash, '')) AS people,"
            " (SELECT AVG(CASE WHEN p.duration_sec > 0 THEN p.duration_sec END)"
            "    FROM page_views p WHERE COALESCE(NULLIF(p.source, ''), '기록 전 방문') = COALESCE(NULLIF(v.source, ''), '기록 전 방문')) AS avg_dwell,"
            " (SELECT COUNT(*) FROM conversion_events e"
            "    WHERE COALESCE(NULLIF(e.source, ''), '기록 전 방문') = COALESCE(NULLIF(v.source, ''), '기록 전 방문') AND e.event_type = '구독 신청') AS subs,"
            " (SELECT COUNT(*) FROM conversion_events e"
            "    WHERE COALESCE(NULLIF(e.source, ''), '기록 전 방문') = COALESCE(NULLIF(v.source, ''), '기록 전 방문') AND e.event_type = '전자책 구입') AS ebooks,"
            " (SELECT COUNT(*) FROM conversion_events e"
            "    WHERE COALESCE(NULLIF(e.source, ''), '기록 전 방문') = COALESCE(NULLIF(v.source, ''), '기록 전 방문') AND e.event_type = '상담 예약') AS reserves,"
            " (SELECT COUNT(*) FROM conversion_events e"
            "    WHERE COALESCE(NULLIF(e.source, ''), '기록 전 방문') = COALESCE(NULLIF(v.source, ''), '기록 전 방문') AND e.event_type = '총운 PDF 주문') AS pdfs"
            " FROM visits v GROUP BY src ORDER BY visits DESC"
        ).fetchall()
        if _funnel_rows:
            for _src, _visits, _people, _avg_dwell, _subs, _ebooks, _reserves, _pdfs in _funnel_rows:
                _conv = (_subs or 0) + (_ebooks or 0) + (_reserves or 0) + (_pdfs or 0)
                _rate = (_conv / _people * 100) if _people else 0
                _dwell_txt = f"{_avg_dwell:.0f}초" if _avg_dwell else "측정 중"
                st.write(
                    f"· **{_src}** — 방문 {_visits}회 · 인원 약 {_people or 0}명 · 평균 체류 {_dwell_txt} · "
                    f"구독 신청 {_subs or 0} · 전자책 {_ebooks or 0} · 상담 예약 {_reserves or 0} · "
                    f"총운 PDF {_pdfs or 0} · 전환율 {_rate:.1f}%"
                )
            st.caption("인원은 세션 기준 추정입니다. 전환은 이 기능 배포 후 신청·주문부터 출처와 함께 쌓입니다. 이름·연락처는 전환 기록에 저장하지 않습니다.")
        else:
            st.caption("아직 퍼널 기록이 없습니다.")
        _conn.execute(
            "CREATE TABLE IF NOT EXISTS answer_feedback ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, rating TEXT, question TEXT, "
            "pillars TEXT DEFAULT '', created_at TEXT DEFAULT '')"
        )
        _fb = dict(_conn.execute(
            "SELECT rating, COUNT(*) FROM answer_feedback GROUP BY rating"
        ).fetchall())
        st.write(
            f"상담 답 만족도 · 도움됨 {_fb.get('도움됨', 0)} · "
            f"아쉬움 {_fb.get('아쉬움', 0)} · 더 깊이 {_fb.get('더깊이', 0)}"
        )
        _fb_recent = _conn.execute(
            "SELECT created_at, rating, question, pillars FROM answer_feedback "
            "WHERE rating IN ('아쉬움', '더깊이') ORDER BY id DESC LIMIT 10"
        ).fetchall()
        for _fr in _fb_recent:
            st.caption(f"{_fr[0]} · {_fr[1]} · {_fr[3]} · Q. {_fr[2]}")
    except Exception as _e:
        st.caption(f"통계 조회 실패: {_e}")

    # --- 상담 예약 관리 ---
    st.divider()
    st.markdown("#### 📞 상담 예약 관리 (입금 순 확정)")
    _reservations = list_reservations()
    _now = _now_kst()
    for _r in _reservations:
        _start = _res_start(_r)
        if _r["status"] == "예약확정" and _start and _now <= _start <= _now + timedelta(hours=24):
            st.warning(f"⏰ 임박 예약: #{_r['id']} {_r['name']}님 {_r['reserve_date']} {str(_r['reserve_time'])[:5]} {_r['consult_type']}")
    if not _reservations:
        st.caption("접수된 예약이 없습니다.")
    for _r in _reservations:
        st.write(
            f"#{_r['id']} {_r['reserve_date']} {str(_r['reserve_time'])[:5]} · {_r['name']} · {_r['phone']} · {_r['email']} · "
            f"{_r['consult_type']} · {int(_r['price']):,}원"
            + (f" · ⭐ 회원 우선 · 할인 {int(_r.get('discount_amount') or 0):,}원" if int(_r.get('is_member') or 0) else "")
            + f" · 상태: **{_r['status']}** · 접수 {_r['created_at']} · 메모: {_r['memo']}"
        )
        _cols = st.columns(4)
        if _r["status"] in ("입금대기", "입금확인"):
            if _cols[0].button(f"입금확인·확정 #{_r['id']}", key=f"res_confirm_{_r['id']}"):
                _ok, _msg = confirm_reservation(_r["id"])
                (st.success if _ok else st.warning)(_msg); st.rerun()
        if _r["status"] == "예약확정":
            _cols[1].download_button(f"일정 .ics #{_r['id']}", data=make_reservation_ics(_r),
                                     file_name=f"nawoon-reservation-{_r['id']}.ics", mime="text/calendar",
                                     key=f"res_ics_{_r['id']}")
            if _cols[2].button(f"완료 #{_r['id']}", key=f"res_done_{_r['id']}"):
                update_reservation_status(_r["id"], "완료"); st.rerun()
        if _r["status"] not in ("완료", "취소"):
            if _cols[3].button(f"취소 #{_r['id']}", key=f"res_cancel_{_r['id']}"):
                update_reservation_status(_r["id"], "취소"); st.rerun()
    st.markdown("##### 📨 확정 메일·문자 발송 로그")
    _logs = list_notification_logs()
    if not _logs:
        st.caption("발송 로그가 없습니다. SMTP/Solapi 환경변수가 없으면 '발송대기'로 기록됩니다.")
    for _l in _logs:
        st.write(f"{_l['created_at']} · 예약 #{_l['reservation_id']} · {_l['channel']} → {_l['target']} · {_l['status']} · {_l['detail']}")

    # --- 총운 PDF 주문 관리 ---
    st.divider()
    st.markdown("#### 📄 총운 PDF 주문 관리 (20,000원)")
    _pdf_orders = list_pdf_orders()
    if not _pdf_orders:
        st.caption("접수된 총운 PDF 주문이 없습니다.")
    for _o in _pdf_orders:
        st.write(
            f"#{_o['id']} {_o['name']} · {_o['phone']} · {_o['email']} · {_o['birth_date']} {_o['birth_time']} · {_o['gender']} · "
            f"{int(_o['price']):,}원 · 상태: **{_o['status']}** · 접수 {_o['created_at']} · 고민: {_o['concern']}"
        )
        _pcols = st.columns(3)
        if _o["status"] in ("입금대기", "입금확인"):
            if _pcols[0].button(f"입금확인·PDF 생성·발송 #{_o['id']}", key=f"pdf_confirm_{_o['id']}"):
                _ok, _msg = confirm_pdf_order(_o["id"])
                (st.success if _ok else st.warning)(_msg); st.rerun()
        try:
            _pcols[1].download_button(f"PDF 다운로드 #{_o['id']}", data=generate_pdf_bytes(_o),
                                      file_name=f"nawoon-total-{_o['id']}.pdf", mime="application/pdf",
                                      key=f"pdf_dl_{_o['id']}")
        except Exception as _e:
            _pcols[1].caption(f"PDF 생성 오류: {_e}")
        if _o["status"] not in ("발송완료", "취소"):
            if _pcols[2].button(f"취소 #{_o['id']}", key=f"pdf_cancel_{_o['id']}"):
                update_pdf_order_status(_o["id"], "취소"); st.rerun()
    st.markdown("##### 📨 총운 PDF 발송 로그")
    _plogs = list_pdf_notification_logs()
    if not _plogs:
        st.caption("발송 로그가 없습니다. SMTP/Solapi 환경변수가 없으면 '발송대기'로 기록됩니다.")
    for _l in _plogs:
        st.write(f"{_l['created_at']} · 주문 #{_l['pdf_order_id']} · {_l['channel']} → {_l['target']} · {_l['status']} · {_l['detail']}")

    st.divider()
    st.markdown("#### 🛡️ 관리자 메일 설정")
    current_admins_str = ", ".join(get_admin_emails())
    new_admin_str = st.text_area(
        "관리자 이메일 목록 (쉼표 또는 줄바꿈으로 구분)",
        value=current_admins_str,
        height=70,
    )
    if st.button("관리자 메일 설정 저장", use_container_width=True):
        updated = set_admin_emails(new_admin_str)
        check_admin(st.session_state.email)
        st.success(f"✅ 관리자 메일이 저장되었습니다: {', '.join(updated)}")
        st.rerun()

    st.divider()
    st.markdown("#### 🔓 구독료 지불 고객 메일 락 해제 · 비밀번호 · 구독 해지 관리")
    target_cust_email = st.text_input("고객 이메일 주소", placeholder="customer@example.com", key="admin_cust_email")
    target_tier = st.selectbox("부여할 구독 등급 (FREE 선택 시 구독 해지)", ["FREE", "PLUS", "PRO"], index=1, key="admin_cust_tier")
    cust_init_pw = st.text_input(
        "고객 전용 비밀번호 설정/변경 (비워두면 기존 비밀번호 유지)",
        type="password",
        placeholder="예: 1234 또는 고객에게 안내할 비밀번호",
        key="admin_cust_pw",
    )
    clear_cust_pw = st.checkbox("고객 비밀번호 초기화(삭제)", value=False, key="admin_clear_pw")
    unlock_eb1 = st.checkbox("전자책.pdf (1,000원) 전페이지 열람 허용", value=True, key="admin_eb1")
    unlock_eb2 = st.checkbox("전자책-1.pdf (5,000원) 전페이지 열람 허용", value=True, key="admin_eb2")
    reset_cnt = st.checkbox("오늘 채팅 사용 횟수 0으로 초기화", value=True, key="admin_reset_cnt")

    if st.button("고객 메일 구독/전자책/비밀번호 설정 적용", type="primary", use_container_width=True):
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
            set_user_subscription(norm_c, target_tier, unlock_ebooks=eb_list, clear_ebooks=(len(eb_list) == 0))

            if clear_cust_pw:
                set_user_password(norm_c, "")
            elif (cust_init_pw or "").strip():
                set_user_password(norm_c, cust_init_pw)

            if reset_cnt:
                conn = _get_conn()
                c = conn.cursor()
                c.execute("UPDATE users SET usage_count=0, last_usage_date=? WHERE email=?", (_today_str(), norm_c))
                conn.commit()
                conn.close()

            pw_status_msg = "비밀번호 초기화됨" if clear_cust_pw else ("비밀번호 설정됨" if (cust_init_pw or "").strip() else "기존 비밀번호 유지")
            st.success(f"✅ {norm_c} 계정에 [{target_tier}] 등급, 전자책 권한({', '.join(eb_list) if eb_list else '없음'}), {pw_status_msg}이 적용되었습니다.")

    st.divider()
    st.markdown("#### 🔑 API 및 지식베이스 설정")
    saved_key = st.session_state.get("api_key", "")
    api_key_input = st.text_input("Google Gemini API Key", value=saved_key, type="password", help="없으면 전자책 직접 참조 모드로 작동합니다.")
    if api_key_input != saved_key:
        st.session_state.api_key = api_key_input.strip()

    uploaded_pdf = st.file_uploader("전자책 PDF 업로드 (파일 변경 시 자동 재학습)", type=["pdf"], accept_multiple_files=True)
    if uploaded_pdf:
        for i, pdf in enumerate(uploaded_pdf):
            target_name = "전자책.pdf" if i == 0 else "전자책-1.pdf"
            with open(target_name, "wb") as f:
                f.write(pdf.getbuffer())

        _system_delete("merged_pdf_hash")
        st.success("PDF 업로드 완료. 페이지를 새로고침하면 재학습이 시작됩니다.")
        st.rerun()


# ==========================================
# [7] 메인 실행
# ==========================================
def main():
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
        "member": page_member,
        "ebook": page_ebook,
        "admin": page_admin,
        "reserve": page_reserve,
        "pdf": page_pdf_order,
        "top7": page_top7,
        "tti2027": page_tti2027,
        "5way": page_5way,
        "games": page_games,
        "theater": page_theater,
        "diary": page_diary,
        "coupang": page_coupang_hub,
        "pro": page_pro,
        "newsletter": page_newsletter,
    }
    # 토스페이먼츠 결제 성공 콜백으로 예약 자동 확정 (orderId=RES-...)
    try:
        _qp = {k: st.query_params.get(k) for k in ("orderId", "amount", "paymentKey")}
        if _qp.get("orderId"):
            _result = handle_toss_payment_success(_qp)
            if _result:
                _ok, _msg = _result
                (st.success if _ok else st.warning)(_msg)
    except Exception:
        pass
    track_page_view(st.session_state.page)
    if st.session_state.page == "home":
        render_coupang_products_banner()
    routes.get(st.session_state.page, page_home)()
    # 전 페이지 공통 고지 푸터 (관리자 화면은 제외)
    if st.session_state.page != "admin":
        render_coupang_travel_section()
        render_site_footer()


if __name__ == "__main__":
    main()
