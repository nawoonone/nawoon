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
OG_IMAGE = "https://nawoon.onrender.com/app/static/og-image.svg"
# Google Search Console 소유권 확인 파일. Streamlit 정적 폴더에 넣으면
# https://nawoon.onrender.com/google4edfa3d256291789.html 로 응답한다.
GOOGLE_VERIFICATION_FILE = "google4edfa3d256291789.html"
GOOGLE_VERIFICATION_CONTENT = (
    "google-site-verification: google4edfa3d256291789.html"
)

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
    <meta property="og:locale" content="ko_KR" />
    <meta name="twitter:card" content="summary_large_image" />
    <meta name="twitter:title" content="{TITLE}" />
    <meta name="twitter:description" content="{DESCRIPTION}" />
    <meta name="twitter:image" content="{OG_IMAGE}" />
    <script type="application/ld+json">{{"@context":"https://schema.org","@type":"WebSite","name":"나운명리","url":"{SITE_URL}","description":"{DESCRIPTION}","inLanguage":"ko"}}</script>"""

NOSCRIPT = """<noscript>
      <h1>나운명리 | 29년 사주·명리 상담과 2027 운세</h1>
      <p>29년 실전 상담 경력의 나운명리입니다. 사주 풀이와 오늘의 운세,
      2027 정미년 총운과 띠별 운세를 확인하고 상담을 예약할 수 있습니다.</p>
      <ul>
        <li><a href="https://nawoon.onrender.com/">사주 풀이와 오늘의 운세</a></li>
        <li><a href="https://nawoon.onrender.com/app/static/bigday.html">큰일 날짜 3개 비교</a></li>
        <li><a href="https://nawoon.onrender.com/app/static/lifegraph.html">인생주기 그래프</a></li>
      </ul>
      <p>나운명리 · 사주 풀이와 오늘의 운세는 29년 실전 사례와 AI가 정리한
      참고·재미 콘텐츠이며, 확정된 미래나 결과를 보장하지 않습니다.</p>
    </noscript>
    """


def patch(index_path):
    with open(index_path, encoding="utf-8") as f:
        html = f.read()
    if "나운명리 | 29년" in html and "naver-site-verification" in html:
        return False
    if "나운명리 | 29년" in html:
        html = html.replace("</head>", '    <meta name="naver-site-verification" content="7d7fe2876c567f523c27e3a21e9382e6722ad00d" />\n  </head>', 1)
        with open(index_path, "w", encoding="utf-8") as f:
            f.write(html)
        return True
    html = re.sub(r"<title>.*?</title>", META, html, count=1, flags=re.S)
    html = html.replace('<html lang="en">', '<html lang="ko">', 1)
    if "<noscript>" not in html:
        html = html.replace("<body>", "<body>\n    " + NOSCRIPT, 1)
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(html)
    return True


def write_google_verification(static_dir):
    path = os.path.join(static_dir, GOOGLE_VERIFICATION_FILE)
    with open(path, "w", encoding="utf-8") as f:
        f.write(GOOGLE_VERIFICATION_CONTENT)
    return path


def main():
    try:
        import streamlit

        static_dir = os.path.join(os.path.dirname(streamlit.__file__), "static")
        index_path = os.path.join(static_dir, "index.html")
        changed = patch(index_path)
        verification_path = write_google_verification(static_dir)
        print(f"seo_patch: {'patched' if changed else 'already ok'} {index_path}")
        print(f"seo_patch: google verification {verification_path}")
    except Exception as exc:  # 서버 시작을 막지 않는다
        print(f"seo_patch skipped: {exc}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
