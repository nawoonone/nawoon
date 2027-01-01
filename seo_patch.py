# -*- coding: utf-8 -*-
"""Streamlit 초기 HTML(index.html)에 검색용 제목·메타를 주입한다.

Streamlit 기본 index.html은 제목이 "Streamlit"이고 설명이 없어
검색엔진·소셜 카드가 사이트를 알아보지 못한다. 서버 시작 전에
설치된 streamlit 패키지의 static/index.html을 한 번 고쳐 둔다.
실패해도 서버 시작을 막지 않는다.
"""
import os
import re
import sys

TITLE = "나운명리 | 29년 사주·명리 상담과 2027 운세"
DESCRIPTION = (
    "29년 실전 상담 경력의 나운명리. 사주 풀이와 오늘의 운세, "
    "2027 정미년 총운·띠별 운세, 큰일 날짜 비교와 인생주기 그래프를 "
    "무료로 확인하고 상담을 예약하세요."
)
SITE_URL = "https://nawoon.onrender.com/"
# SNS(페이스북·스레드·카카오)가 SVG를 깨뜨려 PNG 1200x630을 쓴다.
OG_IMAGE = "https://nawoon.onrender.com/app/static/og-image.png"
OG_IMAGE_WIDTH = "1200"
OG_IMAGE_HEIGHT = "630"
OG_IMAGE_ALT = "나운명리 — 29년 사주·명리 상담과 2027 운세"
# Google Search Console 소유권 확인 파일. Streamlit 정적 폴더에 넣으면
# https://nawoon.onrender.com/google4edfa3d256291789.html 로 응답한다.
GOOGLE_VERIFICATION_FILE = "google4edfa3d256291789.html"
GOOGLE_VERIFICATION_CONTENT = (
    "google-site-verification: google4edfa3d256291789.html"
)
# robots.txt·sitemap.xml 도 Streamlit static 폴더에 넣으면 루트
# (/robots.txt, /sitemap.xml)로 서빙된다. (구글 확인 파일과 같은 방식)
# 원본은 저장소 static/ 폴더에 있는 파일을 그대로 복사한다.
ROOT_SEO_FILES = ("robots.txt", "sitemap.xml")

META = f"""<title>{TITLE}</title>
    <meta name="description" content="{DESCRIPTION}" />
    <meta name="naver-site-verification" content="7d7fe2876c567f523c27e3a21e9382e6722ad00d" />
    <meta name="keywords" content="사주, 명리, 운세, 2027 운세, 신년운세, 띠별 운세, 사주 상담, 나운명리, 택일, 궁합" />
    <link rel="canonical" href="{SITE_URL}" />
    <meta property="og:type" content="website" />
    <meta property="og:site_name" content="나운명리" />
    <meta property="og:title" content="{TITLE}" />
    <meta property="og:description" content="{DESCRIPTION}" />
    <meta property="og:url" content="{SITE_URL}" />
    <meta property="og:image" content="{OG_IMAGE}" />
    <meta property="og:image:type" content="image/png" />
    <meta property="og:image:width" content="{OG_IMAGE_WIDTH}" />
    <meta property="og:image:height" content="{OG_IMAGE_HEIGHT}" />
    <meta property="og:image:alt" content="{OG_IMAGE_ALT}" />
    <meta property="og:locale" content="ko_KR" />
    <meta name="twitter:card" content="summary_large_image" />
    <meta name="twitter:title" content="{TITLE}" />
    <meta name="twitter:description" content="{DESCRIPTION}" />
    <meta name="twitter:image" content="{OG_IMAGE}" />
    <meta name="twitter:image:alt" content="{OG_IMAGE_ALT}" />
    <script type="application/ld+json">{{"@context":"https://schema.org","@type":"WebSite","name":"나운명리","url":"{SITE_URL}","description":"{DESCRIPTION}","inLanguage":"ko"}}</script>"""

NOSCRIPT_MARKER = 'id="nawoon-seo-noscript"'
# Streamlit index.html에는 이미 영문 <noscript>가 있다. 그래서 "<noscript>가 없을 때만"
# 넣던 예전 조건에는 걸리지 않아 한국어 본문이 0자였다. 기존 것을 건드리지 않고
# 별도 <noscript id="nawoon-seo-noscript">를 <body> 바로 뒤에 항상 넣는다.
NOSCRIPT = """<noscript id="nawoon-seo-noscript">
      <h1>나운명리 | 29년 사주·명리 상담과 2027 운세</h1>
      <p>29년 실전 상담 경력의 나운명리입니다. 사주 풀이와 오늘의 운세,
      2027 정미년(丁未年) 총운과 띠별 운세, 큰일 날짜 비교, 인생주기 그래프를
      무료로 확인하고 1:1 사주 상담을 예약할 수 있습니다.</p>
      <p>무료 앱으로 바로 보기: <a href="https://nawoonone.github.io/nawoon-app/">나운명리 2027 신년운세 무료 앱</a></p>
      <ul>
        <li><a href="https://nawoon.onrender.com/">나운명리 — 사주 풀이와 오늘의 운세</a></li>
        <li><a href="https://nawoon.onrender.com/app/static/bigday.html">큰일 날짜 3개 비교 (택일)</a></li>
        <li><a href="https://nawoon.onrender.com/app/static/lifegraph.html">인생주기 그래프</a></li>
        <li><a href="https://nawoon.onrender.com/app/static/english.html">미아 영어 — 무료 영어 회화</a></li>
      </ul>
      <p>나운명리 · 사주 풀이와 오늘의 운세는 29년 실전 사례와 AI가 정리한
      참고·재미 콘텐츠이며, 확정된 미래나 결과를 보장하지 않습니다.</p>
    </noscript>
    """


def patch(index_path):
    with open(index_path, encoding="utf-8") as f:
        html = f.read()
    changed = False
    if "나운명리 | 29년" not in html:
        html = re.sub(r"<title>.*?</title>", META, html, count=1, flags=re.S)
        html = html.replace('<html lang="en">', '<html lang="ko">', 1)
        changed = True
    if "naver-site-verification" not in html:
        html = html.replace("</head>", '    <meta name="naver-site-verification" content="7d7fe2876c567f523c27e3a21e9382e6722ad00d" />\n  </head>', 1)
        changed = True
    if NOSCRIPT_MARKER not in html:
        if "<body>" in html:
            html = html.replace("<body>", "<body>\n    " + NOSCRIPT, 1)
        else:
            html = html.replace("</body>", NOSCRIPT + "\n  </body>", 1)
        changed = True
    if changed:
        with open(index_path, "w", encoding="utf-8") as f:
            f.write(html)
    return changed


def write_google_verification(static_dir):
    path = os.path.join(static_dir, GOOGLE_VERIFICATION_FILE)
    with open(path, "w", encoding="utf-8") as f:
        f.write(GOOGLE_VERIFICATION_CONTENT)
    return path


def write_root_seo_files(static_dir):
    src_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
    written = []
    for name in ROOT_SEO_FILES:
        src = os.path.join(src_dir, name)
        if not os.path.isfile(src):
            continue
        with open(src, encoding="utf-8") as f:
            content = f.read()
        dst = os.path.join(static_dir, name)
        with open(dst, "w", encoding="utf-8") as f:
            f.write(content)
        written.append(dst)
    return written


def main():
    try:
        import streamlit

        static_dir = os.path.join(os.path.dirname(streamlit.__file__), "static")
        index_path = os.path.join(static_dir, "index.html")
        changed = patch(index_path)
        verification_path = write_google_verification(static_dir)
        root_seo = write_root_seo_files(static_dir)
        print(f"seo_patch: {'patched' if changed else 'already ok'} {index_path}")
        print(f"seo_patch: google verification {verification_path}")
        print(f"seo_patch: root seo files {root_seo}")
    except Exception as exc:  # 서버 시작을 막지 않는다
        print(f"seo_patch skipped: {exc}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
