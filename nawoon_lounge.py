# -*- coding: utf-8 -*-
"""나운명리 라운지 (2026-12-24 전면 개편).

- 홈 상단: 웰컴 배너 + 오늘의 한 줄 운세 + 4대 빠른 입장 카드 + 크몽 공식 신뢰 배지
- 5대 통합 사주풀이 결과 렌더링(개별 5종 + 종합 통합)
- 재미 놀이터(HTML5 미니게임 4종)·나운명리 극장·운명 일기·출석 스탬프 컴포넌트

인터랙티브 요소는 모두 st.components.v1.html 안의 순수 HTML/CSS/JS로 동작하며
개인정보는 서버로 보내지 않고 브라우저 localStorage에만 저장한다.
"""
import html as _html
import json as _json


def _esc(s):
    return _html.escape(str(s), quote=True)


PWA_URL = "https://nawoonone.github.io/nawoon-app/"
KMONG_GIG_ILJU = "https://kmong.com/gig/960001"
KMONG_GIG_GAEWOON = "https://kmong.com/gig/893680"
KMONG_SELLER = "https://kmong.com/@%EB%82%98%EC%9A%B4%EB%AA%85%EB%A6%AC"
KAKAO_URL = "https://pf.kakao.com/_wDjDX"
YT_CHANNEL_SUB = "https://www.youtube.com/@nawoon_saju?sub_confirmation=1"
SITE_BASE = "https://nawoon.onrender.com/"

# ==========================================================
# 전역 추가 CSS (기존 딥네이비·금빛 테마 위에 얹는 프리미엄 라운지 스타일)
# ==========================================================
ACCENT_CSS = """<style>
/* ===== 2026-12-24 전면 개편: 프리미엄 딥네이비 + 금빛 + 따뜻한 아이보리 라운지 ===== */
.nawoon-bottom-nav{grid-template-columns:repeat(7,1fr)!important;min-height:72px!important;padding:6px 2px calc(8px + env(safe-area-inset-bottom,0px))!important}
.nawoon-nav-link svg{width:22px!important;height:22px!important}
.nawoon-nav-link span{font-size:12.5px!important;letter-spacing:-0.02em;font-family:var(--font-sans)!important}
.lounge-welcome{position:relative;border-radius:22px;padding:20px 16px 18px;margin:4px 0 12px;text-align:center;
  background:radial-gradient(circle at 50% 0%,rgba(230,193,122,.22),transparent 60%),linear-gradient(160deg,#16265a 0%,#0b1530 70%);
  border:1.5px solid var(--border-gold-strong);box-shadow:0 16px 40px rgba(0,0,0,.5),inset 0 0 30px rgba(230,193,122,.08);overflow:hidden}
.lounge-welcome::before,.lounge-welcome::after{content:"\\2726";position:absolute;color:rgba(247,220,156,.55);font-size:15px}
.lounge-welcome::before{top:10px;left:14px}.lounge-welcome::after{bottom:10px;right:14px}
.lw-kicker{display:inline-block;font-size:14px;font-weight:800;color:#f7dc9c;letter-spacing:.02em;padding:4px 12px;border-radius:999px;background:rgba(230,193,122,.14);border:1px solid var(--border-gold)}
.lw-title{font-family:var(--font-serif);font-size:23px;font-weight:900;line-height:1.42;color:#fff;margin:10px 0 6px;word-break:keep-all}
.lw-title b{color:#f7dc9c}
.lw-sub{font-size:15.5px;line-height:1.7;color:#dbe4f5;word-break:keep-all}
.lw-chips{display:flex;flex-wrap:wrap;justify-content:center;gap:6px;margin-top:10px}
.lw-chip{font-size:13.5px;font-weight:700;color:#f7dc9c;background:rgba(230,193,122,.10);border:1px solid var(--border-gold);border-radius:999px;padding:4px 10px}
.lounge-today{background:linear-gradient(180deg,#fffaf0 0%,#f7ead0 100%);border:2px solid var(--gold-primary);border-radius:20px;padding:16px 16px 14px;margin:10px 0 12px;text-align:center;color:#14213d;box-shadow:0 12px 30px rgba(0,0,0,.45)}
.lt-label{display:inline-block;font-size:14px;font-weight:900;color:#fffaf0;background:#14213d;border-radius:999px;padding:4px 14px;letter-spacing:.02em}
.lt-line{font-family:var(--font-serif);font-size:22px;font-weight:900;line-height:1.45;color:#14213d;margin:10px 0 6px;word-break:keep-all}
.lt-sub{font-size:15px;line-height:1.65;color:#3f4d6b;word-break:keep-all}
.lounge-sec-label{display:flex;align-items:center;gap:8px;font-family:var(--font-serif);font-size:17.5px;font-weight:900;color:#f7dc9c;margin:16px 2px 8px}
.lounge-sec-label::after{content:"";flex:1;height:1px;background:linear-gradient(90deg,rgba(230,193,122,.6),transparent)}
.lounge-quick-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:8px 0 12px}
.lq-card{display:flex;flex-direction:column;gap:4px;border-radius:20px;padding:15px 13px 13px;text-decoration:none!important;color:var(--text-main)!important;
  background:radial-gradient(circle at 85% 12%,rgba(230,193,122,.20),transparent 55%),linear-gradient(165deg,#1a2d63 0%,#0b1530 100%);
  border:1.5px solid var(--border-gold);box-shadow:0 10px 24px rgba(0,0,0,.45);transition:transform .2s ease,box-shadow .2s ease,border-color .2s ease;min-height:152px}
.lq-card:hover,.lq-card:active{transform:translateY(-3px);border-color:var(--gold-bright);box-shadow:0 14px 30px rgba(0,0,0,.5),0 0 18px rgba(230,193,122,.3)}
.lq-ico{font-size:30px;line-height:1.1}
.lq-card b{font-family:var(--font-serif);font-size:17.5px;font-weight:900;color:#f7dc9c;line-height:1.35;word-break:keep-all}
.lq-desc{font-size:14px;line-height:1.55;color:#c9d4ea;word-break:keep-all}
.lq-card em{font-style:normal;margin-top:auto;font-size:14.5px;font-weight:900;color:#ffe9b8}
.kmong-trust{border:1.5px solid var(--border-gold);border-radius:20px;padding:14px 13px 12px;margin:10px 0 12px;background:linear-gradient(170deg,rgba(20,35,70,.92),rgba(9,17,35,.96));text-align:center}
.kt-badge{display:inline-block;font-size:14px;font-weight:900;color:#14213d;background:linear-gradient(180deg,#ffe9b8,#e6c17a);border-radius:999px;padding:5px 14px}
.kt-stats{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin:12px 0 6px}
.kt-stats div{background:rgba(230,193,122,.10);border:1px solid rgba(230,193,122,.28);border-radius:12px;padding:8px 2px}
.kt-stats b{display:block;font-size:17px;font-weight:900;color:#f7dc9c;line-height:1.2}
.kt-stats span{font-size:12.5px;color:#c9d4ea}
.kt-links{display:flex;flex-wrap:wrap;justify-content:center;gap:8px;margin-top:10px}
.kt-link{display:inline-flex;align-items:center;justify-content:center;min-height:42px;padding:8px 12px;border-radius:12px;font-size:14px;font-weight:800;text-decoration:none!important;color:#f7dc9c!important;background:#0b1530;border:1px solid var(--border-gold)}
.kt-link.solid{background:linear-gradient(180deg,#ffe9b8,#e6c17a);color:#14213d!important;border-color:#f7dc9c}
.kt-note{font-size:13px;color:#9fb0cf;margin-top:8px;line-height:1.55}
/* 5대 통합 풀이 */
.fw-hero{border-radius:22px;padding:18px 15px 16px;margin:4px 0 12px;text-align:center;background:radial-gradient(circle at 50% 0%,rgba(230,193,122,.20),transparent 60%),linear-gradient(165deg,#1a2d63 0%,#0b1530 80%);border:1.5px solid var(--border-gold-strong);box-shadow:0 16px 36px rgba(0,0,0,.5)}
.fw-kicker{display:inline-block;font-size:14px;font-weight:900;color:#f7dc9c;border:1px solid var(--border-gold);border-radius:999px;padding:4px 14px;background:rgba(230,193,122,.12)}
.fw-pillars{font-family:var(--font-serif);font-size:27px;font-weight:900;letter-spacing:.08em;color:#fff;margin:12px 0 4px;line-height:1.35}
.fw-pillars small{font-size:15px;letter-spacing:0;color:#f7dc9c;font-weight:700;margin-left:4px}
.fw-meta{font-size:14.5px;color:#c9d4ea}
.fw-5chips{display:flex;flex-wrap:wrap;justify-content:center;gap:6px;margin-top:10px}
.fw-5chips span{font-size:13.5px;font-weight:700;color:#f7dc9c;background:rgba(230,193,122,.10);border:1px solid rgba(230,193,122,.36);border-radius:999px;padding:4px 10px}
.fw-card{border-radius:20px;padding:15px 14px 14px;margin:10px 0;background:linear-gradient(168deg,rgba(21,36,72,.95),rgba(9,17,35,.97));border:1.5px solid var(--border-gold);box-shadow:0 10px 26px rgba(0,0,0,.42)}
.fw-head{display:flex;align-items:center;gap:10px}
.fw-emoji{font-size:28px;line-height:1}
.fw-name{font-family:var(--font-serif);font-size:19px;font-weight:900;color:#f7dc9c;line-height:1.3}
.fw-tag{font-size:14px;color:#b5bfd3;line-height:1.5}
.fw-score-pill{margin-left:auto;text-align:center;min-width:62px;background:linear-gradient(180deg,#ffe9b8,#e6c17a);color:#14213d;border-radius:14px;padding:6px 8px;font-weight:900;font-size:20px;line-height:1.1;white-space:nowrap}
.fw-score-pill small{display:block;font-size:11.5px;font-weight:800;letter-spacing:.02em}
.fw-headline{font-size:17px;font-weight:900;color:#fff;line-height:1.55;margin:10px 0 6px;word-break:keep-all}
.fw-kw{display:inline-block;font-size:14px;font-weight:800;color:#14213d;background:linear-gradient(180deg,#fffaf0,#f2dcae);border-radius:999px;padding:4px 12px}
.fw-sec{margin-top:12px;padding-top:11px;border-top:1px dashed rgba(230,193,122,.32)}
.fw-sec-title{font-family:var(--font-serif);font-size:16.5px;font-weight:900;color:#f7dc9c;margin-bottom:5px;line-height:1.4}
.fw-sec-body{font-size:16px;line-height:1.8;color:#ece7db;word-break:keep-all}
.fw-list{list-style:none;margin:4px 0 0;padding:0}
.fw-list li{position:relative;padding-left:22px;font-size:15.5px;line-height:1.7;color:#ece7db;margin-bottom:6px;word-break:keep-all}
.fw-list li::before{content:"\\2726";position:absolute;left:2px;top:0;color:#e6c17a;font-weight:900}
.fw-list.warn li::before{content:"\\26A0";color:#ffb4a8}
.fw-ivory{background:linear-gradient(180deg,#fffaf0 0%,#f7ead0 100%);border:2px solid var(--gold-primary);border-radius:16px;padding:13px 13px 11px;margin:10px 0 4px;color:#14213d;box-shadow:0 8px 20px rgba(0,0,0,.32)}
.fw-ivory .fw-sec-title{color:#7a5510}
.fw-ivory .fw-sec-body,.fw-ivory li{color:#182642}
.fw-ivory .fw-list li::before{color:#a8792a}
.fw-common{display:flex;gap:10px;align-items:flex-start;padding:12px 12px 10px;margin:8px 0 0;border-radius:16px;background:linear-gradient(160deg,rgba(230,193,122,.16),rgba(11,21,48,.6));border:1px solid var(--border-gold)}
.fw-num{flex:none;width:30px;height:30px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:900;font-size:16px;color:#14213d;background:linear-gradient(180deg,#ffe9b8,#e6c17a)}
.fw-common-t{font-family:var(--font-serif);font-size:17.5px;font-weight:900;color:#f7dc9c;line-height:1.35}
.fw-common-s{font-size:13.5px;font-weight:700;color:#c9d4ea;margin:2px 0 5px}
.fw-common-x{font-size:15.5px;line-height:1.75;color:#ece7db;word-break:keep-all}
.fw-warn{border-color:rgba(255,150,130,.5);background:linear-gradient(160deg,rgba(120,40,40,.34),rgba(11,21,48,.7))}
.fw-warn .fw-num{background:linear-gradient(180deg,#ffd0c4,#ff9a86)}
.fw-warn .fw-common-t{color:#ffd0c4}
.fw-grade{display:flex;align-items:center;justify-content:center;gap:10px;margin:8px 0 4px;flex-wrap:wrap}
.fw-grade b{font-family:var(--font-serif);font-size:21px;font-weight:900;color:#fff}
.fw-grade span{font-size:15px;font-weight:900;color:#14213d;background:linear-gradient(180deg,#ffe9b8,#e6c17a);border-radius:999px;padding:4px 12px}
.fw-ol{margin:8px 0 0;padding:0;list-style:none;counter-reset:fwstep}
.fw-ol li{counter-increment:fwstep;position:relative;padding:10px 12px 10px 44px;margin-bottom:8px;border-radius:14px;background:rgba(230,193,122,.10);border:1px solid rgba(230,193,122,.30);font-size:16px;line-height:1.75;color:#f3efe6;word-break:keep-all}
.fw-ol li::before{content:counter(fwstep);position:absolute;left:10px;top:10px;width:26px;height:26px;border-radius:50%;background:linear-gradient(180deg,#ffe9b8,#e6c17a);color:#14213d;font-weight:900;font-size:15px;display:flex;align-items:center;justify-content:center}
.fw-table{width:100%;border-collapse:separate;border-spacing:3px;margin-top:8px;font-size:14px}
.fw-table th{color:#f7dc9c;font-weight:800;font-size:13px;padding:5px 2px;white-space:nowrap}
.fw-table td.theme{text-align:left;font-weight:900;color:#fff;font-size:14.5px;white-space:nowrap;padding:6px 4px}
.fw-table td.c{border-radius:9px;text-align:center;font-weight:900;padding:8px 2px;color:#0b1530}
.fw-legend{font-size:13px;color:#9fb0cf;margin-top:8px;line-height:1.6}
.fw-agree{display:inline-block;font-size:14px;font-weight:800;color:#f7dc9c;border:1px solid var(--border-gold);border-radius:999px;padding:4px 12px;background:rgba(230,193,122,.10);margin-top:6px}
.fw-mini{display:grid;grid-template-columns:repeat(5,1fr);gap:5px;margin-top:10px}
.fw-mini div{background:rgba(230,193,122,.08);border:1px solid rgba(230,193,122,.24);border-radius:10px;padding:6px 2px;text-align:center}
.fw-mini b{display:block;font-size:15px;color:#f7dc9c}
.fw-mini span{font-size:11.5px;color:#b5bfd3;line-height:1.3;display:block}
.fw-empty{border-radius:20px;padding:16px 14px;background:linear-gradient(168deg,rgba(21,36,72,.95),rgba(9,17,35,.97));border:1.5px solid var(--border-gold);margin:10px 0}
.fw-empty h3{font-family:var(--font-serif);color:#f7dc9c;font-size:19px;margin:0 0 8px}
.fw-empty p{font-size:15.5px;line-height:1.75;color:#ece7db;margin:6px 0;word-break:keep-all}
.fw-empty ul{margin:8px 0 0;padding-left:0;list-style:none}
.fw-empty li{font-size:15.5px;line-height:1.75;color:#ece7db;padding-left:24px;position:relative;margin-bottom:6px;word-break:keep-all}
.fw-empty li::before{content:"\\2726";position:absolute;left:2px;color:#e6c17a}
.fw-copybox{white-space:pre-wrap;word-break:break-word;background:rgba(230,193,122,.08);border:1px dashed rgba(230,193,122,.4);border-radius:12px;padding:10px 12px;font-size:14.5px;line-height:1.7;color:#ece7db}
@media (max-width:360px){.lq-card b{font-size:16px}.fw-pillars{font-size:23px}.kt-stats{grid-template-columns:repeat(2,1fr)}}
@media (min-width:700px){.lounge-quick-grid{grid-template-columns:repeat(4,1fr)}}
/* ===== 2026-12-25 후기·실전사례·친추 전환 강화 ===== */
.rv-stats{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin:10px 0 8px}
.rv-stats div{background:rgba(230,193,122,.10);border:1px solid rgba(230,193,122,.28);border-radius:12px;padding:8px 2px;text-align:center}
.rv-stats b{display:block;font-size:17px;font-weight:900;color:#f7dc9c;line-height:1.2}
.rv-stats span{font-size:12.5px;color:#c9d4ea}
.rv-realnote{font-size:13px;color:#9fb0cf;text-align:center;line-height:1.55;margin:4px 0 6px}
.rv-quote{border-radius:16px;padding:12px 14px;margin:8px 0;text-align:left;background:linear-gradient(180deg,#fffaf0 0%,#f7ead0 100%);border:2px solid var(--gold-primary);color:#14213d;box-shadow:0 8px 20px rgba(0,0,0,.3)}
.rv-quote .q{font-size:16.5px;line-height:1.7;font-weight:800;color:#14213d;word-break:keep-all}
.rv-quote .m{font-size:13px;font-weight:800;color:#6b5a35;margin-top:6px}
.rv-case{border:1.5px solid var(--border-gold);border-radius:16px;margin:8px 0;background:linear-gradient(165deg,rgba(20,35,70,.92),rgba(9,17,35,.96));overflow:hidden}
.rv-case summary{display:flex;align-items:center;gap:8px;padding:13px 14px;font-size:17px;font-weight:900;color:#f7dc9c;cursor:pointer;list-style:none;line-height:1.4;word-break:keep-all}
.rv-case summary::-webkit-details-marker{display:none}
.rv-case summary::after{content:"＋";margin-left:auto;color:#e6c17a;font-size:20px}
.rv-case[open] summary::after{content:"－"}
.rv-case .cb-body{padding:0 14px 13px;font-size:15.5px;line-height:1.75;color:#ece7db;word-break:keep-all}
.rv-case .cb-body p{margin:4px 0 8px}
.rv-case .cb-body b{color:#f7dc9c}
.rv-case .cb-q{font-size:16px;font-weight:900;color:#fff;line-height:1.55;margin-bottom:6px}
.rv-links{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
.rv-links a{display:inline-flex;align-items:center;justify-content:center;min-height:46px;padding:8px 13px;border-radius:12px;font-size:14.5px;font-weight:900;text-decoration:none!important;color:#14213d!important;background:linear-gradient(180deg,#ffe9b8,#e6c17a);border:1px solid #f7dc9c;line-height:1.35;text-align:center}
.rv-links a.dk{background:#0b1530;color:#f7dc9c!important;border:1px solid var(--border-gold)}
.rv-warn{border:1.5px dashed rgba(255,180,168,.6);border-radius:14px;padding:10px 12px;margin:6px 0 10px;background:rgba(120,40,40,.22);font-size:14px;font-weight:800;color:#ffd0c4;line-height:1.6}
.rv-cta{border:1.5px solid var(--border-gold-strong);border-radius:20px;padding:14px 13px;margin:12px 0;background:radial-gradient(circle at 50% 0%,rgba(230,193,122,.18),transparent 60%),linear-gradient(165deg,#1a2d63 0%,#0b1530 100%);box-shadow:0 12px 28px rgba(0,0,0,.45)}
.rv-cta h3{font-family:var(--font-serif);font-size:20px;font-weight:900;color:#f7dc9c;text-align:center;margin:2px 0 10px;line-height:1.4}
.rv-cta .rv-btns{display:grid;grid-template-columns:1fr;gap:9px}
.rv-cta a{display:flex;align-items:center;justify-content:center;min-height:60px;padding:10px 12px;border-radius:16px;font-size:19px;font-weight:900;text-decoration:none!important;text-align:center;line-height:1.3;word-break:keep-all}
.rv-cta a.gold{background:linear-gradient(180deg,#ffe9b8,#e6c17a);color:#14213d!important;border:2px solid #f7dc9c}
.rv-cta a.dark{background:#0b1530;color:#f7dc9c!important;border:1.5px solid var(--border-gold)}
.rv-cta a.kakao{background:#fee500;color:#3c1e1e!important;border:2px solid #f7e04a}
.rv-write{border:1.5px solid var(--border-gold);border-radius:16px;padding:13px 14px;margin:10px 0;background:rgba(230,193,122,.08)}
.rv-write .t{font-family:var(--font-serif);font-size:17.5px;font-weight:900;color:#f7dc9c;margin-bottom:6px}
.rv-write p{font-size:15px;line-height:1.75;color:#ece7db;margin:4px 0;word-break:keep-all}
.rv-write b{color:#f7dc9c}
.rv-write .rv-links a{background:#0b1530;color:#f7dc9c!important;border:1px solid var(--border-gold)}
@media (min-width:700px){.rv-cta .rv-btns{grid-template-columns:1fr 1fr}}
@media (max-width:360px){.rv-stats{grid-template-columns:repeat(2,1fr)}.rv-cta a{font-size:17.5px}}
/* ===== 2026-12-26 엔진 v3 — 물상론(60갑자)·신살 47종·4주 십이운성·개운/비방/풍수 처방전 ===== */
.v3-hero{position:relative;border-radius:22px;padding:18px 15px 16px;margin:6px 0 12px;text-align:center;background:radial-gradient(circle at 50% 0%,rgba(255,215,130,.26),transparent 62%),linear-gradient(165deg,#1b3068 0%,#0b1530 82%);border:2px solid #f2d089;box-shadow:0 16px 40px rgba(0,0,0,.55)}
.v3-kick{display:inline-block;font-size:14px;font-weight:900;color:#14213d;background:linear-gradient(180deg,#ffe9b8,#e6c17a);border-radius:999px;padding:5px 14px;letter-spacing:.01em}
.v3-pillar{font-size:15px;font-weight:800;color:#e6ecf7;margin:12px 0 2px}
.v3-pillar b{font-family:var(--font-serif);font-size:20px;color:#f7dc9c;letter-spacing:.05em}
.v3-nick{font-family:var(--font-serif);font-size:24px;font-weight:900;line-height:1.42;color:#fff;margin:6px 2px 6px;word-break:keep-all;text-shadow:0 2px 10px rgba(0,0,0,.45)}
.v3-scene{font-size:16px;line-height:1.7;color:#ece7db;word-break:keep-all}
.v3-char{margin:12px 0 4px;padding:10px 12px;border-radius:14px;background:rgba(230,193,122,.12);border:1px dashed rgba(230,193,122,.55);font-size:16px;font-weight:900;color:#ffe9b8;line-height:1.55;word-break:keep-all}
.v3-badges{display:flex;flex-wrap:wrap;justify-content:center;gap:7px;margin-top:10px}
.v3-badge{display:inline-block;font-size:14.5px;font-weight:900;color:#ffe9b8;background:rgba(11,21,48,.7);border:1.5px solid #e6c17a;border-radius:999px;padding:5px 12px;line-height:1.35}
.v3-sec-t{display:flex;align-items:center;gap:8px;font-family:var(--font-serif);font-size:18px;font-weight:900;color:#f7dc9c;margin:16px 2px 8px}
.v3-sec-t::after{content:"";flex:1;height:1px;background:linear-gradient(90deg,rgba(230,193,122,.6),transparent)}
.v3-grid2{display:grid;grid-template-columns:1fr 1fr;gap:9px}
.v3-scene-card{border-radius:16px;padding:12px 11px;background:linear-gradient(168deg,rgba(22,39,78,.96),rgba(9,17,35,.98));border:1.5px solid rgba(230,193,122,.55);box-shadow:0 8px 20px rgba(0,0,0,.35)}
.v3-scene-card span{display:block;font-size:14px;font-weight:900;color:#f7dc9c;margin-bottom:4px}
.v3-scene-card p{font-size:15px;line-height:1.68;color:#ece7db;margin:0;word-break:keep-all}
.v3-bal{margin-top:4px}
.v3-bal-row{display:flex;align-items:center;gap:8px;margin:6px 0}
.v3-bal-e{flex:none;width:26px;font-size:16px;font-weight:900;color:#f7dc9c;text-align:center}
.v3-bal-bar{flex:1;height:16px;border-radius:999px;background:rgba(230,193,122,.12);border:1px solid rgba(230,193,122,.3);overflow:hidden}
.v3-bal-bar i{display:block;height:100%;border-radius:999px;background:linear-gradient(90deg,#e6c17a,#ffe9b8)}
.v3-bal-bar i.low{background:linear-gradient(90deg,#7a5a66,#c98a9a)}
.v3-bal-n{flex:none;width:34px;font-size:14px;font-weight:800;color:#c9d4ea;text-align:right}
.v3-bal-notes{margin:8px 0 0;padding:0;list-style:none}
.v3-bal-notes li{font-size:15px;line-height:1.65;color:#ece7db;padding:6px 10px 6px 12px;margin-bottom:5px;border-left:4px solid #e6c17a;background:rgba(230,193,122,.08);border-radius:0 10px 10px 0;word-break:keep-all}
.v3-tw-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.v3-tw-card{border-radius:14px;background:linear-gradient(170deg,rgba(26,45,99,.95),rgba(9,17,35,.98));border:1.5px solid rgba(230,193,122,.55);padding:10px 11px}
.v3-tw-card summary{cursor:pointer;list-style:none;font-size:15px;font-weight:900;color:#ffe9b8;line-height:1.45;word-break:keep-all}
.v3-tw-card summary::-webkit-details-marker{display:none}
.v3-tw-card summary b{font-family:var(--font-serif);font-size:17px;color:#fff}
.v3-tw-card summary em{font-style:normal;display:inline-block;margin-left:4px;color:#14213d;background:linear-gradient(180deg,#ffe9b8,#e6c17a);border-radius:999px;padding:1px 9px;font-size:14.5px}
.v3-tw-card .v3-tw-energy{display:block;font-size:13px;color:#c9d4ea;margin-top:3px}
.v3-tw-card p{font-size:14.5px;line-height:1.62;color:#ece7db;margin:6px 0 0;word-break:keep-all}
.v3-tw-geo{font-size:14px;color:#b5bfd3;line-height:1.6;margin-top:8px}
.v3-sal{border-radius:14px;background:linear-gradient(170deg,rgba(26,45,99,.95),rgba(9,17,35,.98));border:1.5px solid rgba(230,193,122,.5);margin:6px 0;padding:11px 12px}
.v3-sal summary{cursor:pointer;list-style:none;display:flex;flex-wrap:wrap;align-items:center;gap:6px;font-size:16px;font-weight:900;color:#ffe9b8;line-height:1.45}
.v3-sal summary::-webkit-details-marker{display:none}
.v3-sal summary b{font-family:var(--font-serif);font-size:18px;color:#fff}
.v3-sal summary small{font-size:13px;color:#b5bfd3;font-weight:700}
.v3-sal summary .v3-pos{margin-left:auto;font-size:13px;font-weight:900;color:#14213d;background:linear-gradient(180deg,#ffe9b8,#e6c17a);border-radius:999px;padding:2px 9px}
.v3-sal summary::after{content:"＋";color:#e6c17a;font-size:18px;font-weight:900}
.v3-sal[open] summary::after{content:"－"}
.v3-sal p{font-size:15px;line-height:1.68;color:#ece7db;margin:6px 0 0;word-break:keep-all}
.v3-sal p b{color:#f7dc9c}
.v3-all-sal{border-radius:16px;border:1.5px dashed rgba(230,193,122,.6);padding:12px 12px 6px;margin:10px 0 2px;background:rgba(230,193,122,.06)}
.v3-all-sal>summary{cursor:pointer;list-style:none;font-size:16.5px;font-weight:900;color:#ffe9b8;line-height:1.5;text-align:center}
.v3-all-sal>summary::-webkit-details-marker{display:none}
.v3-cat{font-family:var(--font-serif);font-size:16px;font-weight:900;color:#f7dc9c;margin:12px 2px 4px}
.v3-gw{border:2px solid #e6c17a;border-radius:22px;padding:16px 14px 14px;margin:12px 0}
.v3-gw-sub{font-size:15px;color:#e6ecf7;margin:8px 0 2px;font-weight:800}
.v3-gw-sub b{color:#ffe9b8}
.v3-kv{display:flex;gap:8px;padding:8px 2px;border-bottom:1px dashed rgba(230,193,122,.25);font-size:15.5px;line-height:1.65;color:#ece7db;word-break:keep-all}
.v3-kv span{flex:none;width:78px;font-weight:900;color:#f7dc9c;font-size:14.5px}
.v3-kv b{color:#fff}
.v3-ul{margin:4px 0 0;padding:0;list-style:none}
.v3-ul li{position:relative;padding:7px 10px 7px 26px;margin-bottom:6px;border-radius:10px;background:rgba(230,193,122,.08);font-size:15.5px;line-height:1.65;color:#ece7db;word-break:keep-all}
.v3-ul li::before{content:"✦";position:absolute;left:8px;top:7px;color:#e6c17a;font-weight:900}
.v3-notice{font-size:13px;color:#d6dfef;line-height:1.55;margin:8px 0 2px}
.fw-expert{border-radius:16px;border:1.5px solid rgba(230,193,122,.5);background:rgba(11,21,48,.55);padding:10px 13px;margin:10px 0 2px}
.fw-expert>summary{cursor:pointer;list-style:none;font-size:16px;font-weight:900;color:#ffe9b8;line-height:1.5}
.fw-expert>summary::-webkit-details-marker{display:none}
.fw-expert>summary::after{content:" ＋";color:#e6c17a}
.fw-expert[open]>summary::after{content:" －"}
@media (max-width:360px){.v3-nick{font-size:21px}.v3-grid2{grid-template-columns:1fr}.v3-tw-grid{grid-template-columns:1fr}.v3-kv span{width:68px}}
</style>"""


def _autosize_script():
    return """
<script>
(function(){
  function postHeight(){
    try{
      var h = Math.ceil(document.documentElement.scrollHeight || document.body.scrollHeight || 0) + 12;
      parent.postMessage({isStreamlitMessage:true, type:"streamlit:setFrameHeight", height:h}, "*");
    }catch(e){}
  }
  window.addEventListener("load", postHeight);
  setTimeout(postHeight, 200);
  setInterval(postHeight, 500);
  try{ new ResizeObserver(postHeight).observe(document.body); }catch(e){}
})();
</script>"""


# ==========================================================
# 홈 상단 (웰컴 배너 + 오늘의 한 줄 + 4대 빠른 입장 + 크몽 배지)
# ==========================================================
def home_top_html(date_label, line, has_profile=False, pillars=""):
    personal = ("내 명식 <b>" + _esc(pillars) + "</b> 기준 오늘 운세가 준비되어 있어요.") if (has_profile and pillars) else \
        "내 사주 기준 오늘 운세와 행동지침은 1분이면 확인됩니다."
    return (
        '<div class="lounge-welcome">'
        f'<div class="lw-kicker">☯ {_esc(date_label)} · 나운명리 라운지</div>'
        '<div class="lw-title">한 번 들어오면 <b>머물게 되는</b> 운의 놀이터,<br/>어서 오세요</div>'
        '<div class="lw-sub">5대 통합 사주풀이 · 운세 게임 놀이터 · 나운명리 극장 · 운명 일기까지<br/>오늘을 재미있고 유익하게 채워 드릴게요.</div>'
        '<div class="lw-chips"><span class="lw-chip">🔮 5대 통합 풀이</span><span class="lw-chip">🎲 미니게임 4종</span>'
        '<span class="lw-chip">📺 유튜브 극장</span><span class="lw-chip">📔 운명 일기</span><span class="lw-chip">🥠 오늘의 복채</span></div>'
        '</div>'
        '<div class="lounge-today">'
        '<div class="lt-label">☀ 오늘의 한 줄 운세</div>'
        f'<div class="lt-line">{_esc(line)}</div>'
        f'<div class="lt-sub">{personal}</div>'
        '</div>'
        '<a href="/app/static/bigday.html" target="_self" style="display:flex;align-items:center;justify-content:center;min-height:52px;margin:12px 0;padding:14px 16px;border:1px solid #d4af37;border-radius:14px;background:#0d1b2a;color:#fff;font-weight:700;text-align:center;text-decoration:none;line-height:1.45">📅 큰일 날짜 3개 비교 — 이사·개업·계약·결혼 날짜 후보 비교하기 →</a>'
        '<div class="lounge-sec-label">🚪 오늘의 4대 빠른 입장</div>'
        '<div class="lounge-quick-grid">'
        '<a class="lq-card" href="?tab=5way" target="_self"><span class="lq-ico">🔮</span><b>5대 통합<br/>사주풀이</b>'
        '<span class="lq-desc">고전·현대·점성·수리·물상 개별 해석 + 종합 통합 판단</span><em>바로 보기 →</em></a>'
        '<a class="lq-card" href="?tab=games" target="_self"><span class="lq-ico">🎲</span><b>운세 게임<br/>놀이터</b>'
        '<span class="lq-desc">낱말 퀴즈 · 다른 기운 찾기 · 행운 카드 · 오늘의 복채</span><em>놀러 가기 →</em></a>'
        '<a class="lq-card" href="?tab=theater" target="_self"><span class="lq-ico">📺</span><b>나운명리<br/>극장</b>'
        '<span class="lq-desc">10분 장편 · 지혜 오디오북 · 연작 드라마 몰아보기</span><em>보러 가기 →</em></a>'
        '<a class="lq-card" href="?tab=diary" target="_self"><span class="lq-ico">📔</span><b>나의<br/>운명 일기</b>'
        '<span class="lq-desc">고민과 생각을 기록하고 오늘의 맞춤 피드백과 추이 확인</span><em>쓰러 가기 →</em></a>'
        '</div>'
        '<div class="kmong-trust">'
        '<div class="kt-badge">🏅 크몽 공식 판매자 · 나운명리</div>'
        '<div class="kt-stats">'
        '<div><b>824건</b><span>누적 거래</span></div>'
        '<div><b>100%</b><span>만족도</span></div>'
        '<div><b>655개</b><span>리뷰</span></div>'
        '<div><b>4.9★</b><span>평점</span></div>'
        '</div>'
        '<div class="kt-links">'
        f'<a class="kt-link solid" href="{KMONG_GIG_ILJU}" target="_blank" rel="noopener">📘 신간 일주 전자책 10,000원~</a>'
        f'<a class="kt-link" href="{KMONG_GIG_GAEWOON}" target="_blank" rel="noopener">🍀 개운법 전자책 10,000원 · 28쪽</a>'
        f'<a class="kt-link" href="{KMONG_SELLER}" target="_blank" rel="noopener">🏪 크몽 판매자 페이지</a>'
        f'<a class="kt-link" href="{PWA_URL}" target="_blank" rel="noopener">📱 무료 명리 PWA 앱</a>'
        f'<a class="kt-link" href="{KAKAO_URL}" target="_blank" rel="noopener">💛 카카오톡 채널</a>'
        '</div>'
        '<div class="kt-note">크몽에서 거래 824건·리뷰 655개·4.9★를 받은 나운명리가 직접 쓰고 만든 자료입니다.</div>'
        '</div>'
    )


# ==========================================================
# 2026-12-25 후기·실전사례·친추 전환 강화 섹션
# - 크몽 실제 공개 후기(익명)와 실제 수치만 사용한다. 지어낸 후기는 넣지 않는다.
# - 실전 적용 사례 3선은 '익명 예시 사례(실제 후기 아님)'로 명시한다.
# ==========================================================
KMONG_REVIEW_TOTAL = 655
# 크몽 프로필(https://kmong.com/@나운명리)에 공개된 실제 후기 문구를 익명 처리해 그대로 옮김 (2026-12-25 확인)
KMONG_REAL_REVIEWS = [
    ("해마다 꼭 2번 이상은 찾아뵙는거 같네요… 올 때마다 항상 용기 희망 위로 위안 얻고 가요. 매번 긍정적인 에너지로 맞이해주시고 채워주셔서 감사합니다.",
     "크몽 실제 후기 · 5.0 · 2026.09.23 · 익명"),
    ("쌤 때문에 크몽을 지울수가없어요 !! ㅋㅋ 상담 완전 강추요 !",
     "크몽 실제 후기 · 5.0 · 2026.08.21 · 익명"),
    ("현실적이고 지혜로운 말씀 너무 감사합니다 ^^ 좋은소식 들고 또 찾아뵙겠습니다 ^^",
     "크몽 실제 후기 · 5.0 · 2026.11.25 · 익명"),
    ("친절하고 따뜻하게 말씀해주셨습니다. 진지하게 생각해보는 계기가 되었습니다.",
     "크몽 실제 후기 · 5.0 · 2026.04.01 · 익명"),
]
# 실전 적용 사례 3선 — 이해를 돕기 위한 익명 예시 사례(실제 후기·실제 의뢰인 아님)
REAL_CASES = [
    {
        "emoji": "💼", "title": "직장·이직 고민",
        "q": "이직 제안을 받았는데, 지금 움직여도 될까요?",
        "situation": "40대 후반 직장인 A님(가상). 이직 제안을 받았지만 시기를 못 정해 몇 달째 고민만 쌓였습니다.",
        "applied": "5대 통합 풀이에서 관성(책임·결단)과 대운 전환 구간을 함께 확인했습니다. “지금은 옮기기보다, 조건을 문서로 확인하고 월운이 열리는 달에 움직이세요”라는 정리가 나왔습니다.",
        "practice": "이력서를 한 장으로 정리하고, 이직 조건 3가지를 적어 비교한 뒤 상담에서 최종 확인.",
        "links": [("🔮 5대 통합 사주풀이 체험하기", "?tab=5way", "self"), ("📘 일주 전자책 보기", KMONG_GIG_ILJU, "blank")],
    },
    {
        "emoji": "💗", "title": "부부·가족 관계",
        "q": "남편과 아이 문제로 말이 안 통해요.",
        "situation": "50대 주부 B님(가상). 같은 말을 반복해도 서로 감정만 상합니다.",
        "applied": "배우자와의 궁합·일주 풀이로 서로 다른 기질과 표현 방식을 확인했습니다. “설득하려 하기보다, 짧게 전하는 한마디가 통하는 시기”라는 안내를 받았습니다.",
        "practice": "화난 날은 하루 쉬고, 다음 날 한 문장으로 전하기. 오늘 운세로 그날의 한 줄 확인.",
        "links": [("☀ 무료 오늘 운세 보기", "?tab=daily", "self"), ("🍀 개운법 전자책 보기", KMONG_GIG_GAEWOON, "blank")],
    },
    {
        "emoji": "💰", "title": "재물·부동산 타이밍",
        "q": "집을 팔고 옮겨야 할 시기는 언제인가요?",
        "situation": "50대 자영업자 C님(가상). 집을 팔지 고민하지만 판단이 안 서서 미루고 있습니다.",
        "applied": "재성·조후와 대운·세운 흐름을 함께 확인했습니다. “큰 결정은 하루 자고, 계약 조건을 다시 읽으세요”라는 정리가 나왔습니다.",
        "practice": "매도·보유를 숫자로 나눠 적고, 2027 총운 PDF로 한 해 흐름을 확인.",
        "links": [("🔮 5대 통합 사주풀이 체험하기", "?tab=5way", "self"), ("📄 2027 총운 PDF 20,000원", "?tab=pdf", "self")],
    },
]


def _rv_links_html(links):
    out = '<div class="rv-links">'
    for label, href, kind in links:
        if kind == "blank":
            out += f'<a class="dk" href="{href}" target="_blank" rel="noopener">{_esc(label)}</a>'
        else:
            out += f'<a href="{href}" target="_self">{_esc(label)}</a>'
    return out + "</div>"


def review_cases_html():
    out = (
        '<div class="lounge-sec-label">🧭 실전 적용 사례 3선</div>'
        '<div class="rv-warn">⚠ 아래 3가지는 이해를 돕기 위한 <b>익명 예시 사례</b>이며, 실제 후기나 실제 의뢰인의 이야기가 아닙니다.</div>'
    )
    for i, c in enumerate(REAL_CASES, 1):
        out += (
            f'<details class="rv-case"{(" open" if i == 1 else "")}>'
            f'<summary>{c["emoji"]} {i}. {_esc(c["title"])} — “{_esc(c["q"])}”</summary>'
            '<div class="cb-body">'
            f'<p><b>상황</b> {_esc(c["situation"])}</p>'
            f'<p><b>적용</b> {_esc(c["applied"])}</p>'
            f'<p><b>실천</b> {_esc(c["practice"])}</p>'
            f'{_rv_links_html(c["links"])}'
            "</div></details>"
        )
    return out


def review_cta_html():
    return (
        '<div class="rv-cta">'
        '<h3>지금 바로 시작해 보세요</h3>'
        '<div class="rv-btns">'
        '<a class="gold" href="?tab=daily" target="_self">☀ 무료 오늘 운세 보기</a>'
        f'<a class="gold" href="{KMONG_GIG_ILJU}" target="_blank" rel="noopener">📘 크몽 일주 전자책 보기 10,000원~</a>'
        f'<a class="kakao" href="{KAKAO_URL}" target="_blank" rel="noopener">💛 카톡 채널 ‘nawoon’ 상담 문의</a>'
        f'<a class="dark" href="{PWA_URL}" target="_blank" rel="noopener">📱 무료 명리 앱으로 보기</a>'
        "</div></div>"
    )


def review_write_html():
    return (
        '<div class="rv-write">'
        '<div class="t">📝 실제 후기를 들려주세요</div>'
        '<p>크몽에서 구매하셨다면 <b>크몽 후기</b>로, 상담·질문 후에는 <b>카톡 채널 ‘nawoon’</b>으로 실제 경험을 보내 주세요.</p>'
        '<p>후기를 남겨 주시고 카톡에 <b>“후기 남겼어요”</b>라고 알려 주시면, 다음 질문·상담 때 선생님이 <b>우선 확인</b>해 드립니다.</p>'
        '<p>지어낸 후기는 올리지 않습니다. 도움이 된 점과 아쉬운 점을 솔직하게 남겨 주세요.</p>'
        '<div class="rv-links">'
        f'<a href="{KMONG_SELLER}" target="_blank" rel="noopener">⭐ 크몽에 후기 남기기</a>'
        f'<a href="{KAKAO_URL}" target="_blank" rel="noopener">💛 카톡으로 후기 보내기</a>'
        "</div></div>"
    )


def review_trust_html(compact=False, show_cta=True, show_cases=True):
    """크몽 실제 실적·후기(익명) + 실전 적용 사례(익명 예시) + 큰 글씨 CTA."""
    quotes = KMONG_REAL_REVIEWS[:2] if compact else KMONG_REAL_REVIEWS[:3]
    q_html = "".join(
        f'<div class="rv-quote"><div class="q">“{_esc(q)}”</div><div class="m">⭐ {_esc(meta)}</div></div>'
        for q, meta in quotes
    )
    out = (
        '<div class="lounge-sec-label">⭐ 실제 후기로 확인하는 나운명리</div>'
        '<div class="kmong-trust">'
        '<div class="kt-badge">🏅 크몽 공식 판매자 · 나운명리</div>'
        '<div class="rv-stats">'
        '<div><b>824건</b><span>누적 거래</span></div>'
        '<div><b>100%</b><span>만족도</span></div>'
        f'<div><b>{KMONG_REVIEW_TOTAL}개</b><span>리뷰</span></div>'
        '<div><b>4.9★</b><span>평점</span></div>'
        '</div>'
        '<div class="rv-realnote">2026-12-25 크몽 프로필·서비스 페이지에서 직접 확인한 수치입니다.</div>'
        f'{q_html}'
        '<div class="kt-links">'
        f'<a class="kt-link solid" href="{KMONG_SELLER}" target="_blank" rel="noopener">⭐ 크몽 전체 후기 {KMONG_REVIEW_TOTAL}개 보기</a>'
        '</div>'
        '<div class="rv-realnote">위 후기는 크몽에 공개된 실제 후기 문구를 익명 처리해 그대로 옮긴 것입니다. (원문의 오타·이모티콘 포함)</div>'
        '</div>'
    )
    if show_cases and not compact:
        out += review_cases_html()
    if show_cta:
        out += review_cta_html()
    return out


# ==========================================================
# 5대 통합 사주풀이 렌더링
# ==========================================================
def fiveway_intro_html():
    return (
        '<div class="fw-empty">'
        '<h3>🔮 5대 통합 사주풀이 — 한 번에 다섯 눈으로</h3>'
        '<p>생년월일과 출생 시간(모르면 선택 가능)을 입력하면 <b style="color:#f7dc9c;">다섯 체계가 각각 해석</b>하고, '
        '그 결과를 <b style="color:#f7dc9c;">실제로 교차 점수화</b>해 종합 판단까지 보여 드립니다.</p>'
        '<ul>'
        '<li><b>📜 고전 명리</b> — 격국·오행 생극·십성·합충·신살 중심 정통 해석</li>'
        '<li><b>🧭 현대 심리</b> — 성격·대인관계·커리어·스트레스 관리·실천 전략</li>'
        '<li><b>✨ 점성학</b> — 태양 별자리·4원소·지금 하늘·올해의 에너지 흐름</li>'
        '<li><b>🔢 수리학</b> — 인생수 1~9·마스터 넘버 11/22/33·2027 개인년</li>'
        '<li><b>🌿 물상(物象)</b> — 일간·일주의 자연 이미지와 보완하는 공간·색·습관</li>'
        '<li><b>💎 종합 통합 해석</b> — 5대 체계 공통 강점 TOP 2 · 주의 신호 · 2027 정미년 전략 3줄 · 오늘 한 가지</li>'
        '</ul>'
        '</div>'
    )


def fiveway_empty_guide_html():
    return (
        '<div class="fw-empty">'
        '<h3>💎 종합 통합 해석에서는 이런 것을 보여 드려요</h3>'
        '<ul>'
        '<li><b>5대 체계 공통 강점 TOP 2</b> — 다섯 관점이 동시에 높게 본 영역</li>'
        '<li><b>서로 다른 관점이 짚어 주는 주의 신호</b> — 여러 체계가 낮게 본 영역과 이유</li>'
        '<li><b>2027 정미년(붉은 양의 해) 핵심 전략 3줄</b> — 재물·일 / 관계·건강 / 마음가짐</li>'
        '<li><b>오늘 바로 할 1가지</b> — 오늘 일간에 맞춘 작은 실천</li>'
        '<li><b>원탭 공유 문구</b> — 카톡·문자·스레드·인스타에 바로 붙여넣기</li>'
        '</ul>'
        '</div>'
    )


def fiveway_header_html(pillars_label, birth_label, has_hour=True):
    hour_note = "" if has_hour else " · 출생시간 모름(시주 제외)"
    return (
        '<div class="fw-hero">'
        '<div class="fw-kicker">🔮 5대 통합 사주풀이</div>'
        f'<div class="fw-pillars">{_esc(pillars_label)}</div>'
        f'<div class="fw-meta">{_esc(birth_label)}{hour_note}</div>'
        '<div class="fw-5chips"><span>📜 고전 명리</span><span>🧭 현대 심리</span><span>✨ 점성학</span>'
        '<span>🔢 수리학</span><span>🌿 물상</span><span>💎 종합 통합</span></div>'
        '</div>'
    )


def _josa_iga(word):
    """받침 유무에 따라 '이/가' 조사를 고른다 (한글 음절 기준, 없으면 '가')."""
    w = str(word or "")
    for ch in reversed(w):
        code = ord(ch)
        if 0xAC00 <= code <= 0xD7A3:
            return "이" if (code - 0xAC00) % 28 != 0 else "가"
    return "가"


def _score_color(v):
    if v >= 80:
        return "#9ff0c4"
    if v >= 70:
        return "#ffe1a3"
    if v >= 60:
        return "#e9d6ab"
    return "#ffb4a6"


_SYS_SHORT = {"classic": "고전", "modern": "현대", "astro": "점성", "numero": "수리", "mulsang": "물상"}
_SYS_LABEL_KO = {"classic": "📜 고전 명리", "modern": "🧭 현대 심리", "astro": "✨ 점성학", "numero": "🔢 수리학", "mulsang": "🌿 물상"}


_V3_EXPERT_PREFIX = ("①", "②", "③", "④", "⑤", "목(木)", "물상 확장",
                     "격국과 강약", "오행 생극과 조후", "십성과 구조", "합충형·신살",
                     "용신과 개운", "고전의 눈")


def _is_expert_section(t):
    return str(t).startswith(_V3_EXPERT_PREFIX)


def fiveway_system_html(s):
    simple, expert = [], []
    for t, b in s.get("sections", []):
        if _is_expert_section(t):
            expert.append(
                f'<div class="fw-sec"><div class="fw-sec-title">{_esc(t)}</div><div class="fw-sec-body">{b}</div></div>'
            )
        else:
            simple.append(
                f'<div class="fw-sec"><div class="fw-sec-title">{_esc(t)}</div><div class="fw-sec-body">{b}</div></div>'
            )
    secs = "".join(simple)
    if expert:
        secs += (
            '<details class="fw-expert"><summary>📖 전문가용 고전 근거 펼치기 (심화) — 궁통보감·자평진전·적천수·십이운성</summary>'
            + "".join(expert) + '</details>'
        )
    strengths = "".join(f"<li>{_esc(x)}</li>" for x in s.get("strengths", []))
    cautions = "".join(f"<li>{_esc(x)}</li>" for x in s.get("cautions", []))
    mini = "".join(
        f'<div><b>{v}</b><span>{_esc(t)}</span></div>' for t, v in s.get("themes", {}).items()
    )
    return (
        '<div class="fw-card">'
        '<div class="fw-head">'
        f'<span class="fw-emoji">{s.get("emoji", "")}</span>'
        f'<div><div class="fw-name">{_esc(s.get("name", ""))}</div><div class="fw-tag">{_esc(s.get("tagline", ""))}</div></div>'
        f'<div class="fw-score-pill">{s.get("score", 0)}<small>종합점수</small></div>'
        '</div>'
        f'<div class="fw-headline">{_esc(s.get("headline", ""))}</div>'
        f'<span class="fw-kw">🔑 {_esc(s.get("keyword", ""))}</span>'
        f'{secs}'
        f'<div class="fw-sec"><div class="fw-sec-title">💪 이 체계가 본 강점</div><ul class="fw-list">{strengths}</ul></div>'
        f'<div class="fw-sec"><div class="fw-sec-title">⚠️ 이 체계가 짚은 주의</div><ul class="fw-list warn">{cautions}</ul></div>'
        f'<div class="fw-mini">{mini}</div>'
        '<div class="fw-legend">위 숫자는 이 체계가 본 5대 영역 점수입니다. 다른 탭과 비교해 보세요.</div>'
        '</div>'
    )


def fiveway_integrated_html(rep):
    ig = rep["integrated"]
    overall = ig["overall"]
    y = ig["year2027"]

    # 공통 강점
    commons = []
    for i, c in enumerate(ig["common"], start=1):
        sup = " · ".join(c.get("support", [])) or "체계 간 종합 우선"
        tag = " (종합 우선순위)" if c.get("fallback") else ""
        commons.append(
            '<div class="fw-common">'
            f'<div class="fw-num">{i}</div>'
            '<div>'
            f'<div class="fw-common-t">{_esc(c["theme"])} · {c["avg"]}점{tag}</div>'
            f'<div class="fw-common-s">함께 높게 본 체계: {_esc(sup)} · 일치도 {c["agreement"]}%</div>'
            f'<div class="fw-common-x">{_esc(c["text"])}</div>'
            '</div></div>'
        )
    commons_html = "".join(commons)

    # 주의 신호
    warns = []
    for i, c in enumerate(ig["cautions"], start=1):
        warns.append(
            '<div class="fw-common fw-warn">'
            f'<div class="fw-num">{i}</div>'
            '<div>'
            f'<div class="fw-common-t">{_esc(c["theme"])} · 평균 {c["avg"]}점</div>'
            f'<div class="fw-common-s">낮게 본 체계: {_esc(" · ".join(c.get("systems", [])))}</div>'
            f'<div class="fw-common-x">{_esc(c["text"])}</div>'
            '</div></div>'
        )
    sys_c = "".join(
        f'<div class="fw-sec"><div class="fw-sec-title">{x.get("emoji", "")} {_esc(x["system"])}{_josa_iga(x["system"])} 짚은 한 줄</div>'
        f'<div class="fw-sec-body">{_esc(x["text"])}</div></div>'
        for x in ig.get("system_cautions", [])
    )
    warns_html = "".join(warns) + (
        f'<div class="fw-sec"><div class="fw-sec-title">🔍 체계별 한 줄 주의 신호</div>{sys_c}</div>'
    )

    # 2027 전략 3줄
    lines_html = "".join(f"<li>{_esc(x)}</li>" for x in y["three_lines"])
    rel_day_txt = "같은 기운" if y["day_rel"] == "같음" else y["day_rel"]
    rel_year_txt = "특별한 합충 없음" if y["year_rel"] == "무관" else y["year_rel"]

    # 교차 점수표
    sys_keys = ["classic", "modern", "astro", "numero", "mulsang"]
    head = "".join(f"<th>{_SYS_SHORT[k]}</th>" for k in sys_keys)
    rows = []
    for t, m in ig["matrix"].items():
        cells = []
        for k in sys_keys:
            v = m["scores"][k]
            cells.append(f'<td class="c" style="background:{_score_color(v)};">{v}</td>')
        avg_col = "#9ff0c4" if m["avg"] >= 80 else ("#ffe1a3" if m["avg"] >= 70 else ("#e9d6ab" if m["avg"] >= 60 else "#ffb4a6"))
        rows.append(
            f'<tr><td class="theme">{_esc(t)}</td>{"".join(cells)}'
            f'<td class="c" style="background:linear-gradient(180deg,#ffe9b8,#e6c17a);">{m["avg"]}</td></tr>'
            f'<tr><td></td><td colspan="6" style="text-align:right;font-size:12.5px;color:#9fb0cf;padding:0 4px 4px;">'
            f'체계 일치도 {m["agreement"]}% · 강하게 본 체계 {len(m["support"])}개</td></tr>'
        )
    table_html = (
        '<table class="fw-table">'
        f'<tr><th style="text-align:left;">5대 영역</th>{head}<th>평균</th></tr>'
        + "".join(rows) + '</table>'
        '<div class="fw-legend">각 칸은 0~100점으로 환산한 체계별 판단입니다. '
        '80 이상 밝은 녹색 · 70 이상 금빛 · 60 미만 붉은빛. 다섯 체계가 비슷하게 높으면 그 영역이 확실한 강점입니다.</div>'
    )

    return (
        '<div class="fw-hero">'
        '<div class="fw-kicker">💎 5대 체계 종합 통합 해석</div>'
        f'<div class="fw-grade"><b>종합 {overall}점</b><span>체계 일치도 {ig["agreement_avg"]}%</span></div>'
        f'<div class="fw-meta">{_esc(rep.get("pillars_label", ""))} · {_esc(rep.get("birth_label", ""))}</div>'
        '<div class="fw-ivory" style="text-align:left;margin-top:12px;">'
        '<div class="fw-sec-title">🧭 다섯 체계를 교차 분석한 한 단락</div>'
        f'<div class="fw-sec-body">{_esc(ig["summary"])}</div>'
        '</div></div>'

        '<div class="fw-card">'
        '<div class="fw-sec-title" style="font-size:18px;">💎 5대 체계 공통 강점 TOP 2</div>'
        f'{commons_html}</div>'

        '<div class="fw-card">'
        '<div class="fw-sec-title" style="font-size:18px;">⚠️ 서로 다른 관점이 짚어 주는 주의 신호</div>'
        f'{warns_html}</div>'

        '<div class="fw-card">'
        '<div class="fw-sec-title" style="font-size:18px;">🌅 2027 정미년(붉은 양의 해) 핵심 전략 3줄</div>'
        f'<div class="fw-grade"><b>{_esc(y["grade"])}</b><span>2027 {y["score"]}점</span></div>'
        f'<div class="fw-meta" style="text-align:center;">정미년 천간 丁(정화)은 <b style="color:#f7dc9c;">{_esc(y["ding_god"] or "-")}</b>, '
        f'지지 未(미토)는 <b style="color:#f7dc9c;">{_esc(y["wei_god"] or "-")}</b> — '
        f'일지와 {_esc(rel_day_txt)}, 연지와 {_esc(rel_year_txt)}</div>'
        f'<ol class="fw-ol">{lines_html}</ol>'
        '<div class="fw-ivory"><div class="fw-sec-title">✅ 오늘 바로 할 1가지</div>'
        f'<div class="fw-sec-body">{_esc(y["today_one"])}</div></div>'
        '</div>'

        '<div class="fw-card">'
        '<div class="fw-sec-title" style="font-size:18px;">📊 5대 체계 × 5대 영역 교차 점수표</div>'
        f'{table_html}</div>'
    )


def fiveway_v3_html(v3):
    """엔진 v3 첫 화면 — 그림으로 보는 내 사주(60갑자 물상) · 4대 장면 · 오행 균형 · 4주 십이운성 · 신살 47종."""
    if not v3:
        return ""
    il = v3.get("ilju") or {}
    sal = v3.get("shinsal") or []
    by_id = {x["id"]: x for x in sal}
    top_ids = v3.get("top") or []
    top_full = [by_id[i] for i in top_ids if i in by_id]
    badges = "".join(f'<span class="v3-badge">✦ {_esc(x["name"])}</span>' for x in top_full[:5])

    scenes = v3.get("scenes") or {}
    sc = ("<div class='v3-grid2'>"
          f'<div class="v3-scene-card"><span>💼 직업 물상</span><p>{_esc(scenes.get("job", ""))}</p></div>'
          f'<div class="v3-scene-card"><span>💰 재물 물상</span><p>{_esc(scenes.get("money", ""))}</p></div>'
          f'<div class="v3-scene-card"><span>💞 인연 물상</span><p>{_esc(scenes.get("love", ""))}</p></div>'
          f'<div class="v3-scene-card"><span>🗓️ 2027 정미년 물상</span><p>{_esc(scenes.get("y2027", ""))}</p></div>'
          '</div>')

    counts = v3.get("counts") or {}
    bal_rows = []
    for e in ("목", "화", "토", "금", "수"):
        c = int(counts.get(e, 0) or 0)
        pct = 0 if c == 0 else max(10, min(100, int(c / 8 * 100)))
        cls = ' class="low"' if c <= 1 else ""
        bal_rows.append(
            f'<div class="v3-bal-row"><span class="v3-bal-e">{e}</span>'
            f'<span class="v3-bal-bar"><i{cls} style="width:{pct}%"></i></span>'
            f'<span class="v3-bal-n">{c}개</span></div>'
        )
    bal_notes = "".join(f"<li>{_esc(x.get('text', ''))}</li>" for x in (v3.get("balance") or []))

    tw = v3.get("twelve") or {}
    bong = tw.get("bong") or []
    tw_cards = []
    for r in bong:
        short_pos = str(r.get("pos", ""))[:1]
        tw_cards.append(
            f'<details class="v3-tw-card"><summary><b>{_esc(short_pos)}주</b> {_esc(r.get("branch", ""))} · '
            f'<em>{_esc(r.get("stage", ""))}</em><span class="v3-tw-energy">{r.get("energy", 0)}점 · 탭해서 펼치기</span></summary>'
            f'<p>🖼️ {_esc(r.get("analogy", ""))}</p>'
            f'<p>💪 <b>강점</b> {_esc(r.get("strength", ""))}</p>'
            f'<p>⚠️ <b>조심</b> {_esc(r.get("caution", ""))}</p></details>'
        )
    rhy = " → ".join(f'{str(r.get("pos", ""))[:1]}({_esc(r.get("stage", ""))})' for r in bong)
    geo = " · ".join(f'{str(g.get("pos", ""))[:1]} {_esc(g.get("stage", ""))}' for g in (tw.get("geo") or []) if g.get("stage"))

    def sal_detail(x, open_=False):
        pos = " · ".join(x.get("pos") or [])
        return (
            f'<details class="v3-sal"{" open" if open_ else ""}><summary><b>{_esc(x["name"])}</b> '
            f'<small>{_esc(x.get("hanja", ""))}</small><span class="v3-pos">{_esc(pos)}</span></summary>'
            f'<p>📍 <b>위치</b> {_esc(pos)}</p>'
            f'<p>💡 <b>한 줄 뜻</b> {_esc(x.get("short", ""))}</p>'
            f'<p>💪 <b>실생활 강점</b> {_esc(x.get("strength", ""))}</p>'
            f'<p>⚠️ <b>조심할 점</b> {_esc(x.get("caution", ""))}</p>'
            f'<p>🗓️ <b>2027 활용법</b> {_esc(x.get("use2027", ""))}</p></details>'
        )

    top_html = "".join(sal_detail(x) for x in top_full)
    cats = ["귀인·길신", "록·재물·명예", "매력·예술·카리스마", "변동·이동·돌파", "관계·주의·성찰"]
    cat_html = []
    for cat in cats:
        items = [x for x in sal if x.get("cat") == cat]
        if not items:
            continue
        cat_html.append(f'<div class="v3-cat">{_esc(cat)} · {len(items)}개</div>' + "".join(sal_detail(x) for x in items))
    all_html = (
        f'<details class="v3-all-sal"><summary>🗂️ 전체 신살 {len(sal)}개 모두 보기 (카테고리별 · 위치·뜻·강점·주의·2027)</summary>'
        + "".join(cat_html) + '</details>'
    )

    return (
        '<div class="v3-hero">'
        '<div class="v3-kick">🖼️ 그림으로 보는 내 사주 · 물상 & 핵심 신살</div>'
        f'<div class="v3-pillar">일주 <b>{_esc(il.get("pillar", ""))}({_esc(il.get("hangul", ""))})</b></div>'
        f'<div class="v3-nick">{_esc(il.get("nick", ""))}</div>'
        f'<div class="v3-scene">{_esc(il.get("scene", ""))}</div>'
        f'<div class="v3-char">✨ 나만의 신살 캐릭터 — {_esc(v3.get("character", ""))}</div>'
        f'<div class="v3-badges">{badges}</div>'
        '</div>'

        '<div class="fw-card">'
        '<div class="v3-sec-t">🎬 4대 물상 장면 — 직업 · 재물 · 인연 · 2027</div>'
        f'{sc}'
        '</div>'

        '<div class="fw-card">'
        '<div class="v3-sec-t">🌡️ 오행 물상 균형 — 넘치면 덜어 내고, 비면 채우고</div>'
        f'<div class="v3-bal">{"".join(bal_rows)}</div>'
        f'<ul class="v3-bal-notes">{bal_notes}</ul>'
        '</div>'

        '<div class="fw-card">'
        '<div class="v3-sec-t">🌱 4주 십이운성 — 인생 리듬 4단계 (일간 기준 봉법)</div>'
        f'<div class="v3-tw-grid">{"".join(tw_cards)}</div>'
        f'<div class="v3-tw-geo">🧭 리듬: {_esc(rhy)}</div>'
        f'<div class="v3-tw-geo">🔁 거법(일지 기준 보조): {_esc(geo)}</div>'
        '</div>'

        '<div class="fw-card">'
        f'<div class="v3-sec-t">✨ 핵심 신살 — 내 명식에서 찾은 {len(sal)}개 중 으뜸 {len(top_full)}개</div>'
        f'{top_html}'
        f'{all_html}'
        '<p class="v3-notice">※ 신살은 사주를 이해하는 참고 창이에요. 어떤 신살도 나쁜 운을 확정하지 않습니다.</p>'
        '</div>'
    )


def fiveway_gaewoon_html(v3):
    """엔진 v3 — 오늘 바로 쓰는 개운 · 생활 비방 · 풍수 처방전."""
    if not v3:
        return ""
    g = v3.get("gaewoon") or {}
    el = g.get("el") or {}
    fs = g.get("fengshui") or {}
    kv = lambda k, v: f'<div class="v3-kv"><span>{_esc(k)}</span><div>{_esc(v)}</div></div>'
    gw_rows = (
        kv("색·패션", f'{el.get("color", "")} · {el.get("fashion", "")}')
        + kv("음식·차", el.get("food", ""))
        + kv("시간·계절", el.get("time", ""))
        + kv("운동·취미", el.get("exercise", ""))
        + kv("마음 습관", el.get("habit", ""))
        + kv("피할 것", g.get("gi_avoid", ""))
        + kv("조후 팁", g.get("johu_tip", ""))
    )
    bubang = "".join(f"<li>{_esc(x)}</li>" for x in (g.get("bubang") or []))
    fs_rows = (
        kv("길방위", fs.get("good", "")) + kv("주의 방위", fs.get("bad", ""))
        + kv("현관", fs.get("entry", "")) + kv("침실", fs.get("bed", ""))
        + kv("책상·일터", fs.get("desk", "")) + kv("부엌·거실", fs.get("kitchen", ""))
        + kv("2027 특별", fs.get("p2027", ""))
    )
    rx = "".join(f'<li><b>{_esc(x.get("name", ""))}</b> — {_esc(x.get("text", ""))}</li>' for x in (g.get("rx") or []))
    return (
        '<div class="v3-hero v3-gw">'
        '<div class="v3-kick">🧭 오늘 바로 쓰는 개운 · 생활 비방 · 풍수 처방전</div>'
        f'<div class="v3-gw-sub">내 용신 <b>{_esc(g.get("yong", ""))}</b> · 희신 <b>{_esc(g.get("hee", ""))}</b> · 기신 <b>{_esc(g.get("gi", ""))}</b> · 조후 <b>{_esc(g.get("johu", ""))}</b></div>'
        '<div class="v3-sec-t">① 실질 개운 — 생활·습관·타이밍</div>'
        f'{gw_rows}'
        '<div class="v3-sec-t">② 전통 생활 비방 — 집에서 바로 실천</div>'
        f'<ul class="v3-ul">{bubang}</ul>'
        f'<p class="v3-notice">{_esc(g.get("notice", ""))}</p>'
        '<div class="v3-sec-t">③ 풍수 대안 — 집·방·사무실 배치</div>'
        f'{fs_rows}'
        '<div class="v3-sec-t">④ 신살별 맞춤 처방 — 이 기운을 이렇게 풀면 복이 돼요</div>'
        f'<ul class="v3-ul">{rx}</ul>'
        '</div>'
    )


def share_button_html(text, label="📋 결과 공유 문구 복사", share_title="나운명리 5대 통합 사주풀이"):
    tx = _esc(text)
    js_text = _json.dumps(text, ensure_ascii=False)
    js_title = _json.dumps(share_title, ensure_ascii=False)
    return """<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  *{box-sizing:border-box} html,body{margin:0;padding:0;background:transparent;font-family:'Noto Sans KR',-apple-system,BlinkMacSystemFont,sans-serif}
  .sh{display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:center;padding:6px 2px}
  button{flex:1 1 46%;min-height:52px;border-radius:14px;border:1.5px solid #f7dc9c;font-size:16px;font-weight:900;cursor:pointer;
    background:linear-gradient(180deg,#ffe9b8,#e6c17a);color:#14213d;padding:10px 12px;font-family:inherit}
  button.alt{background:linear-gradient(180deg,#132242,#0b1428);color:#f7dc9c}
  button:active{transform:scale(.97)}
  .ok{width:100%;text-align:center;font-size:15px;font-weight:800;color:#9ff0c4;min-height:20px}
  textarea{position:fixed;left:-9999px;top:0;width:10px;height:10px;opacity:0}
</style></head><body>
<div class="sh">
  <button id="bCopy">__LABEL__</button>
  <button id="bShare" class="alt">📤 카톡·문자로 보내기</button>
  <div class="ok" id="ok"></div>
</div>
<textarea id="ta" readonly>__TX__</textarea>
<script>
var TXT = __JS_TEXT__, TITLE = __JS_TITLE__;
function done(m){ var o=document.getElementById('ok'); o.textContent=m; setTimeout(function(){ if(o.textContent===m) o.textContent=''; }, 3000); }
function copyText(){
  var ta=document.getElementById('ta'); ta.value=TXT; ta.focus(); ta.select(); ta.setSelectionRange(0, TXT.length);
  var ok=false;
  try{ document.execCommand('copy'); ok=true; }catch(e){}
  if(!ok && navigator.clipboard){ navigator.clipboard.writeText(TXT).then(function(){done('✅ 복사됐어요! 카톡·문자·스레드·인스타에 붙여넣기 하세요.');},function(){done('아래 문구를 길게 눌러 직접 복사해 주세요.');}); return; }
  done(ok?'✅ 복사됐어요! 카톡·문자·스레드·인스타에 붙여넣기 하세요.':'아래 문구를 길게 눌러 직접 복사해 주세요.');
}
function shareIt(){
  if(navigator.share){ navigator.share({title:TITLE, text:TXT}).then(function(){done('공유 창을 열었어요!');},function(){}); }
  else { copyText(); }
}
document.getElementById('bCopy').addEventListener('click', copyText);
document.getElementById('bShare').addEventListener('click', shareIt);
function postHeight(){ try{ parent.postMessage({isStreamlitMessage:true, type:"streamlit:setFrameHeight", height: Math.ceil(document.documentElement.scrollHeight)+12}, "*"); }catch(e){} }
window.addEventListener('load', postHeight); setTimeout(postHeight,200); setInterval(postHeight,500);
</script></body></html>""".replace("__TX__", tx).replace("__LABEL__", label).replace("__JS_TEXT__", js_text).replace("__JS_TITLE__", js_title)


# ==========================================================
# 2026-12-26 바이럴 좋아요·공유 카드 엔진 (단톡방 공유 + 1080 카드 이미지 + ❤️ 복 받아가기)
# - 55세 이상 모바일 사용자를 위한 큰 글씨·고대비 원탭 공유 컴포넌트
# - 타인 수를 지어내지 않는다: localStorage 누적값만 "내가 담은 복 N번"으로 표시
# - 전화·계좌·실명·이메일 등 개인정보는 넣지 않는다 (공개 URL만 사용)
# ==========================================================
def viral_share_html(share_text, share_title="나운명리 · 2027 무료 운세",
                     card_eyebrow="2027 정미년 · 나운명리",
                     card_title="", card_sub="", card_body="", card_body2="", card_kind="share",
                     heading="이 결과, 가족·친구에게 보여 주세요",
                     desc="카톡 단톡방·밴드·문자로 한 번에 보내세요. 3초면 확인돼요.",
                     invite_line="", pwa_url=PWA_URL):
    """원탭 공유(공유 문구 복사·공유 시트·1080 카드 PNG·링크 복사·❤️ 복 받아가기) HTML 컴포넌트."""
    tx = _esc(share_text)
    heading_h = _esc(heading)
    desc_h = _esc(desc)
    invite_h = ("<p class='nv-invite'>" + _esc(invite_line) + "</p>") if invite_line else ""
    js_text = _json.dumps(share_text, ensure_ascii=False).replace("</", "<\\/")
    js_title = _json.dumps(share_title, ensure_ascii=False).replace("</", "<\\/")
    js_pwa = _json.dumps(pwa_url, ensure_ascii=False).replace("</", "<\\/")
    card = {
        "eyebrow": card_eyebrow, "title": card_title, "sub": card_sub,
        "body": card_body, "body2": card_body2, "kind": card_kind,
    }
    js_card = _json.dumps(card, ensure_ascii=False).replace("</", "<\\/")
    return r"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  *{box-sizing:border-box} html,body{margin:0;padding:0;background:transparent;font-family:'Pretendard','Noto Sans KR','Apple SD Gothic Neo','Malgun Gothic',sans-serif;color:#f8f1e0}
  .nv-wrap{padding:4px 0 6px}
  .nv-card{position:relative;border-radius:20px;padding:18px 15px 16px;border:1.6px solid rgba(244,217,152,.7);background:radial-gradient(circle at 50% 0%,rgba(230,193,122,.18),transparent 62%),linear-gradient(165deg,#1b2d5e,#0b1530 70%);box-shadow:0 12px 30px rgba(0,0,0,.5);text-align:center}
  .nv-eyebrow{display:inline-block;margin:0 0 8px;padding:5px 13px;border-radius:999px;border:1px solid #f472b6;background:rgba(244,114,182,.12);color:#ffd6e4;font-size:14.5px;font-weight:900;line-height:1.4}
  .nv-title{margin:0 0 6px;font-family:'Hahmlet','Nanum Myeongjo','Noto Serif KR',Georgia,serif;font-weight:800;font-size:clamp(21px,5.6vw,25px);line-height:1.38;color:#fff;letter-spacing:-.01em;word-break:keep-all}
  .nv-desc{margin:0 0 12px;font-size:15.5px;line-height:1.6;font-weight:700;color:#e6dcc5;word-break:keep-all}
  .nv-preview{margin:0 0 12px;padding:12px;border-radius:14px;background:linear-gradient(180deg,#fdf9ef,#f7efdd);border:1.5px solid #d6bf8f;color:#17233c;font-size:15.5px;line-height:1.62;font-weight:700;text-align:left;word-break:keep-all;overflow-wrap:anywhere;user-select:text;-webkit-user-select:text;white-space:pre-wrap}
  .nv-btns{display:grid;gap:8px}
  .nv-row{display:grid;grid-template-columns:1fr 1fr;gap:8px}
  .nv-btn{display:flex;align-items:center;justify-content:center;min-height:56px;padding:8px 10px;border-radius:14px;font-family:inherit;font-weight:800;font-size:17px;line-height:1.3;cursor:pointer;text-align:center;border:1.5px solid #c79a45;background:linear-gradient(180deg,#16305a,#0f2240);color:#f8f1e0}
  .nv-btn.nv-primary{min-height:62px;font-size:19.5px;background:linear-gradient(180deg,#f8e0a6,#e9c678 46%,#d4a94e);color:#1a2338;border:2px solid #fbe9bd}
  .nv-btn:active,.nv-heart:active{transform:scale(.97)}
  .nv-status{min-height:1.35em;margin:8px 0 0;font-size:14.5px;font-weight:800;color:#9ff0c4;line-height:1.5}
  .nv-imgwrap{margin:10px 0 0}
  .nv-img{display:block;width:100%;max-width:330px;margin:0 auto;border-radius:14px;border:1.5px solid #e6c17a}
  .nv-imghint{margin:6px 0 0;font-size:13.5px;font-weight:700;color:#c9d4ea;line-height:1.5}
  .nv-invite{margin:10px 0 0;padding:10px 12px;border-radius:14px;border:1.5px dashed rgba(230,193,112,.55);background:rgba(230,193,112,.08);color:#ffe9b8;font-size:15px;font-weight:800;line-height:1.6;word-break:keep-all}
  .nv-heart{position:relative;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:1px;width:100%;min-height:76px;margin:10px 0 0;padding:8px 12px;border-radius:18px;border:2px solid #ff9ab5;background:radial-gradient(circle at 50% 0%,rgba(255,126,165,.18),transparent 65%),linear-gradient(180deg,#4a1731,#2a0f22);color:#fff;cursor:pointer;font-family:inherit}
  .nv-heart-icon{font-size:26px;line-height:1.1}
  .nv-heart-main{font-size:19px;font-weight:900;color:#ffd9e4;line-height:1.25}
  .nv-heart-n{font-size:14px;font-weight:800;color:#ffc4d4}
  .nv-heart.pop .nv-heart-icon{animation:nvHeartBeat .55s ease}
  @keyframes nvHeartBeat{0%{transform:scale(1)}35%{transform:scale(1.5)}70%{transform:scale(.9)}100%{transform:scale(1)}}
  .nv-pops{position:absolute;left:50%;bottom:96px;width:1px;height:1px;pointer-events:none}
  .nv-pop{position:absolute;left:0;bottom:0;font-size:24px;animation:nvPop 1.1s ease-out forwards}
  @keyframes nvPop{0%{opacity:0;transform:translate(-50%,0) scale(.6)}20%{opacity:1}100%{opacity:0;transform:translate(calc(-50% + var(--dx,0px)),-110px) scale(1.25)}}
  .nv-toast{position:fixed;left:50%;bottom:16px;transform:translateX(-50%) translateY(16px);z-index:80;max-width:calc(100% - 24px);padding:12px 16px;border-radius:14px;background:#07101ff7;border:1.5px solid #f4d998;color:#ffe9b8;font-weight:800;font-size:15.5px;line-height:1.45;text-align:center;opacity:0;pointer-events:none;transition:opacity .2s,transform .2s}
  .nv-toast.on{opacity:1;transform:translateX(-50%) translateY(0)}
  @media (max-width:359px){.nv-row{grid-template-columns:1fr}.nv-btn{font-size:16px}.nv-heart-main{font-size:18px}}
  @media (prefers-reduced-motion:reduce){.nv-pop{display:none}.nv-heart.pop .nv-heart-icon{animation:none}}
</style></head>
<body>
<div class="nv-wrap">
<section class="nv-card" id="nvcard" data-nv-card="nv1" aria-label="공유와 공감">
  <p class="nv-eyebrow">❤️ 공감 · 복 나눔</p>
  <h3 class="nv-title">__HEADING__</h3>
  <p class="nv-desc">__DESC__</p>
  <p class="nv-preview" id="nvPreview">__TX__</p>
  <div class="nv-btns">
    <button type="button" class="nv-btn nv-primary" id="bShare">📤 단톡방 공유하기</button>
    <div class="nv-row">
      <button type="button" class="nv-btn" id="bSave">🖼️ 결과 카드 이미지 저장</button>
      <button type="button" class="nv-btn" id="bCopy">📋 링크 복사</button>
    </div>
  </div>
  <p class="nv-status" id="nvStatus" role="status" aria-live="polite"></p>
  <div class="nv-imgwrap" id="nvImgWrap" hidden><img class="nv-img" id="nvImg" alt="공유 카드 미리보기"><p class="nv-imghint">↑ 이미지를 길게 눌러 저장하거나, 단톡방에 사진으로 보내 보세요.</p></div>
  __INVITE__
  <button type="button" class="nv-heart" id="bHeart" aria-pressed="false">
    <span class="nv-heart-icon" aria-hidden="true">❤️</span>
    <span class="nv-heart-main">복 받아가기</span>
    <span class="nv-heart-n" id="nvHeartN">내가 담은 복 0번</span>
  </button>
  <div class="nv-pops" id="nvPops" aria-hidden="true"></div>
</section>
</div>
<div class="nv-toast" id="nvToast" role="status" aria-live="polite"></div>
<script>
var TXT=__JS_TEXT__, TITLE=__JS_TITLE__, CARD=__JS_CARD__, PWA=__JS_PWA__;
var HEART_KEY='nawoon_viral_hearts_v1';
var SAN='"Pretendard","Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR","Noto Sans CJK KR",sans-serif';
var SER='"Hahmlet","Nanum Myeongjo","Noto Serif KR","Noto Serif CJK KR",Georgia,serif';
var card=document.getElementById('nvcard'), st=document.getElementById('nvStatus'), toastEl=document.getElementById('nvToast');
function say(msg){ st.textContent=msg; toastEl.textContent=msg; toastEl.classList.add('on'); if(window.__nvT)clearTimeout(window.__nvT); window.__nvT=setTimeout(function(){toastEl.classList.remove('on');},2800); }
function heartCount(){ var n=0; try{ n=parseInt(window.localStorage.getItem(HEART_KEY)||'0',10)||0; }catch(e){ n=window.__nvMem||0; } return n>0?n:0; }
function setHearts(n){ window.__nvMem=n; try{ window.localStorage.setItem(HEART_KEY,String(n)); }catch(e){} document.getElementById('nvHeartN').textContent='내가 담은 복 '+n+'번'; }
setHearts(heartCount());
function copyText(txt){
  var ok=false;
  try{ var ta=document.createElement('textarea'); ta.value=txt; ta.setAttribute('readonly',''); ta.style.position='fixed'; ta.style.top='0'; ta.style.left='0'; ta.style.width='1px'; ta.style.height='1px'; ta.style.opacity='0';
    document.body.appendChild(ta); ta.focus(); ta.select(); ta.setSelectionRange(0,txt.length); ok=document.execCommand('copy'); if(ta.parentNode)ta.parentNode.removeChild(ta); }catch(e){ ok=false; }
  if(!ok&&navigator.clipboard&&navigator.clipboard.writeText){ try{ navigator.clipboard.writeText(txt); return true; }catch(e2){} }
  return ok;
}
function downloadBlob(blob,name){
  try{ var url=URL.createObjectURL(blob); var a=document.createElement('a'); a.href=url; a.download=name; a.rel='noopener'; a.style.display='none'; document.body.appendChild(a); a.click(); setTimeout(function(){ if(a.parentNode)a.parentNode.removeChild(a); URL.revokeObjectURL(url); },1500); return true; }catch(e){ return false; }
}
function rr(x,cx,y,w,h,r){ var rd=Math.min(r,w/2,h/2); x.beginPath(); x.moveTo(cx+rd,y); x.lineTo(cx+w-rd,y); x.quadraticCurveTo(cx+w,y,cx+w,y+rd); x.lineTo(cx+w,y+h-rd); x.quadraticCurveTo(cx+w,y+h,cx+w-rd,y+h); x.lineTo(cx+rd,y+h); x.quadraticCurveTo(cx,y+h,cx,y+h-rd); x.lineTo(cx,y+rd); x.quadraticCurveTo(cx,y,cx+rd,y); x.closePath(); }
function wrapText(x,text,maxW){
  text=String(text==null?'':text).replace(/\s+/g,' ').trim(); if(!text)return [];
  var tokens=text.split(' '),lines=[],cur='';
  function pushChars(w){ for(var i=0;i<w.length;i++){ var ch=w.charAt(i),t=cur+ch; if(cur&&x.measureText(t).width>maxW){ lines.push(cur); cur=ch; } else cur=t; } if(cur){ lines.push(cur); cur=''; } }
  for(var k=0;k<tokens.length;k++){ var w=tokens[k],t2=cur?cur+' '+w:w; if(x.measureText(t2).width<=maxW){ cur=t2; } else { if(cur){ lines.push(cur); cur=''; } if(x.measureText(w).width>maxW)pushChars(w); else cur=w; } }
  if(cur)lines.push(cur); return lines;
}
function fitBlock(x,text,maxW,maxLines,maxSize,minSize,fontFn){
  var size=maxSize,lines=[];
  for(;size>=minSize;size-=4){ x.font=fontFn(size); lines=wrapText(x,text,maxW); if(lines.length<=maxLines)break; }
  if(size<minSize){ size=minSize; x.font=fontFn(size); lines=wrapText(x,text,maxW); }
  if(lines.length>maxLines){ lines=lines.slice(0,maxLines); var last=lines[maxLines-1]; x.font=fontFn(size); while(last.length>1&&x.measureText(last+'…').width>maxW){ last=last.slice(0,-1); } lines[maxLines-1]=last+'…'; }
  return {size:size,lines:lines};
}
function drawSeal(x,cx,cy,r){
  x.save(); x.beginPath(); x.arc(cx,cy,r+8,0,Math.PI*2); x.fillStyle='#b9463a'; x.fill();
  var g=x.createLinearGradient(cx-r,cy-r,cx+r,cy+r); g.addColorStop(0,'#fbe9bd'); g.addColorStop(.5,'#e6c17a'); g.addColorStop(1,'#c79a45');
  x.beginPath(); x.arc(cx,cy,r,0,Math.PI*2); x.fillStyle=g; x.fill(); x.lineWidth=3; x.strokeStyle='#fff1cf'; x.beginPath(); x.arc(cx,cy,r-11,0,Math.PI*2); x.stroke();
  x.fillStyle='#7a1b12'; x.font='900 '+Math.round(r*1.02)+'px '+SER; x.textAlign='center'; x.textBaseline='middle'; x.fillText('복',cx,cy+3); x.restore();
}
function drawCard(o){
  var W=1080,H=1080,c=document.createElement('canvas'); c.width=W; c.height=H; var x=c.getContext('2d');
  var g=x.createLinearGradient(0,0,0,H); g.addColorStop(0,'#0e1f44'); g.addColorStop(.5,'#0b1530'); g.addColorStop(1,'#1c1028'); x.fillStyle=g; x.fillRect(0,0,W,H);
  x.strokeStyle='rgba(230,193,112,0.07)'; x.lineWidth=2;
  for(var i=0;i<=15;i++){ var p=i*72; x.beginPath(); x.moveTo(p,0); x.lineTo(p,H); x.stroke(); x.beginPath(); x.moveTo(0,p); x.lineTo(W,p); x.stroke(); }
  var rg=x.createRadialGradient(W/2,40,10,W/2,40,780); rg.addColorStop(0,'rgba(230,193,112,0.30)'); rg.addColorStop(1,'rgba(230,193,112,0)'); x.fillStyle=rg; x.fillRect(0,0,W,H);
  x.strokeStyle='#e6c17a'; x.lineWidth=4; rr(x,30,30,W-60,H-60,38); x.stroke(); x.strokeStyle='rgba(230,193,112,0.42)'; x.lineWidth=2; rr(x,48,48,W-96,H-96,28); x.stroke();
  x.textBaseline='alphabetic'; x.textAlign='left'; x.fillStyle='#f4d998'; x.font='900 54px '+SER; x.fillText('나운명리',86,146);
  x.fillStyle='#c9d4ea'; x.font='700 27px '+SAN; x.fillText('29년 명리 · 무료 사주 앱',86,190);
  drawSeal(x,W-92-64,112,64);
  var eb=String(o.eyebrow||'').trim(), ey=282;
  if(eb){ var fs=34; x.font='800 '+fs+'px '+SAN; while(fs>20&&x.measureText(eb).width>W-260){ fs-=2; x.font='800 '+fs+'px '+SAN; } var tw=x.measureText(eb).width, pw=Math.min(W-168,tw+60); rr(x,84,ey-48,pw,70,35); x.fillStyle='rgba(230,193,112,0.16)'; x.fill(); x.lineWidth=2; x.strokeStyle='#e6c17a'; x.stroke(); x.fillStyle='#ffe9b8'; x.textAlign='left'; x.textBaseline='middle'; x.fillText(eb,114,ey-12); }
  var top=ey+46, bottomLimit=878;
  var bT=fitBlock(x,o.title||'',W-170,2,104,52,function(s){return '900 '+s+'px '+SER;});
  var bS=o.sub?fitBlock(x,o.sub,W-170,2,48,28,function(s){return '800 '+s+'px '+SAN;}):null;
  var bB=o.body?fitBlock(x,o.body,W-170,3,42,26,function(s){return '700 '+s+'px '+SAN;}):null;
  var bB2=o.body2?fitBlock(x,o.body2,W-170,2,34,22,function(s){return '600 '+s+'px '+SAN;}):null;
  var hT=bT.lines.length*bT.size*1.22, hS=bS?bS.lines.length*bS.size*1.36:0, hB=bB?bB.lines.length*bB.size*1.5:0, hB2=bB2?bB2.lines.length*bB2.size*1.44:0;
  var total=hT+(bS?26+hS:0)+(bB?28+hB:0)+(bB2?22+hB2:0);
  var y=top+Math.max(0,Math.floor((bottomLimit-top-total)/2));
  x.textAlign='center'; x.textBaseline='alphabetic';
  x.fillStyle='#ffffff'; x.font='900 '+bT.size+'px '+SER; for(i=0;i<bT.lines.length;i++){ x.fillText(bT.lines[i],W/2,y+bT.size*1.02); y+=bT.size*1.22; }
  if(bS){ y+=26; x.fillStyle='#ffd166'; x.font='800 '+bS.size+'px '+SAN; for(i=0;i<bS.lines.length;i++){ x.fillText(bS.lines[i],W/2,y+bS.size*1.05); y+=bS.size*1.36; } }
  if(bB){ y+=28; x.fillStyle='#f6f0e2'; x.font='700 '+bB.size+'px '+SAN; for(i=0;i<bB.lines.length;i++){ x.fillText(bB.lines[i],W/2,y+bB.size*1.14); y+=bB.size*1.5; } }
  if(bB2){ y+=22; x.fillStyle='#c9d4ea'; x.font='600 '+bB2.size+'px '+SAN; for(i=0;i<bB2.lines.length;i++){ x.fillText(bB2.lines[i],W/2,y+bB2.size*1.1); y+=bB2.size*1.44; } }
  x.strokeStyle='rgba(230,193,112,0.65)'; x.lineWidth=3; x.beginPath(); x.moveTo(110,906); x.lineTo(W-110,906); x.stroke(); x.textAlign='center';
  var bU=fitBlock(x,'3초 무료 확인 · nawoonone.github.io/nawoon-app',W-110,1,42,24,function(s){return '900 '+s+'px '+SAN;}); x.fillStyle='#ffd166'; x.font='900 '+bU.size+'px '+SAN; x.fillText(bU.lines[0]||'',W/2,974);
  x.fillStyle='#9fb0cc'; x.font='600 25px '+SAN; x.fillText('운세는 참고와 재미로 보는 정보예요 · AI 생성 콘텐츠 포함',W/2,1024);
  return c;
}
document.getElementById('bShare').addEventListener('click',function(){
  if(navigator.share){ try{ navigator.share({title:TITLE,text:TXT}).then(function(){ say('공유 창을 열었어요. 보낼 곳을 골라 주세요.'); },function(err){ if(err&&err.name==='AbortError')return; say(copyText(TXT)?'공유 문구와 링크를 복사했어요. 카톡 단톡방에 붙여 넣어 주세요.':'아래 공유 문구를 길게 눌러 복사해 주세요.'); }); return; }catch(e){} }
  say(copyText(TXT)?'공유 문구와 링크를 복사했어요. 카톡 단톡방에 붙여 넣어 주세요.':'아래 공유 문구를 길게 눌러 복사해 주세요.');
});
document.getElementById('bCopy').addEventListener('click',function(){
  say(copyText(PWA)?'링크가 복사되었어요. 카톡 대화창에 붙여 넣어 보세요.':'아래 공유 문구의 주소를 길게 눌러 복사해 주세요.');
});
document.getElementById('bSave').addEventListener('click',function(){
  var img=document.getElementById('nvImg'), wrap=document.getElementById('nvImgWrap');
  try{
    var c=drawCard(CARD), dataUrl=c.toDataURL('image/png'); img.src=dataUrl; wrap.hidden=false;
    var fname='nawoon-2027-card-'+String(CARD.kind||'share')+'.png';
    if(c.toBlob){ c.toBlob(function(blob){
      if(!blob){ say('결과 카드 이미지를 만들었어요. 위 이미지를 길게 눌러 저장해 주세요.'); return; }
      var file=null; try{ file=new File([blob],fname,{type:'image/png'}); }catch(e){ file=null; }
      if(file&&navigator.canShare&&navigator.canShare({files:[file]})&&navigator.share){
        navigator.share({files:[file],title:'나운명리 결과 카드',text:TXT}).then(function(){ say('결과 카드를 공유 창에 담았어요.'); },function(err){ if(err&&err.name==='AbortError')return; downloadBlob(blob,fname); say('결과 카드 이미지를 저장했어요! 단톡방에 사진으로 보내 보세요.'); });
      } else { downloadBlob(blob,fname); say('결과 카드 이미지를 저장했어요! 단톡방에 사진으로 보내 보세요.'); }
    },'image/png'); } else { say('결과 카드 이미지를 만들었어요. 위 이미지를 길게 눌러 저장해 주세요.'); }
  }catch(err){ say('카드 만들기에 실패했어요. 위 공유하기 버튼을 눌러 주세요.'); }
});
document.getElementById('bHeart').addEventListener('click',function(){
  var btn=this, n=heartCount()+1; setHearts(n); btn.classList.remove('pop'); void btn.offsetWidth; btn.classList.add('pop'); btn.setAttribute('aria-pressed','true');
  var wrap=document.getElementById('nvPops'), icons=['❤️','💖','💗','✨','🍀'];
  for(var i=0;i<6;i++){ (function(i){ var s=document.createElement('span'); s.className='nv-pop'; s.textContent=icons[i%icons.length]; s.style.setProperty('--dx',(Math.round(Math.random()*120-60))+'px'); s.style.animationDelay=(i*60)+'ms'; wrap.appendChild(s); s.addEventListener('animationend',function(){ if(s.parentNode)s.parentNode.removeChild(s); }); })(i); }
  say('복을 담아 드렸어요! 가족분께도 전해 주세요');
});
function postHeight(){ try{ parent.postMessage({isStreamlitMessage:true, type:"streamlit:setFrameHeight", height: Math.ceil(document.documentElement.scrollHeight)+14}, "*"); }catch(e){} }
window.addEventListener('load',postHeight); setTimeout(postHeight,250); setInterval(postHeight,700);
</script>
</body></html>""".replace("__HEADING__", heading_h).replace("__DESC__", desc_h).replace("__INVITE__", invite_h).replace("__TX__", tx).replace("__JS_TEXT__", js_text).replace("__JS_TITLE__", js_title).replace("__JS_CARD__", js_card).replace("__JS_PWA__", js_pwa)



# ==========================================================
# 출석 스탬프 · 오늘의 해피 미션 (localStorage)
# ==========================================================
def stamps_html():
    return """<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;700;900&display=swap" rel="stylesheet">
<style>
  *{box-sizing:border-box} html,body{margin:0;padding:0;background:transparent;font-family:'Noto Sans KR',-apple-system,BlinkMacSystemFont,sans-serif;color:#f3efe6}
  .wrap{border:1.5px solid rgba(230,193,122,.55);border-radius:20px;padding:14px 13px 12px;margin:4px 0;
    background:radial-gradient(circle at 90% 0%,rgba(230,193,122,.16),transparent 55%),linear-gradient(165deg,#16265a,#0b1530)}
  .t{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}
  .t b{font-size:17.5px;color:#f7dc9c;font-weight:900}
  .streak{font-size:14px;font-weight:800;color:#14213d;background:linear-gradient(180deg,#ffe9b8,#e6c17a);border-radius:999px;padding:4px 11px}
  .stamps{display:grid;grid-template-columns:repeat(7,1fr);gap:5px;margin:11px 0 4px}
  .st{border:1px solid rgba(230,193,122,.32);border-radius:12px;padding:6px 1px 4px;text-align:center;background:rgba(230,193,122,.06)}
  .st.on{background:linear-gradient(180deg,#ffe9b8,#e6c17a);border-color:#f7dc9c}
  .st .w{font-size:11px;color:#b5bfd3;font-weight:700}.st.on .w{color:#6b4d12}
  .st .d{font-size:14px;font-weight:900;color:#fff}.st.on .d{color:#14213d}
  .st .m{font-size:15px;line-height:1.2}.st.on .m{color:#14213d}
  .badge{font-size:13.5px;color:#c9d4ea;line-height:1.6;margin:4px 0 8px}
  .badge b{color:#f7dc9c}
  .mis{border-top:1px dashed rgba(230,193,122,.3);padding-top:10px;margin-top:6px}
  .mis h4{margin:0 0 6px;font-size:15.5px;color:#f7dc9c;font-weight:900}
  .mi{display:flex;align-items:flex-start;gap:8px;padding:7px 9px;border-radius:12px;margin-bottom:6px;cursor:pointer;
    background:rgba(230,193,122,.07);border:1px solid rgba(230,193,122,.22);font-size:15px;line-height:1.5;color:#ece7db;user-select:none}
  .mi .box{flex:none;width:22px;height:22px;border-radius:7px;border:2px solid #e6c17a;display:flex;align-items:center;justify-content:center;font-size:14px;color:#14213d;font-weight:900;margin-top:1px}
  .mi.on{background:rgba(230,193,122,.2);border-color:#f7dc9c}
  .mi.on .box{background:linear-gradient(180deg,#ffe9b8,#e6c17a)}
  .mi.on span{color:#fff;font-weight:700}
  .all{margin-top:8px;text-align:center;font-size:15px;font-weight:900;color:#9ff0c4;min-height:22px}
</style></head><body>
<div class="wrap">
  <div class="t"><b>🎟 출석 스탬프 · 오늘의 해피 미션</b><span class="streak" id="streak">1일째</span></div>
  <div class="stamps" id="stamps"></div>
  <div class="badge" id="badge"></div>
  <div class="mis">
    <h4>🌞 오늘의 해피 미션 (하나씩 체크)</h4>
    <div id="missions"></div>
    <div class="all" id="all"></div>
  </div>
</div>
<script>
var KEY='nawoon_stamps_v1';
function kstNow(){ return new Date(Date.now()+32400000); }
function dstr(d){ var y=d.getUTCFullYear(), m=d.getUTCMonth()+1, dd=d.getUTCDate(); return y+'-'+(m<10?'0':'')+m+'-'+(dd<10?'0':'')+dd; }
function dayNum(s){ var p=s.split('-'); return Math.floor(Date.UTC(+p[0],+p[1]-1,+p[2])/86400000); }
function load(){ try{ var o=JSON.parse(localStorage.getItem(KEY)||'{}'); if(!o||typeof o!=='object') o={}; if(!Array.isArray(o.dates)) o.dates=[]; if(!o.missions||typeof o.missions!=='object') o.missions={}; return o; }catch(e){ return {dates:[],missions:{}}; } }
function save(o){ try{ localStorage.setItem(KEY, JSON.stringify(o)); }catch(e){} }
var TODAY=dstr(kstNow());
var MISSION_LIST=['오늘의 한 줄 운세 읽기','5대 통합 풀이 한 탭 읽기','복채·미니게임 하나 즐기기','운명 일기에 한 줄 쓰기','고마운 사람에게 연락 한 번'];
var mem={dates:[],missions:{}};

function calcStreak(dates){
  var set={}; dates.forEach(function(d){set[d]=1;});
  var n=0, cur=dayNum(TODAY);
  if(!set[TODAY]) cur-=1;
  while(set[dstrFromNum(cur)]){ n++; cur--; }
  return n;
}
function dstrFromNum(n){ var d=new Date(n*86400000); var y=d.getUTCFullYear(), m=d.getUTCMonth()+1, dd=d.getUTCDate(); return y+'-'+(m<10?'0':'')+m+'-'+(dd<10?'0':'')+dd; }

function render(){
  var st=load();
  if(st.dates.indexOf(TODAY)<0){ st.dates.push(TODAY); save(st); }
  var todayM = st.missions[TODAY] || MISSION_LIST.map(function(){return false;});
  st.missions[TODAY]=todayM;
  var streak=calcStreak(st.dates);
  document.getElementById('streak').textContent = streak + '일 연속 🔥';
  var wk=['일','월','화','수','목','금','토'];
  var html='';
  for(var i=6;i>=0;i--){
    var dn=dayNum(TODAY)-i, ds=dstrFromNum(dn), d=new Date(dn*86400000);
    var on=st.dates.indexOf(ds)>=0;
    html+='<div class="st'+(on?' on':'')+'"><div class="w">'+wk[d.getUTCDay()]+'</div><div class="d">'+d.getUTCDate()+'</div><div class="m">'+(on?'✅':'·')+'</div></div>';
  }
  document.getElementById('stamps').innerHTML=html;
  var b='';
  if(streak>=30) b='💎 <b>30일 연속 전설 배지</b> 달성! 꾸준함이 운을 부릅니다.';
  else if(streak>=7) b='🥇 <b>7일 연속 행운 배지</b> 달성! 내일도 이어가요.';
  else if(streak>=3) b='🥉 <b>3일 연속 행운 배지</b> 달성! '+(30-streak)+'일 더 오면 전설 배지!';
  else b='내일도 오시면 <b>'+(3-streak)+'일 뒤 3일 연속 행운 배지</b>를 드려요!';
  document.getElementById('badge').innerHTML=b;
  var mh='';
  MISSION_LIST.forEach(function(m,i){
    mh+='<div class="mi'+(todayM[i]?' on':'')+'" data-i="'+i+'"><div class="box">'+(todayM[i]?'✓':'')+'</div><span>'+m+'</span></div>';
  });
  document.getElementById('missions').innerHTML=mh;
  var done=todayM.filter(function(x){return x;}).length;
  document.getElementById('all').textContent = done===MISSION_LIST.length ? '🎉 오늘의 해피 미션 완성! 오늘 운을 다 챙기셨어요.' : (done+'/'+MISSION_LIST.length+' 완료 — 천천히 하나씩 해보세요.');
  Array.prototype.forEach.call(document.querySelectorAll('.mi'), function(el){
    el.addEventListener('click', function(){
      var st2=load(); var arr=st2.missions[TODAY]||MISSION_LIST.map(function(){return false;});
      var i=+el.getAttribute('data-i'); arr[i]=!arr[i]; st2.missions[TODAY]=arr; save(st2); render();
    });
  });
}
render();
function postHeight(){ try{ parent.postMessage({isStreamlitMessage:true, type:"streamlit:setFrameHeight", height: Math.ceil(document.documentElement.scrollHeight)+12}, "*"); }catch(e){} }
window.addEventListener('load', postHeight); setTimeout(postHeight,200); setInterval(postHeight,700);
</script></body></html>"""


# ==========================================================
# 📺 나운명리 극장
# ==========================================================
_THEATER_VIDEOS = [
    {"id": "akX5-57gzFE", "title": "왜 우리는 결국 사주를 펼쳐 보게 될까", "meta": "10분 시네마틱",
     "desc": "운명 앞에서 흔들릴 때 우리는 왜 다시 사주를 펼쳐 보게 되는지 — 나운명리의 시선으로 담은 10분 장편.", "badge": "장편"},
    {"id": "RwF-9ZQkaQU", "title": "왜 나만 이렇게 힘들까? 당신 잘못이 아닙니다", "meta": "지혜 한 편",
     "desc": "지친 마음에 건네는 위로와 지혜의 오디오북. 잠시 숨을 고르고 들어 보세요.", "badge": "오디오북"},
    {"id": "ZT8xqrhiC6A", "title": "연작 드라마 1~7화 몰아보기", "meta": "연작 드라마",
     "desc": "사주를 모티프로 한 연작 드라마 1~7화를 한 번에 이어 보기.", "badge": "몰아보기"},
    {"id": "GAHCH6Coa5Y", "title": "연작 드라마 14화", "meta": "쇼츠",
     "desc": "짧고 강렬한 연작 드라마 14화 — 쇼츠로 빠르게 감상하세요.", "badge": "Shorts",
     "link": "https://youtube.com/shorts/GAHCH6Coa5Y"},
    {"id": "LxXpwC6yIrw", "title": "결혼식 날 훅", "meta": "단편",
     "desc": "결혼식 날의 반전 — 한 편의 짧은 이야기로 보는 인연과 선택.", "badge": "이야기"},
]


def theater_intro_html():
    return (
        '<div class="fw-empty">'
        '<h3>📺 나운명리 유튜브 극장</h3>'
        '<p>사주를 이야기와 영상으로 만나는 공간입니다. 위 플레이어에서 영상을 바로 보거나, '
        '아래 카드를 눌러 재생 목록을 바꿔 보세요.</p>'
        '</div>'
    )


def theater_html():
    vids = _THEATER_VIDEOS
    cards = []
    for i, v in enumerate(vids):
        link = v.get("link") or f"https://youtu.be/{v['id']}"
        cards.append(
            f'<div class="vcard{" playing" if i == 0 else ""}" data-idx="{i}">'
            f'<div class="vthumb"><img loading="lazy" src="https://i.ytimg.com/vi/{v["id"]}/hqdefault.jpg" alt="{_esc(v["title"])}">'
            f'<span class="vplay">▶</span></div>'
            f'<div class="vbody"><div class="vbadge">{_esc(v["badge"])} · {_esc(v["meta"])}</div>'
            f'<div class="vtitle">{_esc(v["title"])}</div><div class="vdesc">{_esc(v["desc"])}</div>'
            f'<a class="vlink" href="{link}" target="_blank" rel="noopener" onclick="event.stopPropagation()">YouTube에서 크게 보기 ↗</a>'
            '</div></div>'
        )
    data_js = _json.dumps([{"id": v["id"], "title": v["title"], "meta": v["meta"],
                            "link": v.get("link") or f"https://youtu.be/{v['id']}"} for v in vids], ensure_ascii=False)
    return """<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;700;900&family=Noto+Serif+KR:wght@700;900&display=swap" rel="stylesheet">
<style>
  *{box-sizing:border-box} html,body{margin:0;padding:0;background:transparent;font-family:'Noto Sans KR',-apple-system,BlinkMacSystemFont,sans-serif;color:#f3efe6}
  .wrap{max-width:560px;margin:0 auto;padding:2px 2px 8px}
  .player{border:1.5px solid rgba(230,193,122,.6);border-radius:20px;overflow:hidden;background:#0b1530;box-shadow:0 14px 34px rgba(0,0,0,.5)}
  .frame{position:relative;padding-top:56.25%;background:#000}
  .frame iframe{position:absolute;inset:0;width:100%;height:100%;border:0}
  .now{padding:12px 13px 12px}
  .now .k{font-size:13.5px;font-weight:800;color:#f7dc9c;letter-spacing:.02em}
  .now .t{font-family:'Noto Serif KR',serif;font-size:19px;font-weight:900;color:#fff;line-height:1.4;margin:4px 0 6px;word-break:keep-all}
  .row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
  .btn{display:inline-flex;align-items:center;justify-content:center;min-height:46px;padding:9px 13px;border-radius:12px;font-size:14.5px;font-weight:900;
    text-decoration:none!important;cursor:pointer;border:1.5px solid #f7dc9c;background:linear-gradient(180deg,#ffe9b8,#e6c17a);color:#14213d!important;font-family:inherit}
  .btn.alt{background:#0b1530;color:#f7dc9c!important;border-color:rgba(230,193,122,.6)}
  .btn:active{transform:scale(.97)}
  .sub-cta{margin:12px 0 6px;display:flex;gap:8px;flex-wrap:wrap}
  .sub-cta .btn{flex:1 1 46%}
  .list{margin-top:12px;display:flex;flex-direction:column;gap:10px}
  .vcard{display:flex;gap:10px;border:1.5px solid rgba(230,193,122,.36);border-radius:18px;overflow:hidden;background:linear-gradient(165deg,#14244c,#0b1530);cursor:pointer;transition:border-color .2s,transform .2s}
  .vcard:hover{border-color:#f7dc9c;transform:translateY(-2px)}
  .vcard.playing{border-color:#f7dc9c;box-shadow:0 0 0 2px rgba(230,193,122,.25)}
  .vthumb{position:relative;flex:none;width:150px;background:#000}
  .vthumb img{width:100%;height:100%;object-fit:cover;display:block;min-height:96px}
  .vplay{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:36px;height:36px;border-radius:50%;background:rgba(11,21,48,.82);border:1.5px solid #f7dc9c;color:#f7dc9c;display:flex;align-items:center;justify-content:center;font-size:15px}
  .vbody{padding:9px 10px 9px 0;min-width:0}
  .vbadge{font-size:12.5px;font-weight:800;color:#f7dc9c}
  .vtitle{font-family:'Noto Serif KR',serif;font-size:16px;font-weight:900;color:#fff;line-height:1.4;margin:2px 0 3px;word-break:keep-all}
  .vdesc{font-size:13.5px;line-height:1.55;color:#c9d4ea;word-break:keep-all}
  .vlink{display:inline-block;margin-top:4px;font-size:13px;font-weight:800;color:#f7dc9c!important;text-decoration:underline}
  .copied{font-size:14px;font-weight:800;color:#9ff0c4;min-height:20px;margin-top:6px}
  .note{font-size:13px;color:#9fb0cf;line-height:1.6;margin-top:10px}
  @media (max-width:390px){.vthumb{width:118px}}
</style></head><body>
<div class="wrap">
  <div class="player">
    <div class="frame"><iframe id="yt" src="https://www.youtube-nocookie.com/embed/akX5-57gzFE?rel=0" title="나운명리 극장" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe></div>
    <div class="now">
      <div class="k" id="nowMeta">10분 시네마틱 장편</div>
      <div class="t" id="nowTitle">왜 우리는 결국 사주를 펼쳐 보게 될까</div>
      <div class="row">
        <a class="btn" id="openYt" href="https://youtu.be/akX5-57gzFE" target="_blank" rel="noopener">▶ YouTube에서 보기</a>
        <button class="btn alt" id="shareBtn">🔗 이 영상 공유</button>
      </div>
      <div class="copied" id="copied"></div>
    </div>
  </div>
  <div class="sub-cta">
    <a class="btn" href="__YT_SUB__" target="_blank" rel="noopener">🔔 나운명리 채널 구독하기</a>
    <a class="btn alt" href="__PWA__" target="_blank" rel="noopener">📱 무료 명리 앱</a>
  </div>
  <div class="list" id="list">__CARDS__</div>
  <div class="note">영상이 보이지 않으면 'YouTube에서 보기'를 눌러 주세요. 구독하시면 새 이야기가 올라올 때 가장 먼저 만나실 수 있어요.</div>
</div>
<script>
var VIDS = __DATA__;
var cur = 0;
function setVideo(i){
  cur = i; var v = VIDS[i];
  document.getElementById('yt').src = 'https://www.youtube-nocookie.com/embed/' + v.id + '?rel=0&autoplay=1';
  document.getElementById('nowMeta').textContent = v.meta;
  document.getElementById('nowTitle').textContent = v.title;
  document.getElementById('openYt').href = v.link;
  var cards = document.querySelectorAll('.vcard');
  for(var k=0;k<cards.length;k++){ cards[k].classList.toggle('playing', k===i); }
  postHeight();
}
function bindCards(){
  var cards = document.querySelectorAll('.vcard');
  for(var k=0;k<cards.length;k++){
    (function(kk){ cards[kk].addEventListener('click', function(){ setVideo(kk); }); })(k);
  }
}
function copyShare(){
  var v = VIDS[cur], txt = v.title + ' | 나운명리 유튜브 극장 ' + v.link;
  var ta = document.createElement('textarea'); ta.value = txt; document.body.appendChild(ta); ta.select();
  var ok = false; try{ ok = document.execCommand('copy'); }catch(e){}
  document.getElementById('copied').textContent = ok ? '✅ 영상 링크가 복사됐어요! 친구에게 보내 보세요.' : ('링크: ' + v.link);
  document.body.removeChild(ta);
  setTimeout(function(){ document.getElementById('copied').textContent=''; }, 3000);
}
document.getElementById('shareBtn').addEventListener('click', copyShare);
bindCards();
function postHeight(){ try{ parent.postMessage({isStreamlitMessage:true, type:"streamlit:setFrameHeight", height: Math.ceil(document.documentElement.scrollHeight)+12}, "*"); }catch(e){} }
window.addEventListener('load', postHeight); setTimeout(postHeight,200); setInterval(postHeight,700);
</script></body></html>""".replace("__CARDS__", "".join(cards)).replace("__DATA__", data_js).replace("__YT_SUB__", YT_CHANNEL_SUB).replace("__PWA__", PWA_URL)


# ==========================================================
# 📔 나의 운명 일기
# ==========================================================
def diary_intro_html():
    return (
        '<div class="fw-empty">'
        '<h3>📔 나의 운명 일기 — 고민을 쓰면, 오늘의 피드백이 돌아와요</h3>'
        '<p>날짜·기분·카테고리를 고르고 고민이나 생각을 자유롭게 적어 보세요. 저장하면 '
        '<b style="color:#f7dc9c;">오늘의 키워드·기분·카테고리에 맞춘 따뜻한 3줄 피드백</b>과 '
        '지난 일기 타임라인·기분 통계·검색·내보내기를 바로 쓸 수 있습니다.</p>'
        '<ul><li>🔒 이 일기는 <b>내 브라우저에만</b> 저장됩니다. 서버로 보내지 않아요.</li>'
        '<li>📤 내보내기(복사·텍스트 저장)로 언제든 백업할 수 있습니다.</li></ul>'
        '</div>'
    )


def diary_html():
    return """<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;700;900&family=Noto+Serif+KR:wght@700;900&display=swap" rel="stylesheet">
<style>
  *{box-sizing:border-box} html,body{margin:0;padding:0;background:transparent;font-family:'Noto Sans KR',-apple-system,BlinkMacSystemFont,sans-serif;color:#f3efe6}
  .wrap{max-width:560px;margin:0 auto;padding:2px 2px 10px}
  .card{border:1.5px solid rgba(230,193,122,.5);border-radius:20px;padding:14px 13px;margin-bottom:10px;
    background:radial-gradient(circle at 92% 0%,rgba(230,193,122,.14),transparent 55%),linear-gradient(165deg,#16265a,#0b1530);box-shadow:0 10px 26px rgba(0,0,0,.4)}
  label.fl{display:block;font-size:14.5px;font-weight:900;color:#f7dc9c;margin:10px 0 5px}
  label.fl:first-child{margin-top:0}
  input[type=date],textarea{width:100%;background:#101a30;border:1.5px solid rgba(230,193,122,.5);border-radius:12px;color:#fff;font-size:16px;padding:10px 12px;font-family:inherit}
  textarea{min-height:104px;line-height:1.65;resize:vertical}
  input[type=date]{min-height:48px}
  .moods{display:grid;grid-template-columns:repeat(5,1fr);gap:6px}
  .mood{border:1.5px solid rgba(230,193,122,.34);border-radius:14px;padding:8px 2px 6px;text-align:center;cursor:pointer;background:rgba(230,193,122,.06);user-select:none}
  .mood .e{font-size:25px;line-height:1.15}
  .mood .n{font-size:12.5px;color:#c9d4ea;font-weight:700}
  .mood.on{border-color:#f7dc9c;background:linear-gradient(180deg,#ffe9b8,#e6c17a)}
  .mood.on .n{color:#14213d}
  .cats{display:flex;flex-wrap:wrap;gap:6px}
  .cat{border:1.5px solid rgba(230,193,122,.34);border-radius:999px;padding:8px 13px;font-size:14.5px;font-weight:800;color:#f7dc9c;cursor:pointer;background:rgba(230,193,122,.07);user-select:none;min-height:42px;display:inline-flex;align-items:center}
  .cat.on{background:linear-gradient(180deg,#ffe9b8,#e6c17a);color:#14213d;border-color:#f7dc9c}
  .save{width:100%;min-height:56px;margin-top:12px;border-radius:14px;border:1.5px solid #f7dc9c;font-size:17px;font-weight:900;cursor:pointer;font-family:inherit;
    background:linear-gradient(180deg,#ffe9b8,#e6c17a);color:#14213d}
  .save:active{transform:scale(.98)}
  .fb{margin-top:12px;border-radius:16px;padding:13px 13px 10px;background:linear-gradient(180deg,#fffaf0,#f7ead0);color:#14213d;border:2px solid #e6c17a;display:none}
  .fb.show{display:block;animation:fade .35s ease}
  @keyframes fade{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
  .fb h4{margin:0 0 6px;font-family:'Noto Serif KR',serif;font-size:17px;font-weight:900;color:#7a5510}
  .fb .l{font-size:15.5px;line-height:1.72;margin-bottom:5px;color:#182642;word-break:keep-all}
  .fb .k{display:inline-block;background:#14213d;color:#f7dc9c;font-size:13.5px;font-weight:900;border-radius:999px;padding:3px 11px;margin-bottom:6px}
  .stats{display:grid;grid-template-columns:repeat(5,1fr);gap:6px;margin-top:8px}
  .stat{background:rgba(230,193,122,.08);border:1px solid rgba(230,193,122,.26);border-radius:12px;padding:8px 2px 6px;text-align:center}
  .stat .e{font-size:20px}.stat .n{font-size:12px;color:#c9d4ea;font-weight:700}.stat .c{font-size:16px;font-weight:900;color:#f7dc9c}
  .bar{height:7px;border-radius:999px;background:rgba(230,193,122,.16);margin-top:4px;overflow:hidden}
  .bar i{display:block;height:100%;background:linear-gradient(90deg,#e6c17a,#f7dc9c);border-radius:999px}
  .sum{font-size:14.5px;color:#c9d4ea;line-height:1.65;margin-top:8px}
  .sum b{color:#f7dc9c}
  .tools{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}
  .tools input{flex:1 1 100%;min-height:48px;background:#101a30;border:1.5px solid rgba(230,193,122,.5);border-radius:12px;color:#fff;font-size:15.5px;padding:9px 12px;font-family:inherit}
  .btn{display:inline-flex;align-items:center;justify-content:center;min-height:46px;padding:9px 12px;border-radius:12px;font-size:14.5px;font-weight:900;cursor:pointer;font-family:inherit;border:1.5px solid #f7dc9c;background:#0b1530;color:#f7dc9c}
  .tools .btn{flex:1 1 30%}
  .timeline{margin-top:10px;display:flex;flex-direction:column;gap:9px}
  .entry{border:1.5px solid rgba(230,193,122,.34);border-radius:16px;padding:12px 12px 10px;background:linear-gradient(165deg,#14244c,#0b1530)}
  .e-top{display:flex;align-items:center;gap:7px;flex-wrap:wrap}
  .e-date{font-size:14px;font-weight:900;color:#f7dc9c}
  .e-mood{font-size:20px}
  .e-cat{font-size:12.5px;font-weight:800;color:#14213d;background:linear-gradient(180deg,#ffe9b8,#e6c17a);border-radius:999px;padding:3px 10px}
  .e-del{margin-left:auto;border:1px solid rgba(255,150,130,.5);background:rgba(120,40,40,.3);color:#ffd0c4;border-radius:9px;font-size:13px;font-weight:800;padding:6px 10px;cursor:pointer;font-family:inherit;min-height:36px}
  .e-text{font-size:15.8px;line-height:1.75;color:#f3efe6;margin:8px 0 4px;white-space:pre-wrap;word-break:keep-all}
  .e-fb{margin-top:8px;padding:10px 11px;border-radius:12px;background:rgba(230,193,122,.10);border:1px dashed rgba(230,193,122,.38);font-size:14.5px;line-height:1.7;color:#ece7db}
  .e-fb b{color:#f7dc9c}
  .empty{text-align:center;font-size:15px;color:#b5bfd3;padding:16px 6px;line-height:1.7}
  .toast{position:fixed;left:50%;bottom:10px;transform:translateX(-50%);background:#14213d;border:1.5px solid #f7dc9c;color:#f7dc9c;font-size:14.5px;font-weight:800;border-radius:999px;padding:8px 16px;opacity:0;transition:opacity .25s;pointer-events:none;white-space:nowrap;z-index:9}
  .toast.show{opacity:1}
  h3.sec{margin:14px 2px 4px;font-family:'Noto Serif KR',serif;font-size:18px;font-weight:900;color:#f7dc9c;display:flex;align-items:center;gap:8px}
  h3.sec::after{content:"";flex:1;height:1px;background:linear-gradient(90deg,rgba(230,193,122,.6),transparent)}
</style></head><body>
<div class="wrap">
  <div class="card">
    <label class="fl">📅 날짜</label>
    <input type="date" id="date">
    <label class="fl">🙂 오늘 기분은요?</label>
    <div class="moods" id="moods"></div>
    <label class="fl">🏷 고민 카테고리</label>
    <div class="cats" id="cats"></div>
    <label class="fl">✍️ 고민이나 생각을 자유롭게 적어 주세요</label>
    <textarea id="text" placeholder="예) 이번 달 지출이 걱정돼요. 미뤄 둔 정산을 언제 해야 할까요?"></textarea>
    <button class="save" id="saveBtn">💾 저장하고 오늘의 피드백 받기</button>
    <div class="fb" id="fb"></div>
  </div>

  <h3 class="sec">📊 나의 기분 통계</h3>
  <div class="card">
    <div class="stats" id="stats"></div>
    <div class="sum" id="sum"></div>
  </div>

  <h3 class="sec">🗂 지난 일기 타임라인</h3>
  <div class="card">
    <div class="tools">
      <input id="search" placeholder="🔍 일기 내용·카테고리·날짜 검색">
      <button class="btn" id="expCopy">📋 전체 복사</button>
      <button class="btn" id="expDl">⬇️ 텍스트 저장</button>
      <button class="btn" id="expShare">📤 공유</button>
    </div>
    <div class="timeline" id="timeline"></div>
  </div>
</div>
<div class="toast" id="toast"></div>
<script>
var KEY='nawoon_diary_v1';
var MOODS=[{k:'happy',e:'😊',n:'좋음'},{k:'calm',e:'😌',n:'평온'},{k:'soso',e:'😐',n:'그저'},{k:'down',e:'😔',n:'가라앉음'},{k:'hard',e:'😣',n:'힘듦'}];
var CATS=['재물','연애','일·진로','가족','마음'];
var KEYWORDS=[
 {kw:'정리',el:'금',line:'흩어진 것을 모으는 날 — 지갑·서랍·할 일 목록을 5분만 정리해 보세요. 지출 새는 곳 하나만 막아도 흐름이 바뀝니다.'},
 {kw:'표현',el:'화',line:'마음속 생각을 한 줄이라도 밖으로 꺼내 보세요. 답장·제안·감사 인사 하나가 오늘의 문을 엽니다.'},
 {kw:'쉼',el:'수',line:'비워야 새 기운이 들어와요. 오늘은 10분 더 쉬어도 괜찮습니다. 물 한 잔과 깊은 호흡으로 리듬을 되찾으세요.'},
 {kw:'결실',el:'금',line:'미뤄 둔 일 하나를 끝내면 결실이 눈에 보입니다. 받을 돈·서류·약속을 오늘 한 번 확인해 보세요.'},
 {kw:'연결',el:'목',line:'먼저 안부를 물어보는 쪽에 인연이 붙습니다. 미뤄 둔 연락 한 통이 생각보다 큰 힘이 됩니다.'},
 {kw:'용기',el:'화',line:'작은 시도 하나가 기회를 부릅니다. 완벽하지 않아도 좋으니 오늘 5분만 시작해 보세요.'},
 {kw:'절제',el:'토',line:'급할수록 한 박자 쉬어요. 큰 지출·큰 결정은 내일로 미루고, 지금 할 수 있는 작은 일에 집중하세요.'},
 {kw:'배움',el:'목',line:'배움과 기록이 운을 키웁니다. 책 몇 쪽, 강의 몇 분이라도 오늘의 나를 조금 더 단단하게 합니다.'}
];
var CAT_TIP={
 '재물':{act:'수입·지출을 3줄로 적어 보고, 새는 지출 하나를 오늘 끊어 보세요.',el:'금'},
 '연애':{act:'상대의 반응을 추측하지 말고, 내 마음을 한 문장으로 솔직하게 표현해 보세요.',el:'화'},
 '일·진로':{act:'해야 할 일을 3개만 골라 가장 중요한 하나를 30분 안에 끝내 보세요.',el:'목'},
 '가족':{act:'고마웠던 일 하나를 떠올려 짧은 연락이나 인사로 전해 보세요.',el:'토'},
 '마음':{act:'지금 느끼는 감정을 이름 붙여 한 줄 적고, 5분간 천천히 호흡해 보세요.',el:'수'}
};
var MOOD_COMFORT={
 happy:'기분 좋은 날의 기억은 오래 남아 다음 어려운 날의 힘이 됩니다. 오늘의 좋은 기운을 한 사람에게 나눠 주세요.',
 calm:'고요한 마음이 가장 정확한 판단을 만듭니다. 오늘의 평온을 무리해서 깨지 않아도 괜찮아요.',
 soso:'무던한 날은 나쁜 날이 아니라 쉬어 가는 날입니다. 작은 즐거움 하나만 곁에 두어도 충분해요.',
 down:'기분이 가라앉는 건 나약해서가 아니라 마음이 쉬고 싶다는 신호입니다. 오늘은 나를 가장 편한 사람처럼 대해 주세요.',
 hard:'정말 힘든 날이었군요. 잘 버텼습니다. 지금은 해결보다 회복이 먼저예요. 따뜻한 물 한 잔과 충분한 잠을 챙기세요.'
};
var ELEM_COLOR={목:'청록·연두색',화:'자주·산호색',토:'베이지·골드',금:'아이보리·실버',수:'딥네이비·파랑'};
var ELEM_ITEM={목:'식물·산책',화:'햇빛·밝은 조명',토:'규칙적인 식사',금:'정리 정돈',수:'물 마시기·물가 걷기'};
var emap={}; MOODS.forEach(function(m){emap[m.k]=m.e;});

function load(){ try{ var a=JSON.parse(localStorage.getItem(KEY)||'[]'); return Array.isArray(a)?a:[]; }catch(e){ return []; } }
function save(a){ try{ localStorage.setItem(KEY, JSON.stringify(a)); }catch(e){} }
function kstToday(){ var d=new Date(Date.now()+32400000); var y=d.getUTCFullYear(),m=d.getUTCMonth()+1,dd=d.getUTCDate(); return y+'-'+(m<10?'0':'')+m+'-'+(dd<10?'0':'')+dd; }
function toast(msg){ var t=document.getElementById('toast'); t.textContent=msg; t.classList.add('show'); setTimeout(function(){ t.classList.remove('show'); }, 2200); }
function esc(s){ return String(s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
function hashStr(s){ var h=0; for(var i=0;i<s.length;i++){ h=((h<<5)-h+s.charCodeAt(i))|0; } return Math.abs(h); }
function reduce(n){ while(n>9){ var s=0; while(n>0){ s+=n%10; n=Math.floor(n/10);} n=s; } return n; }

function makeFeedback(e){
  var seed=hashStr(e.date+'|'+e.category+'|'+e.mood);
  var kwObj=KEYWORDS[seed % KEYWORDS.length];
  var tip=CAT_TIP[e.category] || CAT_TIP['마음'];
  var el=tip.el;
  var lines=[];
  lines.push('✔ 오늘 바로 할 1가지: ' + tip.act);
  lines.push('💛 마음 다독임: ' + MOOD_COMFORT[e.mood]);
  lines.push('🌿 참고 오행: ' + el + ' — 오늘의 키워드는 「' + kwObj.kw + '」. ' + kwObj.line + ' (' + el + ' 기운을 채우는 색 ' + ELEM_COLOR[el] + ', ' + ELEM_ITEM[el] + ')');
  return {kw:kwObj.kw, el:el, lines:lines};
}

var selMood='calm', selCat='마음';
function renderPickers(){
  var mh='';
  MOODS.forEach(function(m){ mh+='<div class="mood'+(selMood===m.k?' on':'')+'" data-k="'+m.k+'"><div class="e">'+m.e+'</div><div class="n">'+m.n+'</div></div>'; });
  document.getElementById('moods').innerHTML=mh;
  var ch='';
  CATS.forEach(function(c){ ch+='<div class="cat'+(selCat===c?' on':'')+'" data-c="'+c+'">'+(c==='일·진로'?'💼 ':c==='재물'?'💰 ':c==='연애'?'💗 ':c==='가족'?'🏠 ':'🌿 ')+c+'</div>'; });
  document.getElementById('cats').innerHTML=ch;
  Array.prototype.forEach.call(document.querySelectorAll('.mood'), function(el){
    el.addEventListener('click', function(){ selMood=el.getAttribute('data-k'); renderPickers(); });
  });
  Array.prototype.forEach.call(document.querySelectorAll('.cat'), function(el){
    el.addEventListener('click', function(){ selCat=el.getAttribute('data-c'); renderPickers(); });
  });
}

function renderStats(all){
  var counts={}; MOODS.forEach(function(m){counts[m.k]=0;}); all.forEach(function(e){ if(counts[e.mood]!==undefined) counts[e.mood]++; });
  var max=1; MOODS.forEach(function(m){ if(counts[m.k]>max) max=counts[m.k]; });
  var h='';
  MOODS.forEach(function(m){
    h+='<div class="stat"><div class="e">'+m.e+'</div><div class="c">'+counts[m.k]+'</div><div class="n">'+m.n+'</div><div class="bar"><i style="width:'+Math.round(counts[m.k]/max*100)+'%"></i></div></div>';
  });
  document.getElementById('stats').innerHTML=h;
  var total=all.length, sum=0;
  if(total){
    var top=null,tv=0; MOODS.forEach(function(m){ if(counts[m.k]>tv){tv=counts[m.k];top=m;} });
    document.getElementById('sum').innerHTML='총 <b>'+total+'편</b>의 일기 · 가장 많은 기분은 <b>'+top.e+' '+top.n+'</b> ('+tv+'회) · 기록은 쌓일수록 내 마음의 패턴이 보입니다.';
  } else {
    document.getElementById('sum').innerHTML='아직 기록이 없습니다. 오늘 한 줄부터 시작해 보세요.';
  }
}

function renderTimeline(){
  var all=load();
  var q=(document.getElementById('search').value||'').trim().toLowerCase();
  var list=all.slice().sort(function(a,b){ return (b.date+b.id).localeCompare(a.date+a.id); });
  if(q){ list=list.filter(function(e){ return (e.text+' '+e.category+' '+e.date+' '+MOODS.filter(function(m){return m.k===e.mood;}).map(function(m){return m.n;}).join('')).toLowerCase().indexOf(q)>=0; }); }
  var tl=document.getElementById('timeline');
  if(!list.length){ tl.innerHTML='<div class="empty">'+(all.length?'검색 결과가 없습니다.':'오늘의 첫 일기를 남겨 보세요. 🌱')+'</div>'; return; }
  var h='';
  list.forEach(function(e){
    var fb=e.feedback || makeFeedback(e);
    var mood=MOODS.filter(function(m){return m.k===e.mood;})[0]||MOODS[1];
    var fl=fb.lines.map(function(x){return '<div>'+esc(x)+'</div>';}).join('');
    h+='<div class="entry"><div class="e-top"><span class="e-date">'+esc(e.date)+'</span><span class="e-mood">'+mood.e+'</span><span class="e-cat">'+esc(e.category)+'</span><button class="e-del" data-id="'+esc(e.id)+'">삭제</button></div>'
      +'<div class="e-text">'+esc(e.text)+'</div>'
      +'<div class="e-fb"><b>오늘의 키워드 「'+esc(fb.kw||'')+'」</b>'+fl+'</div></div>';
  });
  tl.innerHTML=h;
  Array.prototype.forEach.call(tl.querySelectorAll('.e-del'), function(btn){
    btn.addEventListener('click', function(){
      var id=btn.getAttribute('data-id');
      if(!window.confirm('이 일기를 삭제할까요?')) return;
      var all2=load().filter(function(x){ return x.id!==id; }); save(all2); renderAll(); toast('🗑 일기를 삭제했습니다');
    });
  });
}

function renderAll(){ var all=load(); renderStats(all); renderTimeline(); postHeight(); }

document.getElementById('saveBtn').addEventListener('click', function(){
  var txt=(document.getElementById('text').value||'').trim();
  var dt=document.getElementById('date').value || kstToday();
  if(!txt){ toast('✍️ 오늘의 고민이나 생각을 먼저 적어 주세요'); document.getElementById('text').focus(); return; }
  var entry={id: String(Date.now())+'_'+Math.floor(Math.random()*9999), date: dt, mood: selMood, category: selCat, text: txt, created: new Date().toISOString()};
  entry.feedback=makeFeedback(entry);
  var all=load(); all.push(entry); save(all);
  var fbEl=document.getElementById('fb');
  fbEl.innerHTML='<div class="k">🔑 오늘의 키워드 「'+esc(entry.feedback.kw)+'」 · 참고 오행 '+entry.feedback.el+'</div>'
    +entry.feedback.lines.map(function(x){return '<div class="l">'+esc(x)+'</div>';}).join('')
    +'<div class="l" style="color:#7a5510;font-weight:800;">일기를 저장했어요. 아래 타임라인에서 다시 볼 수 있습니다.</div>';
  fbEl.classList.add('show');
  document.getElementById('text').value='';
  renderAll(); toast('💾 일기를 저장했습니다');
});

function exportText(){
  var all=load().slice().sort(function(a,b){ return (b.date+b.id).localeCompare(a.date+a.id); });
  if(!all.length) return '';
  var lines=['📔 나의 운명 일기 (나운명리)','총 '+all.length+'편',''];
  all.forEach(function(e){
    var fb=e.feedback||makeFeedback(e);
    var mood=MOODS.filter(function(m){return m.k===e.mood;})[0]||MOODS[1];
    lines.push('['+e.date+'] '+mood.e+' '+e.category);
    lines.push(e.text);
    lines.push('→ '+fb.lines.join(' / '));
    lines.push('');
  });
  return lines.join('\\n');
}
document.getElementById('expCopy').addEventListener('click', function(){
  var txt=exportText(); if(!txt){ toast('내보낼 일기가 없습니다'); return; }
  var ta=document.createElement('textarea'); ta.value=txt; document.body.appendChild(ta); ta.select();
  var ok=false; try{ ok=document.execCommand('copy'); }catch(e){}
  document.body.removeChild(ta);
  toast(ok?'📋 전체 일기를 복사했습니다':'복사가 안 되면 텍스트 저장을 눌러 주세요');
});
document.getElementById('expDl').addEventListener('click', function(){
  var txt=exportText(); if(!txt){ toast('내보낼 일기가 없습니다'); return; }
  var blob=new Blob([txt], {type:'text/plain;charset=utf-8'});
  var a=document.createElement('a'); a.href=URL.createObjectURL(blob); a.download='nawoon_diary_'+kstToday()+'.txt';
  document.body.appendChild(a); a.click(); document.body.removeChild(a);
  toast('⬇️ 일기를 텍스트 파일로 저장했습니다');
});
document.getElementById('expShare').addEventListener('click', function(){
  var all=load(); if(!all.length){ toast('공유할 일기가 없습니다'); return; }
  var latest=all.slice().sort(function(a,b){ return (b.date+b.id).localeCompare(a.date+a.id); })[0];
  var fb=latest.feedback||makeFeedback(latest);
  var mood=MOODS.filter(function(m){return m.k===latest.mood;})[0]||MOODS[1];
  var txt='📔 나의 운명 일기 · '+latest.date+' '+mood.e+' '+latest.category+'\\n'+latest.text+'\\n→ '+fb.lines[1]+'\\n☯ 나운명리 운명 일기: https://nawoon.onrender.com/?tab=diary';
  if(navigator.share){ navigator.share({title:'나의 운명 일기', text:txt}).then(function(){},function(){}); }
  else {
    var ta=document.createElement('textarea'); ta.value=txt; document.body.appendChild(ta); ta.select();
    var ok=false; try{ ok=document.execCommand('copy'); }catch(e){}
    document.body.removeChild(ta); toast(ok?'📤 최근 일기를 복사했습니다':'공유할 수 없습니다');
  }
});
document.getElementById('search').addEventListener('input', renderTimeline);

document.getElementById('date').value=kstToday();
renderPickers();
renderAll();
function postHeight(){ try{ parent.postMessage({isStreamlitMessage:true, type:"streamlit:setFrameHeight", height: Math.ceil(document.documentElement.scrollHeight)+14}, "*"); }catch(e){} }
window.addEventListener('load', postHeight); setTimeout(postHeight,200); setInterval(postHeight,700);
</script></body></html>"""


# ==========================================================
# 🎲 운세 게임 놀이터 (HTML5/JS 미니게임 4종)
# ==========================================================
def games_intro_html():
    return (
        '<div class="fw-empty">'
        '<h3>🎲 운세 게임 놀이터 — 4가지 재미를 한 번에</h3>'
        '<p>Streamlit 새로고침 없이 <b style="color:#f7dc9c;">0.01초 반응</b>하는 미니게임입니다. '
        '점수는 이 브라우저에만 저장되고, 친구에게 공유 문구 한 번으로 보낼 수 있어요.</p>'
        '<ul>'
        '<li><b>🧩 사주·오행 낱말 맞추기</b> — 초급/중급 퀴즈, 힌트·연속 정답 보너스</li>'
        '<li><b>🔍 다른 기운 찾기</b> — 4×4 / 5×5 격자에서 살짝 다른 한 글자 찾기, 3단계 제한시간</li>'
        '<li><b>🃏 오행 행운 카드 짝맞추기</b> — 8장 / 12장 카드 뒤집기, 적은 이동으로 완성</li>'
        '<li><b>🥠 오늘의 복채·운세 캡슐</b> — 매일 바뀌는 행운 한 줄 + 행운 색·숫자·방향</li>'
        '</ul>'
        '</div>'
    )


def games_html():
    return r"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;700;900&family=Noto+Serif+KR:wght@700;900&display=swap" rel="stylesheet">
<style>
  *{box-sizing:border-box} html,body{margin:0;padding:0;background:transparent;font-family:'Noto Sans KR',-apple-system,BlinkMacSystemFont,sans-serif;color:#f3efe6}
  .wrap{max-width:560px;margin:0 auto;padding:2px 2px 10px}
  .g-head{display:flex;align-items:center;justify-content:space-between;gap:8px;border:1.5px solid rgba(230,193,122,.55);border-radius:18px;padding:10px 12px;background:linear-gradient(135deg,#3b0764,#7c2d12 55%,#134e4a)}
  .g-title{font-weight:900;font-size:17.5px;color:#fde68a;line-height:1.3}
  .g-sub{font-size:13px;color:#f3efe6}
  .snd{flex:none;min-height:42px;border-radius:12px;border:1.5px solid #f7dc9c;background:rgba(11,21,48,.75);color:#f7dc9c;font-weight:900;font-size:14px;padding:7px 10px;cursor:pointer;font-family:inherit}
  .g-tabs{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin:10px 0}
  .g-tab{min-height:56px;border-radius:14px;border:1.5px solid rgba(230,193,122,.4);background:#0b1530;color:#c9d4ea;font-size:13.5px;font-weight:900;cursor:pointer;font-family:inherit;padding:5px 2px;line-height:1.25}
  .g-tab b{display:block;font-size:20px;line-height:1.2}
  .g-tab.on{background:linear-gradient(180deg,#ffe9b8,#e6c17a);color:#14213d;border-color:#f7dc9c}
  .panel{display:none}
  .panel.on{display:block}
  .card{border:1.5px solid rgba(230,193,122,.5);border-radius:20px;padding:13px 12px;margin-bottom:10px;background:radial-gradient(circle at 92% 0%,rgba(230,193,122,.14),transparent 55%),linear-gradient(165deg,#16265a,#0b1530);box-shadow:0 10px 26px rgba(0,0,0,.42)}
  .bar-row{display:flex;align-items:center;gap:7px;flex-wrap:wrap;margin-bottom:10px}
  .pill{min-height:42px;border-radius:999px;border:1.5px solid rgba(230,193,122,.45);background:#0b1530;color:#c9d4ea;font-size:14px;font-weight:900;padding:6px 14px;cursor:pointer;font-family:inherit}
  .pill.on{background:linear-gradient(180deg,#ffe9b8,#e6c17a);color:#14213d;border-color:#f7dc9c}
  .meta{margin-left:auto;font-size:14px;font-weight:800;color:#f7dc9c}
  .qtag{font-size:13.5px;font-weight:800;color:#f7dc9c}
  .qtext{font-size:19px;font-weight:900;line-height:1.5;color:#fff;margin:8px 0 12px;word-break:keep-all}
  .choices{display:grid;grid-template-columns:1fr 1fr;gap:8px}
  .choice{min-height:54px;border-radius:14px;border:1.5px solid rgba(230,193,122,.4);background:rgba(230,193,122,.07);color:#f3efe6;font-size:16px;font-weight:800;padding:9px 10px;cursor:pointer;font-family:inherit;line-height:1.35;word-break:keep-all}
  .choice:active{transform:scale(.98)}
  .choice.right{background:linear-gradient(180deg,#9ff0c4,#5fd49a);color:#0b3d24;border-color:#9ff0c4}
  .choice.wrong{background:linear-gradient(180deg,#ffb4a6,#ff8a7a);color:#4a1208;border-color:#ffb4a6}
  .choice.dim{opacity:.55}
  .qfoot{display:flex;gap:8px;margin-top:10px}
  .btn2{flex:1;min-height:48px;border-radius:13px;border:1.5px solid #f7dc9c;background:#0b1530;color:#f7dc9c;font-size:15px;font-weight:900;cursor:pointer;font-family:inherit;padding:8px 10px}
  .btn2.primary{background:linear-gradient(180deg,#ffe9b8,#e6c17a);color:#14213d}
  .btn2:active{transform:scale(.98)}
  .ex{margin-top:10px;font-size:14.5px;line-height:1.7;color:#ece7db;background:rgba(230,193,122,.09);border:1px dashed rgba(230,193,122,.4);border-radius:12px;padding:9px 11px;display:none;word-break:keep-all}
  .ex.show{display:block}
  .endbox{display:none;margin-top:10px;border-radius:16px;padding:13px;background:linear-gradient(180deg,#fffaf0,#f7ead0);color:#14213d;border:2px solid #e6c17a;text-align:center}
  .endbox.show{display:block}
  .endbox .big{font-family:'Noto Serif KR',serif;font-size:23px;font-weight:900;color:#14213d}
  .endbox .sc{font-size:16px;font-weight:800;color:#7a5510;margin:4px 0 8px}
  .endbox .row{display:flex;gap:7px;flex-wrap:wrap}
  .endbox .btn2{flex:1 1 44%;border-color:#14213d;background:#14213d;color:#f7dc9c;min-height:50px}
  .endbox .btn2.gold{background:linear-gradient(180deg,#ffe9b8,#e6c17a);color:#14213d;border-color:#e6c17a}
  .grid-wrap{display:flex;justify-content:center}
  .og{display:grid;gap:6px;width:100%;max-width:440px}
  .oc{aspect-ratio:1/1;border-radius:12px;border:1.5px solid rgba(230,193,122,.36);background:linear-gradient(165deg,#1a2d63,#0b1530);color:#f3efe6;font-family:'Noto Serif KR',serif;font-size:clamp(22px,7vw,34px);font-weight:900;display:flex;align-items:center;justify-content:center;cursor:pointer;user-select:none;transition:transform .12s}
  .oc:active{transform:scale(.94)}
  .oc.right{background:linear-gradient(180deg,#9ff0c4,#5fd49a);color:#0b3d24;border-color:#9ff0c4}
  .oc.wrong{background:linear-gradient(180deg,#ffb4a6,#ff8a7a);color:#4a1208;animation:shake .3s}
  @keyframes shake{0%,100%{transform:translateX(0)}25%{transform:translateX(-4px)}75%{transform:translateX(4px)}}
  .tbar{height:10px;border-radius:999px;background:rgba(230,193,122,.18);overflow:hidden;margin:4px 0 10px}
  .tbar i{display:block;height:100%;width:100%;background:linear-gradient(90deg,#f7dc9c,#e6c17a);border-radius:999px;transition:width .1s linear}
  .tbar.low i{background:linear-gradient(90deg,#ff8a7a,#ffb4a6)}
  .cards-grid{display:grid;gap:7px;margin:6px auto 0;width:100%;max-width:440px}
  .crd{aspect-ratio:3/4;perspective:700px;cursor:pointer}
  .crd-in{position:relative;width:100%;height:100%;transition:transform .35s;transform-style:preserve-3d}
  .crd.flip .crd-in{transform:rotateY(180deg)}
  .face{position:absolute;inset:0;border-radius:12px;display:flex;flex-direction:column;align-items:center;justify-content:center;backface-visibility:hidden;-webkit-backface-visibility:hidden;border:1.5px solid rgba(230,193,122,.55)}
  .face.back{background:radial-gradient(circle at 50% 35%,rgba(230,193,122,.3),transparent 60%),linear-gradient(160deg,#3b0764,#16265a 60%,#134e4a);color:#f7dc9c;font-size:26px}
  .face.front{background:linear-gradient(180deg,#fffaf0,#f7ead0);color:#14213d;transform:rotateY(180deg);gap:2px}
  .face.front .fe{font-size:clamp(22px,6vw,32px);line-height:1.1}
  .face.front .fn{font-size:13px;font-weight:900;color:#7a5510}
  .crd.matched .face.front{box-shadow:0 0 0 3px #9ff0c4 inset;background:linear-gradient(180deg,#eafff2,#c9f7dd)}
  .cap-wrap{display:flex;flex-direction:column;align-items:center;padding:6px 0 2px}
  .cap{width:132px;height:132px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:62px;cursor:pointer;user-select:none;
    background:radial-gradient(circle at 35% 28%,rgba(247,220,156,.55),transparent 45%),linear-gradient(160deg,#3b0764,#7c2d12 55%,#134e4a);
    border:2.5px solid #f7dc9c;box-shadow:0 14px 30px rgba(0,0,0,.5),0 0 26px rgba(230,193,122,.35);transition:transform .2s}
  .cap:active{transform:scale(.95)}
  .cap.shake{animation:capShake .5s ease}
  @keyframes capShake{0%,100%{transform:rotate(0)}20%{transform:rotate(-9deg) scale(1.04)}40%{transform:rotate(8deg)}60%{transform:rotate(-6deg)}80%{transform:rotate(4deg)}}
  .cap.open{animation:capPop .45s ease}
  @keyframes capPop{0%{transform:scale(.85)}50%{transform:scale(1.12)}100%{transform:scale(1)}}
  .cap-res{width:100%;margin-top:12px;border-radius:16px;padding:14px 13px;background:linear-gradient(180deg,#fffaf0,#f7ead0);color:#14213d;border:2px solid #e6c17a;display:none;animation:fade .35s ease}
  .cap-res.show{display:block}
  @keyframes fade{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
  .cap-res .lab{display:inline-block;background:#14213d;color:#f7dc9c;font-size:13.5px;font-weight:900;border-radius:999px;padding:3px 12px;margin-bottom:8px}
  .cap-res .msg{font-family:'Noto Serif KR',serif;font-size:20px;font-weight:900;line-height:1.55;color:#14213d;word-break:keep-all}
  .cap-res .attrs{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin:11px 0 4px}
  .cap-res .attr{background:rgba(20,33,61,.07);border:1px solid rgba(20,33,61,.18);border-radius:12px;padding:7px 3px;text-align:center}
  .cap-res .attr b{display:block;font-size:15.5px;font-weight:900;color:#14213d}
  .cap-res .attr span{font-size:12px;color:#55617d;font-weight:700}
  .dot{display:inline-block;width:13px;height:13px;border-radius:50%;margin-right:5px;vertical-align:-1px;border:1px solid rgba(0,0,0,.25)}
  .cap-res .share{margin-top:10px;display:flex;gap:7px;flex-wrap:wrap}
  .cap-res .btn2{flex:1 1 44%;min-height:50px;border-color:#14213d;background:#14213d;color:#f7dc9c}
  .cap-res .btn2.gold{background:linear-gradient(180deg,#ffe9b8,#e6c17a);color:#14213d;border-color:#e6c17a}
  .toast{position:fixed;left:50%;bottom:10px;transform:translateX(-50%);background:#14213d;border:1.5px solid #f7dc9c;color:#f7dc9c;font-size:14.5px;font-weight:800;border-radius:999px;padding:8px 16px;opacity:0;transition:opacity .25s;pointer-events:none;white-space:nowrap;z-index:9}
  .toast.show{opacity:1}
  .hint{font-size:14px;color:#c9d4ea;line-height:1.65;margin:8px 0 0}
  .hint b{color:#f7dc9c}
  @media (max-width:360px){.g-tab{font-size:12.5px}.choice{font-size:15px}}
</style></head><body>
<div class="wrap">
  <div class="g-head">
    <div><div class="g-title">🎲 운세 게임 놀이터</div><div class="g-sub">점수·기록은 내 브라우저에만 저장돼요</div></div>
    <button class="snd" id="sndBtn">🔊 소리</button>
  </div>

  <div class="g-tabs">
    <button class="g-tab on" data-p="quiz"><b>🧩</b>낱말 퀴즈</button>
    <button class="g-tab" data-p="odd"><b>🔍</b>다른 기운</button>
    <button class="g-tab" data-p="card"><b>🃏</b>행운 카드</button>
    <button class="g-tab" data-p="cap"><b>🥠</b>오늘의 복채</button>
  </div>

  <!-- 🧩 퀴즈 -->
  <div class="panel on" id="p-quiz">
    <div class="card">
      <div class="bar-row">
        <button class="pill on" data-lvl="e" id="lvlE">초급</button>
        <button class="pill" data-lvl="m" id="lvlM">중급</button>
        <span class="meta" id="qMeta">문제 1 / 8</span>
      </div>
      <div class="qtag" id="qTag"></div>
      <div class="qtext" id="qText"></div>
      <div class="choices" id="qChoices"></div>
      <div class="qfoot">
        <button class="btn2" id="qHintBtn">💡 힌트 보기</button>
        <button class="btn2 primary" id="qNextBtn" style="display:none">다음 문제 →</button>
      </div>
      <div class="ex" id="qEx"></div>
      <div class="endbox" id="qEnd"></div>
    </div>
    <div class="hint">💡 맞히면 <b>기본 10점 + 연속 정답 보너스</b>. 틀려도 해설을 꼭 읽어 보세요. 최고 점수는 자동 저장됩니다.</div>
  </div>

  <!-- 🔍 다른 기운 -->
  <div class="panel" id="p-odd">
    <div class="card">
      <div class="bar-row">
        <span class="meta" id="oddMeta" style="margin-left:0">3단계 · 제한시간</span>
        <span class="meta" id="oddTime">25.0초</span>
      </div>
      <div class="tbar" id="oddBarWrap"><i id="oddBar"></i></div>
      <div class="grid-wrap"><div class="og" id="oddGrid"></div></div>
      <div class="endbox" id="oddEnd"></div>
    </div>
    <div class="hint">🔍 격자에서 <b>유난히 다른 한 글자</b>를 찾아 누르세요. 맞히면 남은 시간만큼 점수가 붙고, 틀리면 5점 감점·시간 2초 차감! 3단계를 모두 통과하면 보너스!</div>
  </div>

  <!-- 🃏 행운 카드 -->
  <div class="panel" id="p-card">
    <div class="card">
      <div class="bar-row">
        <button class="pill on" data-size="8" id="sz8">8장 (쉬움)</button>
        <button class="pill" data-size="12" id="sz12">12장 (도전)</button>
        <span class="meta" id="cardMeta">이동 0 · 0초</span>
      </div>
      <div class="cards-grid" id="cardsGrid"></div>
      <div class="endbox" id="cardEnd"></div>
    </div>
    <div class="hint">🃏 같은 오행 카드 두 장을 짝지어 뒤집으세요. <b>이동이 적을수록·빨리 끝낼수록 점수가 높아요.</b> 모든 짝을 맞추면 행운 메시지가 쏟아집니다!</div>
  </div>

  <!-- 🥠 복채 -->
  <div class="panel" id="p-cap">
    <div class="card">
      <div class="cap-wrap">
        <div class="cap" id="capBtn" role="button" aria-label="복채 뽑기">🥠</div>
        <div class="bar-row" style="justify-content:center;margin-top:12px;">
          <button class="pill on" id="capDraw">🥠 오늘의 복채 뽑기</button>
          <button class="pill" id="capAgain">🎲 번외 복채 한 번 더</button>
        </div>
      </div>
      <div class="cap-res" id="capRes"></div>
    </div>
    <div class="hint">🥠 <b>오늘의 복채</b>는 날짜에 따라 매일 바뀌고 오늘 하루 동안 유지됩니다. 친구에게 그대로 공유해 보세요!</div>
  </div>
</div>
<div class="toast" id="toast"></div>

<script>
var QUIZ=[
 {lvl:'e', tag:'초급 · 오행', q:"오행 중 '불'을 뜻하는 한자는?", c:['木','火','土','金'], a:1, hint:"'火' 글자는 타오르는 불꽃 모양에서 왔어요.", ex:'木=나무, 火=불, 土=흙, 金=쇠, 水=물. 오행은 목·화·토·금·수 다섯 기운이에요.'},
 {lvl:'e', tag:'초급 · 천간/지지', q:'천간(天干)이 아닌 것은?', c:['甲','乙','子','丙'], a:2, hint:'자(子)는 열두 지지의 첫 번째 글자예요.', ex:'천간은 갑·을·병·정·무·기·경·신·임·계 10개, 子는 12지지(자축인묘진사오미신유술해)입니다.'},
 {lvl:'e', tag:'초급 · 오행 상생', q:"오행 상생에서 '물(水)'을 생하게 하는 기운은?", c:['금(金)','목(木)','화(火)','토(土)'], a:0, hint:'쇠(금)가 맑은 물을 만들어내는 이미지예요. 금생수!', ex:'금생수(金生水) — 쇠가 물을 만들고, 물은 나무를 키우며, 나무는 불을 피우고, 불은 흙을 낳고, 흙은 쇠를 품어요.'},
 {lvl:'e', tag:'초급 · 사주 기초', q:"사주에서 '나 자신'을 상징하는 글자는?", c:['년간','월지','일간','시주'], a:2, hint:'사주 여덟 글자 중 다섯째(일주의 천간)를 봐요.', ex:'일간(日干)이 나 자신이고, 다른 글자와의 관계(십성)로 성격·재물·인연의 결을 읽어요.'},
 {lvl:'e', tag:'초급 · 띠', q:'2027년 정미년의 띠 동물은?', c:['말','양','원숭이','닭'], a:1, hint:"未(미)는 열두 지지 여덟 번째로 '양'을 뜻해요.", ex:'2027년은 丁未년, 붉은 양의 해입니다.'},
 {lvl:'e', tag:'초급 · 천간 오행', q:"'갑을병정무기경신임계'에서 '병(丙)'의 오행은?", c:['목','화','토','금'], a:1, hint:"'丙'은 한낮의 태양을 뜻해요.", ex:'갑·을=목, 병·정=화, 무·기=토, 경·신=금, 임·계=수.'},
 {lvl:'e', tag:'초급 · 오행 상극', q:"오행 상극에서 '나무(木)'를 극하는 기운은?", c:['금(金)','수(水)','토(土)','화(火)'], a:0, hint:'도끼(쇠)가 나무를 벤다고 생각해 보세요.', ex:'금극목(金克木) — 쇠가 나무를 이겨요. 토극수, 수극화, 화극금, 목극토도 함께 기억하세요.'},
 {lvl:'e', tag:'초급 · 물상', q:"일간 丁(정)의 물상으로 맞는 것은?", c:['한낮의 태양','촛불·등불','큰 강','보석'], a:1, hint:'丁은 작고 따뜻하게 어둠을 밝히는 불이에요.', ex:'丙=한낮의 태양, 丁=촛불·등불. 같은 불이어도 밝고 넓게 뻗는 기운과 은은하게 비추는 기운이 달라요.'},
 {lvl:'m', tag:'중급 · 격국', q:"월지 본기가 '비견'일 때 불리는 격국은?", c:['건록격','양인격','정관격','편재격'], a:0, hint:'겁재면 양인격, 비견이면?', ex:'비견=건록격, 겁재=양인격. 월지(태어난 달)의 기운이 격국의 뿌리가 됩니다.'},
 {lvl:'m', tag:'중급 · 육합', q:'육합에 해당하는 지지 쌍은?', c:['자축','자오','인신','묘유'], a:0, hint:'자오·인신·묘유는 정반대 기운이 부딪히는 충이에요.', ex:'육합: 자축·인해·묘술·진유·사신·오미. 서로 다른 기운이 감싸 묶여 들어옵니다.'},
 {lvl:'m', tag:'중급 · 12운성', q:'12운성에서 생명력이 가장 왕성한 단계는?', c:['장생','건록','제왕','쇠'], a:2, hint:'꼭대기에 오른 단계예요.', ex:'장생 → 목욕 → 관대 → 건록 → 제왕 순으로 기운이 오르며, 제왕이 정점입니다.'},
 {lvl:'m', tag:'중급 · 신살', q:'천을귀인이 뜻하는 것은?', c:['어려울 때 돕는 귀인','재물을 모으는 창고','이성의 매력','이동과 변화'], a:0, hint:"하늘(天)이 주는 은혜로운 사람이에요.", ex:'천을귀인(天乙貴人)은 어려울 때 도움을 주는 사람이 붙는 길한 신살입니다.'},
 {lvl:'m', tag:'중급 · 합충', q:"지지 '자(子)'와 '오(午)'의 관계는?", c:['육합','충','형','해'], a:1, hint:'한밤과 한낮, 정반대 자리예요.', ex:'자오충 — 정반대 기운이 부딪히는 충으로, 변화와 이동의 기운을 뜻합니다.'},
 {lvl:'m', tag:'중급 · 수리학', q:'수리학에서 생년월일 숫자를 모두 더해 한 자리로 줄인 수는?', c:['인생수','개인년','생일수','표현수'], a:0, hint:'큰 방향을 말하는 수예요.', ex:'인생수(Life Path)는 태어난 날 숫자 합으로 구하며, 11·22·33은 한 자리로 줄이지 않는 마스터 넘버입니다.'},
 {lvl:'m', tag:'중급 · 점성학', q:"'불' 원소가 아닌 별자리는?", c:['양자리','사자자리','사수자리','황소자리'], a:3, hint:'황소는 땅(흙)의 별자리예요.', ex:'불=양자리·사자자리·사수자리 · 흙=황소자리·처녀자리·염소자리 · 공기=쌍둥이자리·천칭자리·물병자리 · 물=게자리·전갈자리·물고기자리.'},
 {lvl:'m', tag:'중급 · 수리학', q:'2027 개인년을 계산할 때 쓰는 것은?', c:['태어난 월·일','태어난 시','띠','혈액형'], a:0, hint:'생일의 월과 일, 그리고 올해 연도를 더해요.', ex:'개인년 = 태어난 월 + 태어난 일 + 2027년 숫자 합 → 한 자리로 축소. 올해의 속도와 주제를 보여 줍니다.'}
];

var toastEl=document.getElementById('toast');
function toast(msg){ toastEl.textContent=msg; toastEl.classList.add('show'); setTimeout(function(){ toastEl.classList.remove('show'); }, 2200); }
function esc(s){ return String(s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
function shuffle(a){ a=a.slice(); for(var i=a.length-1;i>0;i--){ var j=Math.floor(Math.random()*(i+1)); var t=a[i]; a[i]=a[j]; a[j]=t; } return a; }
function load(k,d){ try{ var v=JSON.parse(localStorage.getItem(k)); return v===null?d:v; }catch(e){ return d; } }
function store(k,v){ try{ localStorage.setItem(k, JSON.stringify(v)); }catch(e){} }

/* ---------- 사운드 ---------- */
var muted = load('nawoon_lounge_mute', false);
var sndBtn=document.getElementById('sndBtn');
function paintSnd(){ sndBtn.textContent = muted ? '🔇 음소거' : '🔊 소리'; }
var actx=null;
function beep(freq, dur, type){
  if(muted) return;
  try{
    var AC = window.AudioContext || window.webkitAudioContext; if(!AC) return;
    actx = actx || new AC();
    var o=actx.createOscillator(), g=actx.createGain();
    o.type = type || 'sine'; o.frequency.value = freq;
    g.gain.setValueAtTime(0.06, actx.currentTime);
    g.gain.exponentialRampToValueAtTime(0.0001, actx.currentTime + dur/1000);
    o.connect(g); g.connect(actx.destination); o.start(); o.stop(actx.currentTime + dur/1000);
  }catch(e){}
}
function sfxGood(){ beep(660,110,'sine'); setTimeout(function(){beep(880,150,'sine');},110); }
function sfxBad(){ beep(200,220,'triangle'); }
function sfxWin(){ beep(660,110); setTimeout(function(){beep(880,110);},120); setTimeout(function(){beep(1100,220);},240); }
sndBtn.addEventListener('click', function(){ muted=!muted; store('nawoon_lounge_mute', muted); paintSnd(); if(!muted) beep(880,90); });
paintSnd();

/* ---------- 공유 복사 ---------- */
function copyToClipboard(txt, okMsg){
  var ta=document.createElement('textarea'); ta.value=txt; document.body.appendChild(ta); ta.select(); ta.setSelectionRange(0, txt.length);
  var ok=false; try{ ok=document.execCommand('copy'); }catch(e){}
  if(!ok && navigator.clipboard){ navigator.clipboard.writeText(txt).then(function(){ toast(okMsg); }, function(){ toast('길게 눌러 직접 복사해 주세요'); }); document.body.removeChild(ta); return; }
  document.body.removeChild(ta); toast(ok ? okMsg : '길게 눌러 직접 복사해 주세요');
}

/* ---------- 탭 전환 ---------- */
var tabs=document.querySelectorAll('.g-tab'), panels=document.querySelectorAll('.panel');
function showPanel(name){
  Array.prototype.forEach.call(tabs, function(t){ t.classList.toggle('on', t.getAttribute('data-p')===name); });
  Array.prototype.forEach.call(panels, function(p){ p.classList.toggle('on', p.id==='p-'+name); });
  if(name==='cap' && !cap.init) initCap();
  postHeight();
}
Array.prototype.forEach.call(tabs, function(t){ t.addEventListener('click', function(){ showPanel(t.getAttribute('data-p')); }); });

/* ==========================================================
   🧩 1. 사주·오행 낱말 맞추기
   ========================================================== */
var quiz={lvl:'e', pool:[], i:0, score:0, combo:0, maxCombo:0, answered:false, end:false};
var qMeta=document.getElementById('qMeta'), qTag=document.getElementById('qTag'), qText=document.getElementById('qText');
var qChoices=document.getElementById('qChoices'), qHintBtn=document.getElementById('qHintBtn'), qNextBtn=document.getElementById('qNextBtn');
var qEx=document.getElementById('qEx'), qEnd=document.getElementById('qEnd');

function quizStart(lvl){
  quiz.lvl=lvl; quiz.pool=shuffle(QUIZ.filter(function(x){return x.lvl===lvl;}));
  quiz.i=0; quiz.score=0; quiz.combo=0; quiz.maxCombo=0; quiz.answered=false; quiz.end=false;
  document.getElementById('lvlE').classList.toggle('on', lvl==='e');
  document.getElementById('lvlM').classList.toggle('on', lvl==='m');
  qEnd.classList.remove('show');
  quizRender();
}
function quizRender(){
  qEx.classList.remove('show'); qEx.textContent='';
  qNextBtn.style.display='none'; qHintBtn.style.display='';
  if(quiz.i>=quiz.pool.length){ quizEnd(); return; }
  var q=quiz.pool[quiz.i]; quiz.answered=false;
  qMeta.textContent='문제 '+(quiz.i+1)+' / '+quiz.pool.length+' · 점수 '+quiz.score+' · 연속 '+quiz.combo;
  qTag.textContent=q.tag;
  qText.textContent=q.q;
  var h='';
  q.c.forEach(function(c,i){ h+='<button class="choice" data-i="'+i+'">'+esc(c)+'</button>'; });
  qChoices.innerHTML=h;
  Array.prototype.forEach.call(qChoices.querySelectorAll('.choice'), function(b){
    b.addEventListener('click', function(){ quizAnswer(+b.getAttribute('data-i')); });
  });
  postHeight();
}
function quizAnswer(idx){
  if(quiz.answered) return; quiz.answered=true;
  var q=quiz.pool[quiz.i];
  var btns=qChoices.querySelectorAll('.choice');
  Array.prototype.forEach.call(btns, function(b,i){
    b.disabled=true;
    if(i===q.a) b.classList.add('right');
    else if(i===idx) b.classList.add('wrong');
    else b.classList.add('dim');
  });
  var ok=(idx===q.a);
  if(ok){ quiz.combo++; quiz.maxCombo=Math.max(quiz.maxCombo, quiz.combo); quiz.score += 10 + Math.min(quiz.combo,5)*2; sfxGood(); toast('정답! +'+(10+Math.min(quiz.combo,5)*2)+'점 · 연속 '+quiz.combo); }
  else { quiz.combo=0; sfxBad(); toast('아쉽지만 해설을 읽어 보세요'); }
  qEx.innerHTML='<b>'+(ok?'✅ 정답! ':'📖 정답은 「'+esc(q.c[q.a])+'」. ')+'</b> '+esc(q.ex);
  qEx.classList.add('show');
  qMeta.textContent='문제 '+(quiz.i+1)+' / '+quiz.pool.length+' · 점수 '+quiz.score+' · 연속 '+quiz.combo;
  qHintBtn.style.display='none'; qNextBtn.style.display='';
  qNextBtn.textContent = (quiz.i===quiz.pool.length-1) ? '결과 보기 →' : '다음 문제 →';
  postHeight();
}
qHintBtn.addEventListener('click', function(){
  if(quiz.i>=quiz.pool.length) return;
  var q=quiz.pool[quiz.i];
  qEx.innerHTML='💡 <b>힌트:</b> '+esc(q.hint); qEx.classList.add('show'); postHeight();
});
qNextBtn.addEventListener('click', function(){ quiz.i++; quizRender(); });
function quizEnd(){
  quiz.end=true;
  var total=quiz.pool.length, maxScore=total*10+ (2+4+6+8+10) ;
  var key='nawoon_quiz_best_'+quiz.lvl; var best=load(key,0); var isNew=false;
  if(quiz.score>best){ best=quiz.score; store(key,best); isNew=true; }
  var title = quiz.score>=total*10 ? '🏆 오행 마스터!' : quiz.score>=total*7 ? '🌟 명리 고수!' : quiz.score>=total*5 ? '👍 쏠쏠한 실력!' : '🌱 씨앗 단계 — 한 번 더! ';
  var share='🧩 나운명리 낱말 퀴즈('+(quiz.lvl==='e'?'초급':'중급')+')에서 '+total+'문제 중 '+quiz.score+'점! 최고 연속 '+quiz.maxCombo+'회. 너도 도전해 봐 → https://nawoon.onrender.com/?tab=games';
  qTag.textContent=''; qText.textContent=''; qChoices.innerHTML='';
  qEnd.innerHTML='<div class="big">'+title+'</div><div class="sc">점수 '+quiz.score+'점'+(isNew?' · 🎉 신기록!':' · 최고 '+best+'점')+' · 최고 연속 '+quiz.maxCombo+'회</div>'
    +'<div class="row"><button class="btn2 gold" id="qAgain">🔁 다시 도전</button><button class="btn2" id="qShare">📋 점수 공유 복사</button></div>';
  qEnd.classList.add('show'); qHintBtn.style.display='none'; qNextBtn.style.display='none'; qEx.classList.remove('show');
  document.getElementById('qAgain').addEventListener('click', function(){ quizStart(quiz.lvl); });
  document.getElementById('qShare').addEventListener('click', function(){ copyToClipboard(share, '✅ 점수 공유 문구를 복사했어요!'); });
  sfxWin(); postHeight();
}
document.getElementById('lvlE').addEventListener('click', function(){ quizStart('e'); });
document.getElementById('lvlM').addEventListener('click', function(){ quizStart('m'); });
quizStart('e');

/* ==========================================================
   🔍 2. 다른 기운 찾기
   ========================================================== */
var ODD_STAGES=[
  {n:4, t:25, pool:[['未','末'],['己','已'],['土','士']]},
  {n:5, t:28, pool:[['戌','戊'],['日','曰'],['酉','西']]},
  {n:5, t:22, pool:[['申','由'],['壬','王'],['午','牛'],['未','末'],['己','已']]}
];
var odd={stage:0, score:0, remain:0, timer:null, oddIdx:-1, running:false, n:4, over:false};
var oddGrid=document.getElementById('oddGrid'), oddMeta=document.getElementById('oddMeta'), oddTime=document.getElementById('oddTime');
var oddBar=document.getElementById('oddBar'), oddBarWrap=document.getElementById('oddBarWrap'), oddEnd=document.getElementById('oddEnd');

function oddStart(){ oddOver(false); odd.stage=0; odd.score=0; odd.over=false; oddEnd.classList.remove('show'); oddMeta.textContent='3단계 · 제한시간'; oddStartStage(); }
function oddOver(win){
  odd.running=false; if(odd.timer){ clearInterval(odd.timer); odd.timer=null; }
}
function oddStartStage(){
  if(odd.stage>=ODD_STAGES.length){ oddFinish(true); return; }
  var st=ODD_STAGES[odd.stage]; odd.n=st.n;
  var pair=st.pool[Math.floor(Math.random()*st.pool.length)];
  var base=pair[0], diff=pair[1]; if(Math.random()<0.5){ base=pair[1]; diff=pair[0]; }
  odd.oddIdx=Math.floor(Math.random()*st.n*st.n);
  var h='';
  for(var i=0;i<st.n*st.n;i++){ h+='<button class="oc" data-i="'+i+'" aria-label="격자 칸">'+(i===odd.oddIdx?diff:base)+'</button>'; }
  oddGrid.style.gridTemplateColumns='repeat('+st.n+',1fr)';
  oddGrid.innerHTML=h;
  Array.prototype.forEach.call(oddGrid.querySelectorAll('.oc'), function(b){
    b.addEventListener('click', function(){ oddClick(+b.getAttribute('data-i'), b); });
  });
  odd.remain=st.t; odd.running=true; oddMeta.textContent='단계 '+(odd.stage+1)+' / '+ODD_STAGES.length+' · 격자 '+st.n+'×'+st.n+' · 점수 '+odd.score;
  oddPaint();
  if(odd.timer) clearInterval(odd.timer);
  odd.timer=setInterval(oddTick, 100);
  postHeight();
}
function oddPaint(){
  var st=ODD_STAGES[Math.min(odd.stage, ODD_STAGES.length-1)];
  var pct=Math.max(0, Math.min(100, odd.remain/st.t*100));
  oddBar.style.width=pct+'%'; oddBarWrap.classList.toggle('low', pct<35);
  oddTime.textContent=Math.max(0, odd.remain).toFixed(1)+'초';
}
function oddTick(){
  if(!odd.running) return;
  odd.remain-=0.1;
  if(odd.remain<=0){ odd.remain=0; oddPaint(); oddOver(false); oddFinish(false); return; }
  oddPaint();
}
function oddClick(i, el){
  if(!odd.running || odd.over) return;
  if(i===odd.oddIdx){
    var gain=10+Math.ceil(odd.remain)*2; odd.score+=gain; odd.running=false; if(odd.timer){clearInterval(odd.timer); odd.timer=null;}
    el.classList.add('right'); sfxGood(); toast('정답! +'+gain+'점');
    odd.stage++; setTimeout(oddStartStage, 420);
  } else {
    odd.score=Math.max(0, odd.score-5); odd.remain=Math.max(0.6, odd.remain-2);
    el.classList.add('wrong'); setTimeout(function(){ el.classList.remove('wrong'); }, 320);
    sfxBad(); toast('다른 곳! -5점 · 시간 -2초');
  }
  oddMeta.textContent='단계 '+Math.min(odd.stage+1, ODD_STAGES.length)+' / '+ODD_STAGES.length+' · 점수 '+odd.score;
}
function oddFinish(win){
  odd.over=true; odd.running=false; if(odd.timer){ clearInterval(odd.timer); odd.timer=null; }
  var finalScore=odd.score;
  if(win){ var bonus=Math.ceil(odd.remain)*3; finalScore+=bonus; odd.score=finalScore; }
  var best=load('nawoon_odd_best',0); var isNew=false; if(finalScore>best){ best=finalScore; store('nawoon_odd_best',best); isNew=true; }
  var title = win ? (finalScore>=110 ? '🏆 눈썰미 천재!' : '🌟 3단계 돌파!') : '⏰ 시간 종료 — 다시 도전!';
  var share='🔍 나운명리 다른 기운 찾기에서 '+(win?'3단계 돌파 ':'')+finalScore+'점! 너도 도전해 봐 → https://nawoon.onrender.com/?tab=games';
  oddEnd.innerHTML='<div class="big">'+title+'</div><div class="sc">점수 '+finalScore+'점'+(isNew?' · 🎉 신기록!':' · 최고 '+best+'점')+'</div>'
    +'<div class="row"><button class="btn2 gold" id="oddAgain">🔁 다시 도전</button><button class="btn2" id="oddShare">📋 점수 공유 복사</button></div>';
  oddEnd.classList.add('show'); oddMeta.textContent='3단계 · 완료'; oddTime.textContent='0.0초';
  document.getElementById('oddAgain').addEventListener('click', oddStart);
  document.getElementById('oddShare').addEventListener('click', function(){ copyToClipboard(share, '✅ 점수 공유 문구를 복사했어요!'); });
  if(win) sfxWin(); else sfxBad();
  postHeight();
}
oddStart();

/* ==========================================================
   🃏 3. 오행 행운 카드 짝맞추기
   ========================================================== */
var CARD_SETS={
  '8':[
    {e:'🌳', n:'목', m:'나무의 기운이 자라나는 날 — 새 시작에 좋아요!'},
    {e:'🔥', n:'화', m:'불의 기운이 밝게 타오릅니다 — 표현하고 보여 주세요!'},
    {e:'⛰️', n:'토', m:'산의 기운이 든든히 받쳐 줍니다 — 중심을 지키세요.'},
    {e:'🪙', n:'금', m:'쇠의 기운이 결실을 맺습니다 — 정리하고 챙기세요.'}
  ],
  '12':[
    {e:'🌳', n:'목', m:'나무의 기운이 자라나는 날 — 새 시작에 좋아요!'},
    {e:'🔥', n:'화', m:'불의 기운이 밝게 타오릅니다 — 표현하고 보여 주세요!'},
    {e:'⛰️', n:'토', m:'산의 기운이 든든히 받쳐 줍니다 — 중심을 지키세요.'},
    {e:'🪙', n:'금', m:'쇠의 기운이 결실을 맺습니다 — 정리하고 챙기세요.'},
    {e:'💧', n:'수', m:'물의 기운이 흘러 지혜가 열립니다 — 쉬어 가며 가세요!'},
    {e:'☯️', n:'행운', m:'태극의 기운이 함께합니다 — 오늘 당신 편은 당신!'}
  ]
};
var card={size:8, deck:[], flipped:[], matched:0, moves:0, lock:false, t0:0, timer:null, playing:false, over:false};
var cardsGrid=document.getElementById('cardsGrid'), cardMeta=document.getElementById('cardMeta'), cardEnd=document.getElementById('cardEnd');

function cardStart(size){
  card.size=size||card.size; card.over=false; card.playing=true; cardEnd.classList.remove('show');
  document.getElementById('sz8').classList.toggle('on', card.size===8);
  document.getElementById('sz12').classList.toggle('on', card.size===12);
  var pairs=CARD_SETS[String(card.size)];
  var arr=pairs.concat(pairs).map(function(c,i){ return {c:c, uid:i}; });
  card.deck=shuffle(arr); card.flipped=[]; card.matched=0; card.moves=0; card.lock=false; card.t0=Date.now();
  if(card.timer) clearInterval(card.timer);
  card.timer=setInterval(function(){
    if(!card.playing) return;
    cardMeta.textContent='이동 '+card.moves+' · '+Math.floor((Date.now()-card.t0)/1000)+'초';
  }, 250);
  cardMeta.textContent='이동 0 · 0초';
  cardsGrid.style.gridTemplateColumns='repeat('+(card.size===8?4:4)+',1fr)';
  var h='';
  card.deck.forEach(function(it,i){
    h+='<div class="crd" data-i="'+i+'"><div class="crd-in">'
      +'<div class="face back">☯</div>'
      +'<div class="face front"><div class="fe">'+it.c.e+'</div><div class="fn">'+it.c.n+'</div></div>'
      +'</div></div>';
  });
  cardsGrid.innerHTML=h;
  Array.prototype.forEach.call(cardsGrid.querySelectorAll('.crd'), function(el){
    el.addEventListener('click', function(){ cardClick(+el.getAttribute('data-i'), el); });
  });
  postHeight();
}
function cardClick(i, el){
  if(card.lock || card.over) return;
  if(el.classList.contains('flip') || el.classList.contains('matched')) return;
  el.classList.add('flip'); beep(520,70,'sine');
  card.flipped.push(i);
  if(card.flipped.length===2){
    card.moves++; card.lock=true;
    var a=card.deck[card.flipped[0]], b=card.deck[card.flipped[1]];
    var ea=cardsGrid.querySelector('.crd[data-i="'+card.flipped[0]+'"]'), eb=cardsGrid.querySelector('.crd[data-i="'+card.flipped[1]+'"]');
    if(a.c.n===b.c.n){
      setTimeout(function(){
        ea.classList.add('matched'); eb.classList.add('matched');
        card.matched+=2; card.flipped=[]; card.lock=false; sfxGood(); toast(a.c.e+' '+a.c.n+' — '+a.c.m);
        cardMeta.textContent='이동 '+card.moves+' · '+Math.floor((Date.now()-card.t0)/1000)+'초';
        if(card.matched>=card.deck.length) cardFinish();
      }, 340);
    } else {
      setTimeout(function(){
        ea.classList.remove('flip'); eb.classList.remove('flip');
        card.flipped=[]; card.lock=false; beep(240,90,'triangle');
      }, 780);
    }
    cardMeta.textContent='이동 '+card.moves+' · '+Math.floor((Date.now()-card.t0)/1000)+'초';
  }
}
function cardFinish(){
  card.over=true; card.playing=false; if(card.timer){ clearInterval(card.timer); card.timer=null; }
  var pairs=card.size/2, elapsed=Math.floor((Date.now()-card.t0)/1000);
  var score=Math.max(40, 100 - Math.max(0, card.moves-pairs)*6 - Math.floor(elapsed/8));
  var stars = score>=90 ? '⭐⭐⭐' : score>=75 ? '⭐⭐' : '⭐';
  var key='nawoon_card_best_'+card.size; var best=load(key,0); var isNew=false; if(score>best){ best=score; store(key,best); isNew=true; }
  var share='🃏 나운명리 오행 행운 카드('+card.size+'장)를 '+card.moves+'번 만에 완성! 점수 '+score+'점 '+stars+' 너도 도전 → https://nawoon.onrender.com/?tab=games';
  cardEnd.innerHTML='<div class="big">🎉 완성! '+stars+'</div><div class="sc">점수 '+score+'점 · 이동 '+card.moves+'회 · '+elapsed+'초'+(isNew?' · 🎉 신기록!':' · 최고 '+best+'점')+'</div>'
    +'<div class="row"><button class="btn2 gold" id="cardAgain">🔁 한 번 더</button><button class="btn2" id="cardShare">📋 점수 공유 복사</button></div>';
  cardEnd.classList.add('show'); sfxWin();
  document.getElementById('cardAgain').addEventListener('click', function(){ cardStart(card.size); });
  document.getElementById('cardShare').addEventListener('click', function(){ copyToClipboard(share, '✅ 점수 공유 문구를 복사했어요!'); });
  postHeight();
}
document.getElementById('sz8').addEventListener('click', function(){ cardStart(8); });
document.getElementById('sz12').addEventListener('click', function(){ cardStart(12); });
cardStart(8);

/* ==========================================================
   🥠 4. 오늘의 복채·운세 캡슐
   ========================================================== */
var CAP_MSG=[
  '오늘은 미뤄 둔 연락 한 통이 운을 열어요. 먼저 보내는 쪽에 기회가 붙습니다.',
  '작은 정리 하나가 큰 기회를 부릅니다. 지갑·서랍·할 일을 5분만 정리해 보세요.',
  '오늘은 말보다 들어 주는 쪽이 복을 불러요. 한 사람의 이야기를 끝까지 들어 보세요.',
  '서두르지 않으면 오히려 빨리 풀립니다. 큰 결정은 한 박자 쉬고 하세요.',
  '따뜻한 차 한 잔이 마음의 잡음을 내려놓습니다. 오늘의 여유는 내일의 힘.',
  '받을 돈·미뤄 둔 정산을 확인해 보세요. 흐름을 눈으로 보면 돈이 모입니다.',
  '고마운 사람에게 짧은 인사를 보내 보세요. 그 한마디가 인연을 깊게 합니다.',
  '나를 위한 지출 하나가 운을 돕습니다. 오늘은 내가 좋아하는 것에 작게 써 보세요.',
  '집 안의 길을 비워 보세요. 현관과 책상 위를 정리하면 기운이 막힘없이 흐릅니다.',
  '새로운 것을 배우기 좋은 날입니다. 책 몇 쪽, 영상 하나라도 오늘의 나를 키웁니다.',
  '웃을 일이 없어도 한 번 웃어 보세요. 표정이 흐름을 먼저 바꿉니다.',
  '오늘 하루, 당신 편은 당신입니다. 그 사실 하나로 충분한 날도 있습니다.'
];
var CAP_COLOR=[
  {n:'골드',h:'#e6c17a'},{n:'딥네이비',h:'#3b5bdb'},{n:'청록',h:'#4fd1c5'},{n:'산호',h:'#ff8a80'},
  {n:'아이보리',h:'#fffaf0'},{n:'보라',h:'#b794f4'},{n:'연두',h:'#86efac'},{n:'자주',h:'#d977a8'}
];
var CAP_DIR=['동쪽','서쪽','남쪽','북쪽','중앙','남동쪽','남서쪽','북서쪽','북동쪽'];
var cap={init:false, today:null};
var capBtn=document.getElementById('capBtn'), capRes=document.getElementById('capRes');

function kstToday(){ var d=new Date(Date.now()+32400000); var y=d.getUTCFullYear(),m=d.getUTCMonth()+1,dd=d.getUTCDate(); return y+'-'+(m<10?'0':'')+m+'-'+(dd<10?'0':'')+dd; }
function hashStr(s){ var h=5381; for(var i=0;i<s.length;i++){ h=((h*33)^s.charCodeAt(i))>>>0; } return h; }
function makeFortune(seed){
  var h=hashStr(seed);
  return {
    msg: CAP_MSG[h % CAP_MSG.length],
    color: CAP_COLOR[(h>>3) % CAP_COLOR.length],
    num: ((h>>7) % 9) + 1,
    dir: CAP_DIR[(h>>11) % CAP_DIR.length]
  };
}
function initCap(){
  if(cap.init) return; cap.init=true;
  var saved=load('nawoon_capsule_v1', null); var today=kstToday();
  if(saved && saved.date===today && saved.f){ cap.today=saved.f; }
}
function renderCap(f, isExtra){
  capRes.innerHTML='<div class="lab">'+(isExtra?'🎲 번외 복채':'🥠 오늘의 복채 · '+kstToday())+'</div>'
    +'<div class="msg">'+esc(f.msg)+'</div>'
    +'<div class="attrs">'
    +'<div class="attr"><b><span class="dot" style="background:'+f.color.h+'"></span>'+esc(f.color.n)+'</b><span>행운의 색</span></div>'
    +'<div class="attr"><b>'+f.num+'</b><span>행운의 숫자</span></div>'
    +'<div class="attr"><b>'+esc(f.dir)+'</b><span>행운의 방향</span></div>'
    +'</div>'
    +'<div class="share"><button class="btn2 gold" id="capShare">📋 친구에게 공유 복사</button><button class="btn2" id="capMore">🥠 하나 더 뽑기</button></div>';
  capRes.classList.add('show');
  var shareTxt='🥠 오늘의 복채 — '+f.msg+' | 행운의 색 '+f.color.n+' · 숫자 '+f.num+' · 방향 '+f.dir+' | ☯ 나운명리 오늘의 복채: https://nawoon.onrender.com/?tab=games';
  document.getElementById('capShare').addEventListener('click', function(){ copyToClipboard(shareTxt, '✅ 복채 공유 문구를 복사했어요!'); });
  document.getElementById('capMore').addEventListener('click', function(){ drawCap(true); });
  postHeight();
}
function drawCap(isExtra){
  initCap();
  capBtn.classList.remove('shake','open');
  void capBtn.offsetWidth;
  capBtn.classList.add('shake');
  beep(520,80,'triangle'); setTimeout(function(){ beep(700,120,'sine'); }, 500);
  setTimeout(function(){
    capBtn.classList.remove('shake'); capBtn.classList.add('open');
    var f;
    if(!isExtra){ if(!cap.today){ cap.today=makeFortune(kstToday()+'|nawoon'); store('nawoon_capsule_v1', {date:kstToday(), f:cap.today}); } f=cap.today; }
    else { f=makeFortune(kstToday()+'|extra|'+Date.now()+'|'+Math.random()); }
    renderCap(f, isExtra);
  }, 620);
}
capBtn.addEventListener('click', function(){ drawCap(false); });
document.getElementById('capDraw').addEventListener('click', function(){ drawCap(false); });
document.getElementById('capAgain').addEventListener('click', function(){ drawCap(true); });

function postHeight(){ try{ parent.postMessage({isStreamlitMessage:true, type:"streamlit:setFrameHeight", height: Math.ceil(document.documentElement.scrollHeight)+14}, "*"); }catch(e){} }
window.addEventListener('load', postHeight); setTimeout(postHeight,250); setInterval(postHeight,700);
</script></body></html>"""
