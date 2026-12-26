# 나운명리 사이트(nawoon.onrender.com) — 작업 공통 규칙 (Claude · 똑똑이 Muse · 피클)

이 저장소는 Streamlit 앱 `app.py` + 라운지 엔진 모듈로 동작한다.
수정 전에 **아래 규칙을 반드시 읽고 지킨다.** (2026-12-26 06:08 `e8d32e4`, 19:16 `96e7e48` 두 차례, 낡은 사본으로 `app.py`를 덮어써 v3 5대 통합 풀이·라운지 1,000줄이 삭제되는 사고가 있었다.)

## 0. 작업 전 필수 — 최신 main 먼저 받기

```bash
git pull origin main          # 반드시! 작업 시작 전 1회
git log --oneline -5          # 최신 커밋 확인
```

- **낡은 사본으로 `app.py`를 통째로 덮어쓰기 절대 금지.** (다른 사본 복사·전체 재작성 금지)
- 수정은 **최소 diff**로: 바꿀 부분만 정확히 고친다.
- push 전 컴파일 확인:
  `python -m py_compile app.py nawoon_lounge.py nawoon_engine_5way.py nawoon_v3.py nawoon_v3_data.py`
- push 후 https://nawoon.onrender.com/?tab=5way 가 정상인지 확인(탭 6개·v3 히어로 표시).

## 1. 보존 필수 모듈 · 기능 (삭제 금지)

| 파일 | 내용 |
|---|---|
| `nawoon_lounge.py` | 5대 통합 풀이 6탭 HTML, v3 히어로(60갑자 물상·신살 47종·4주 12운성), 개운/생활 비방/풍수 처방전, 고전 접힘(`fw-expert`), 크몽 신뢰 배지, 계좌 클릭 펼침, 홈 라운지, 바이럴 공유 엔진, 후기 섹션 |
| `nawoon_engine_5way.py` | 5대 체계 점수·상호 보완 해석 엔진 |
| `nawoon_v3.py` · `nawoon_v3_data.py` | v3 엔진(물상 60갑자·신살 47종·십이운성·개운 데이터) |
| `app.py` | `page_5way()`(st.tabs 6탭), `fiveway_v3_html`/`fiveway_gaewoon_html` 호출, `nav_bar()` 하단 내비·하단 CTA, `ACCENT_CSS` + `FIX_CSS_20261226` 스타일, `CTA_SCROLL_JS` |

- v3의 60갑자 물상·신살 47종·4주 12운성·개운/생활 비방/풍수·고전 접힘·크몽 배지·계좌 클릭 펼침·전광판·바이럴 공유는 **100% 보존**한다.

## 2. 개인정보 비노출

- 첫 화면·푸터에 **전화번호·계좌번호·실명(대표명 포함: 김순자·김종섭·"대표 ○○○") 노출 금지**.
- 입금 계좌(`BANK_ACCOUNT_NUMBER`·`BANK_ACCOUNT_HOLDER`)는 구매 희망자가 `💳 구매·입금 계좌 보기 (클릭)`을 눌렀을 때만 펼쳐 보여 준다.
- 전화번호 상수(`RESERVATION_PHONE`)는 기존 상수 1곳에만 두고, 새 화면·푸터·홈에 직접 쓰지 않는다.

## 3. 시각 QA 기준

- **55세 이상 모바일 우선**: 큰 글씨, 단순한 동선, 큰 터치 영역(≥ 44px).
- **모든 탭·카드 텍스트 대비 ≥ 4.5:1** (큰 글씨 3:1). Playwright로 computed color vs background를 측정해 0건이 될 때까지 고친다.
- **실화면 2해상도 확인**: 폰 `390×844` · Galaxy Z Fold5 펼침 `768×900`(또는 `884×1104`).
- **하단 배너·내비 본문 가림 0건**: `FIX_CSS_20261226`의 슬림 CTA(46px) · 자동 숨김(`html.nw-cta-hidden` · `CTA_SCROLL_JS`) · `padding-bottom: 196px` 유지.
- 5대 통합 풀이 탭(`st.tabs`)은 6개가 **줄바꿈**으로 모두 보여야 한다(가로 스크롤 `>`·잘림 금지, 비활성 탭도 밝은 크림색).

## 4. 공통 고지 문구 (개인정보 0건)

> 나운명리 · 사주 풀이와 오늘의 운세는 29년 실전 사례와 AI가 정리한 참고·재미 콘텐츠이며, 확정된 미래나 결과를 보장하지 않습니다. 중요한 결정은 본인의 판단과 전문가 상담을 함께 하세요.

## 5. 자동 검수

- `.github/workflows/nawoon-guard.yml`이 `push`/`pull_request`(main)마다 컴파일·덮어쓰기 방지·개인정보 가드를 실행한다. **실패하면 머지·배포하지 않는다.**
- 같은 점검을 로컬에서도 실행할 수 있다(워크플로의 python 코드 그대로).
