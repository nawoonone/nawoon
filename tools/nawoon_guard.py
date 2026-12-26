# -*- coding: utf-8 -*-
"""나운명리 사이트 자동 검수 (GitHub Actions `nawoon-guard` 에서 실행).

1) 덮어쓰기 방지: 낡은 사본으로 app.py 를 덮어써 v3 5대 통합 풀이·라운지가 삭제되는 사고
   (2026-12-26 e8d32e4, 96e7e48) 재발 방지 — 필수 모듈·기능·줄 수 확인.
2) 개인정보 비노출: 첫 화면·푸터에 전화번호·계좌번호·실명(대표명 포함) 0건.
로컬에서도 `python tools/nawoon_guard.py` 로 그대로 실행한다.
"""
import pathlib as P
import re
import sys

e = []
app = P.Path('app.py').read_text(encoding='utf-8')
lg = P.Path('nawoon_lounge.py').read_text(encoding='utf-8')

# 1) 덮어쓰기 방지 가드 -----------------------------------------------------
for k in ['import nawoon_lounge as _lounge', 'import nawoon_engine_5way as _eng5', 'def page_5way(',
          'def nav_bar(', 'fiveway_v3_html', 'fiveway_gaewoon_html', 'fiveway_integrated_html', 'st.tabs(',
          '_lounge.ACCENT_CSS', 'FIX_CSS_20261226', 'nawoon-bottom-nav', 'nawoon-sticky-cta']:
    if k not in app:
        e.append('app.py 필수 코드 누락: ' + k)
if len(app.splitlines()) < 8000:
    e.append('app.py 줄 수 비정상 축소 (%d) — 덮어쓰기 의심' % len(app.splitlines()))
for f, n in {'nawoon_lounge.py': 1500, 'nawoon_engine_5way.py': 800, 'nawoon_v3.py': 400, 'nawoon_v3_data.py': 400}.items():
    p = P.Path(f)
    if (not p.exists()) or len(p.read_text(encoding='utf-8').splitlines()) < n:
        e.append('필수 모듈 누락/축소: ' + f)
for k in ['v3-hero', 'v3-badge', 'fw-ivory', 'fw-expert', 'fiveway_v3_html', 'fiveway_gaewoon_html',
          'fiveway_integrated_html', 'fiveway_system_html', 'KMONG_GIG_ILJU', 'viral_share_html', 'gaewoon', 'shinsal']:
    if k not in lg:
        e.append('nawoon_lounge.py 필수 기능 누락: ' + k)

# 2) 개인정보 노출 가드 -----------------------------------------------------
PH = re.compile(r'01[016789][-.\s]?\d{3,4}[-.\s]?\d{4}')
AC = re.compile(r'\b\d{4}-\d{2}-\d{6}\b')
NM = re.compile(r'김순자|김종섭|대표\s*김')
S = re.compile(r'(?<![\w@])01[016789][-.\s]\d{3,4}[-.\s]\d{4}(?!\w)')


def body(src, name):
    m = re.search(r'^def %s\(.*?\):\n(.*?)(?=^\S)' % name, src, re.S | re.M)
    return m.group(1) if m else ''


for label, b in [('render_site_footer', body(app, 'render_site_footer')), ('nav_bar', body(app, 'nav_bar')),
                 ('home_top_html', body(lg, 'home_top_html')), ('fiveway_intro_html', body(lg, 'fiveway_intro_html')),
                 ('fiveway_header_html', body(lg, 'fiveway_header_html'))]:
    if not b:
        e.append(label + ' 함수를 찾지 못했습니다')
    for rx, w in ((PH, '전화번호'), (AC, '계좌번호'), (NM, '실명')):
        if rx.search(b):
            e.append(label + '() 에 ' + w + ' 노출')
m = re.search(r'^RESERVATION_PHONE\s*=\s*"([^"]+)"', app, re.M)
if (not m) or app.count(m.group(1)) != 1:
    e.append('전화번호 리터럴은 RESERVATION_PHONE 상수 1곳에만 허용')
for ht in S.finditer(app):
    if ht.group(0) != '010-0000-0000' and 'RESERVATION_PHONE' not in app[max(0, ht.start() - 80):ht.start()]:
        e.append('app.py 전화번호 형태 리터럴: ' + ht.group(0))
for i, ln in enumerate(app.splitlines(), 1):
    if AC.search(ln) and ('<' in ln or 'class=' in ln):
        e.append('app.py %d행 계좌번호가 HTML 문자열에 직접 노출' % i)
for i, ln in enumerate(lg.splitlines(), 1):
    if AC.search(ln) or PH.search(ln) or NM.search(ln):
        e.append('nawoon_lounge.py %d행 개인정보 패턴' % i)

if e:
    print('FAIL')
    print('\n'.join(' - ' + x for x in e))
    sys.exit(1)
print('OK: 덮어쓰기 방지 + 개인정보 가드 통과 (app.py %d줄, nawoon_lounge.py %d줄)' % (len(app.splitlines()), len(lg.splitlines())))
