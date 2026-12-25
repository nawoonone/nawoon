# -*- coding: utf-8 -*-
"""나운명리 정통 고전 심층 풀이(1차) 엔진.

근거 자료(모두 사용자 본인 소유):
- Google Drive 명리 고전·이론 요약 17편: 궁통보감(조후 20셀)·자평진전(팔정격 순역용·상신/구신)·
  적천수(병약)·난강망(십간 통변)·연해자평·삼명통회·명리정종·용신론·격국론·십이운성·십신론 등
- 나운명리 연구소 자체 원고 <오행의 특징-목> PDF: 십이운성 120셀 표(음양순행·동생동사·수토동궁),
  목(木) 물상·직업·음식·건강·처방
- 데이터는 classic_v2_data.json 한 파일에 모여 있다(확장 슬롯 ilju60·mulsang_extra 포함).
"""
from __future__ import annotations

import json
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(_HERE, "nawoon_classic_v2.json")

ORDER = ["목", "화", "토", "금", "수"]
SEASON_BY_BRANCH = {
    "寅": "봄", "卯": "봄", "辰": "봄",
    "巳": "여름", "午": "여름", "未": "여름",
    "申": "가을", "酉": "가을", "戌": "가을",
    "亥": "겨울", "子": "겨울", "丑": "겨울",
}
PAIR = {"甲": "甲乙", "乙": "甲乙", "丙": "丙丁", "丁": "丙丁", "戊": "戊己",
        "己": "戊己", "庚": "庚辛", "辛": "庚辛", "壬": "壬癸", "癸": "壬癸"}
PAIR_HANGUL = {"甲乙": "갑을목", "丙丁": "병정화", "戊己": "무기토", "庚辛": "경신금", "壬癸": "임계수"}

_SAENG0 = {"목": "화", "화": "토", "토": "금", "금": "수", "수": "목"}
_GEUK0 = {"목": "토", "토": "수", "수": "화", "화": "금", "금": "목"}


def _has_batchim(ch):
    o = ord(ch) - 0xAC00
    return 0 <= o < 11172 and o % 28 != 0


def _josa_eul(word):
    return "을" if word and _has_batchim(word[-1]) else "를"


def _josa_ira(word):
    return "이라" if word and _has_batchim(word[-1]) else "라"


def load_data(path=None):
    with open(path or DATA_PATH, encoding="utf-8") as f:
        return json.load(f)


DATA = load_data()


def _g(G, name, default=None):
    if isinstance(G, dict):
        return G.get(name, default)
    return getattr(G, name, default)


def johu_cell(day_stem, month_branch):
    """일간(천간)과 월지 → (쌍, 계절, 20셀 dict)."""
    pair = PAIR.get(day_stem, "")
    season = SEASON_BY_BRANCH.get(month_branch, "")
    cell = DATA["johu20"].get(pair, {}).get(season)
    return pair, season, cell


def twelve_stage(stem, branch):
    """오행의 특징-목 PDF <표 7> 120셀 표 그대로 (음양순행·동생동사·수토동궁)."""
    return DATA["twelve"]["table"].get(stem, {}).get(branch, "")


def twelve_energy(stage):
    return DATA["twelve"]["energy"].get(stage, 0)


def nayin_of(year_stem, year_branch):
    """연주 60갑자 → 납음오행 이름·오행 (삼명통회)."""
    stems = "甲乙丙丁戊己庚辛壬癸"
    branches = "子丑寅卯辰巳午未申酉戌亥"
    if year_stem not in stems or year_branch not in branches:
        return "", ""
    si, bi = stems.index(year_stem), branches.index(year_branch)
    idx = next((k for k in range(60) if k % 10 == si and k % 12 == bi), None)
    if idx is None:
        return "", ""
    name = DATA["nayin"][idx // 2]
    return name, name[-1]


def _pa_hit(god, gods, spec):
    """자평진전 파격(破格) 조건 판정 — 9종 격국."""
    if god == "정관":
        return spec.get("상관", 0) >= 1
    if god == "편관":
        return (spec.get("식신", 0) + spec.get("상관", 0) == 0) and gods.get("인성", 0) == 0
    if god in ("정재", "편재"):
        return gods.get("비겁", 0) >= 3 and gods.get("식상", 0) <= 1
    if god in ("정인", "편인"):
        return gods.get("재성", 0) >= 3
    if god == "식신":
        return spec.get("편인", 0) >= 1
    if god == "상관":
        return spec.get("정관", 0) >= 1
    if god == "비견":  # 건록월겁격
        return gods.get("관성", 0) == 0 and gods.get("식상", 0) == 0
    if god == "겁재":  # 양인격
        return spec.get("편관", 0) == 0 and spec.get("정관", 0) == 0
    return False


def compute(wrow, G):
    """wrow(app.calculate_chart 결과 dict) → 1차 고전 심층 분석 dict."""
    ELEMENT = _g(G, "ELEMENT", {})
    STEM_HANGUL = _g(G, "STEM_HANGUL", {})
    BRANCH_HANGUL = _g(G, "BRANCH_HANGUL", {})
    saeng = _g(G, "_SAENG", _SAENG0)
    geuk = _g(G, "_GEUK", _GEUK0)

    day_stem = wrow.get("day_stem", "")
    day_branch = wrow.get("day_branch", "")
    day_elem = ELEMENT.get(day_stem, "")
    day_h = STEM_HANGUL.get(day_stem, day_stem)
    month_branch = wrow.get("month_branch", "")
    month_h = BRANCH_HANGUL.get(month_branch, month_branch)

    counts = _g(G, "_elem_counts")(wrow)
    gods = _g(G, "_god_counts")(wrow)
    spec = _g(G, "_specific_gods")(wrow)
    strength_label, deuk, sscore = _g(G, "_strength")(wrow)
    johu_key, johu_desc = _g(G, "_johu")(wrow)
    layers = _g(G, "_yongsin_layers")(wrow)
    gyeok, gyeok_god, tu = _g(G, "_gyeokguk")(wrow)

    # ---------- 1) 조후 20셀 ----------
    pair, season, cell = johu_cell(day_stem, month_branch)
    need = list(cell["need"]) if cell else []
    primary = need[0] if need else ""
    stems_in = [wrow.get(k, "") for k in ("year_stem", "month_stem", "day_stem", "hour_stem") if wrow.get(k)]
    tus = bool(primary) and any(ELEMENT.get(s) == primary for s in stems_in)
    cnt_primary = counts.get(primary, 0) if primary else 0
    if tus:
        grade = "충족 — 천간에 드러나 있어요"
    elif cnt_primary > 0:
        grade = "충족 — 지지에 숨어 있어요"
    else:
        grade = "보완 필요 — 원국에 없어요"
    johu = {
        "pair": pair, "pair_hangul": PAIR_HANGUL.get(pair, ""), "season": season,
        "need": need, "primary": primary, "make": cell["make"] if cell else "",
        "txt": cell["txt"] if cell else "", "count": cnt_primary, "tus": tus,
        "grade": grade, "johu_key": johu_key, "johu_desc": johu_desc,
    }

    # ---------- 2) 격국 팔정격 순용·역용 + 상신/구신 ----------
    gk = DATA["gyeok"].get(gyeok_god, {})
    if not gk:
        # 격국 미정이면 월지 본기 기준으로 안내만
        gk = {"name": gyeok, "kind": "-", "yong": "월지 본기 십성이 격국의 출발점이에요.",
              "sang": [], "gu": [], "pa_name": "", "adv": "월지의 본기(핵심 글자)를 먼저 살펴보세요.",
              "classic": "격은 월령에서 구한다."}

    def _has(tok):
        if tok in ("비겁", "식상", "재성", "관성", "인성"):
            return gods.get(tok, 0) > 0
        return spec.get(tok, 0) > 0

    sang_ok = any(_has(t) for t in gk.get("sang", []))
    gu_ok = any(_has(t) for t in gk.get("gu", []))
    pa_hit = _pa_hit(gyeok_god, gods, spec) if gyeok_god else False
    if pa_hit and gu_ok:
        result = "구신으로 구제(救) — 파격을 다시 살려요"
    elif pa_hit:
        result = "파격 주의(破格) — 구신이 필요해요"
    elif sang_ok:
        result = "성격(成格) — 상신이 받쳐 줘요"
    else:
        result = "평이 — 상신을 보강하면 좋아요"
    gyeokguk = {
        "grade_name": gyeok, "god": gyeok_god, "name": gk["name"], "kind": gk["kind"],
        "yong": gk["yong"], "sang": gk.get("sang", []), "gu": gk.get("gu", []),
        "sang_ok": sang_ok, "gu_ok": gu_ok, "pa_name": gk.get("pa_name", ""),
        "pa_hit": pa_hit, "result": result, "adv": gk["adv"], "classic": gk["classic"],
        "tu": bool(tu),
    }

    # ---------- 3) 용신 3원칙 + 적천수 병약 ----------
    eokbu = layers.get("억부", "")
    johu_need = primary
    tonggwan = ""
    for a in ORDER:
        b = geuk.get(a)
        if b and counts.get(a, 0) >= 3 and counts.get(b, 0) >= 3:
            tonggwan = saeng.get(a, "")
            break
    if season in ("겨울", "여름") and johu_need:
        basis = f"조후 우선 — {season}생"
        final2 = johu_need
    elif tonggwan:
        basis = "통관 우선 — 두 기운의 다툼을 중재"
        final2 = tonggwan
    else:
        basis = "억부 우선 — 강약의 균형"
        final2 = eokbu
    hee = saeng.get(final2, "")
    gi = next((e for e in ORDER if geuk.get(e) == final2), "")
    cand = [e for e in ORDER if geuk.get(e) == final2 and counts.get(e, 0) >= 2]
    byeong = max(cand, key=lambda e: counts.get(e, 0)) if cand else ""
    yak = next((e for e in ORDER if geuk.get(e) == byeong), "") if byeong else ""
    yak_ok = bool(yak) and counts.get(yak, 0) > 0
    if byeong:
        cheongtak = ("청(淸) — 병을 다스릴 약이 원국에 있어요" if yak_ok
                     else "탁(濁) — 약 기운을 보충하면 트여요")
    else:
        cheongtak = "청탁 고름 — 큰 병 없음"
    yongsin = {
        "eokbu": eokbu, "johu": johu_need, "tonggwan": tonggwan,
        "basis": basis, "final": final2, "hee": hee, "gi": gi,
        "byeong": byeong, "yak": yak, "yak_ok": yak_ok, "cheongtak": cheongtak,
        "legacy_final": layers.get("최종", ""), "legacy_johu": layers.get("조후", ""),
    }

    # ---------- 4) 십이운성 120셀 (오행의 특징-목 PDF 표 기반) ----------
    rows = []
    pos_defs = [("년주", "year_stem", "year_branch"), ("월주", "month_stem", "month_branch"),
                ("일주", "day_stem", "day_branch"), ("시주", "hour_stem", "hour_branch")]
    for label, sk, bk in pos_defs:
        st, br = wrow.get(sk, ""), wrow.get(bk, "")
        if not st or not br:
            continue
        stage = twelve_stage(st, br)
        if not stage:
            continue
        rows.append({
            "pos": label, "pillar": st + br, "branch": br,
            "branch_h": BRANCH_HANGUL.get(br, br), "stage": stage,
            "stage_label": DATA["twelve"]["label"].get(stage, stage),
            "energy": twelve_energy(stage),
            "mean": DATA["twelve"]["mean"].get(stage, ""),
        })
    day_stage = twelve_stage(day_stem, day_branch)
    twelve = {
        "rows": rows, "day_stage": day_stage,
        "day_stage_label": DATA["twelve"]["label"].get(day_stage, day_stage),
        "day_energy": twelve_energy(day_stage),
        "day_mean": DATA["twelve"]["mean"].get(day_stage, ""),
        "note": "나운명리 연구소 원고 <오행의 특징-목> 표 7 (음양순행·동생동사·수토동궁) 기준",
    }

    # ---------- 5) 물상 심화 (목 편 PDF) ----------
    mok = DATA["mulsang"].get("목", {})
    if day_elem == "목":
        st_info = mok["stems"].get(day_stem, {})
        br_info = mok["branches"].get(month_branch, {})
        ms = {
            "has_detail": True, "element": "목", "title": mok["title"], "story": mok["story"],
            "nature": mok["nature"], "numbers": mok["numbers"], "jobs": mok["jobs"],
            "majors": mok["majors"], "foods": mok["foods"], "organs": mok["organs"],
            "face": mok["face"], "organs6": mok["organs6"], "season": mok["season"],
            "direction": mok["direction"], "air": mok["air"], "color": mok["color"],
            "sound": mok["sound"], "brain": mok["brain"], "literature": mok["literature"],
            "war": mok["war"], "sigh": mok["sigh"], "mouth": mok["mouth"], "eye": mok["eye"],
            "nose": mok["nose"], "day_time": mok["day_time"], "life": mok["life"],
            "character": mok["character"], "mind": mok["mind"], "health": mok["health"],
            "care": mok["care"], "products": mok["products"], "mind_bright": mok["mind_bright"],
            "mind_shadow": mok["mind_shadow"],
            "stem": {"char": day_stem, "hangul": STEM_HANGUL.get(day_stem, day_stem), **st_info},
            "branch": ({"char": month_branch, "hangul": BRANCH_HANGUL.get(month_branch, month_branch), **br_info}
                       if br_info else {}),
            "note": "",
        }
    else:
        ms = {
            "has_detail": False, "element": day_elem,
            "note": f"현재 Drive 원고는 목(木) 편만 있어요. {day_elem} 편은 원고가 확보되면 2차 업데이트에서 채워요.",
        }

    # ---------- 6) 난강망 십간 통변 + 고전 한 줄 평 ----------
    ng = DATA["nangang"].get(day_stem, {})
    year_pillar = wrow.get("year_stem", "") + wrow.get("year_branch", "")
    nayin_name, nayin_elem = nayin_of(wrow.get("year_stem", ""), wrow.get("year_branch", ""))
    result_short = result.split(" —")[0]
    grade_short = "충족해요" if grade.startswith("충족") else "보완 필요해요"
    liners = [
        {"book": "연해자평",
         "text": f"일간 {day_h}({day_elem}){_josa_eul(day_elem)} '나'로 세워 십신으로 관계를 읽는 신법이에요. 지금은 {strength_label}, 격은 {gyeok}이에요."},
        {"book": "자평진전",
         "text": f"월령에서 세운 {gyeok}은 {gk['kind']} — {gk['yong']} 지금 판정: {result_short}."},
        {"book": "궁통보감",
         "text": f"{season}의 {PAIR_HANGUL.get(pair, '')} — {cell['make'] if cell else ''} 조후 기운은 {grade_short}."},
        {"book": "적천수",
         "text": (f"용신 {final2}{_josa_eul(final2)} 극하는 병은 {byeong}, 그 병을 다스리는 약은 {yak} — {cheongtak}."
                  if byeong else f"뚜렷한 병이 없어 {cheongtak}.")},
        {"book": "삼명통회",
         "text": f"연주 {year_pillar}의 납음은 {nayin_name}{_josa_ira(nayin_name)} 옛 기운은 {nayin_elem} 기운이에요."},
        {"book": "명리정종",
         "text": f"신살보다 오행 생극으로 봐요. {day_elem} 일간이 {month_h}월에 태어나 {'월령을 얻었어요' if deuk else '월령을 얻지 못했어요'}."},
        {"book": "난강망",
         "text": f"{day_h} 일간이 가장 반기는 글자는 {ng.get('need', '')}예요."},
    ]

    # ---------- 7) 확장 슬롯(2차): 60갑자 일주 + 개운법 ----------
    ilju_slot = (DATA.get("slots", {}).get("ilju60") or {}).get(day_stem + day_branch, "")

    return {
        "version": DATA.get("version", ""),
        "johu": johu, "gyeokguk": gyeokguk, "yongsin": yongsin, "twelve": twelve,
        "mulsang": ms, "nangang": ng, "liners": liners, "ilju": ilju_slot,
    }


# ==========================================================
# Streamlit(5대 통합 풀이)용 섹션 HTML — 55세+ 모바일 가독성
# ==========================================================
def classic_sections(cv):
    """build_classic의 sections에 이어 붙일 (제목, HTML 본문) 목록."""
    j = cv["johu"]; gk = cv["gyeokguk"]; ys = cv["yongsin"]; tw = cv["twelve"]
    out = []

    need_txt = " · ".join(j["need"]) if j["need"] else "-"
    out.append((
        "① 조후(調候) 20셀 — 궁통보감",
        f"<b>{j['season']}의 {j['pair_hangul']}</b> — {j['txt']}<br/>"
        f"필요한 조후 기운: <b>{need_txt}</b> ({j['make']})<br/>"
        f"지금 원국: <b>{j['grade']}</b> · 체질 조후는 ‘{j['johu_key']}’ — {j['johu_desc']}<br/>"
        f"<i>개운 포인트</i>: {j['primary']} 기운을 일상(색·방향·음식·습관)으로 채우면 조후가 고르게 흘러요."
    ))

    pa_txt = (f"파격 조건 ‘{gk['pa_name']}’ 해당 — " + ("구신이 있어 살려내요" if gk["gu_ok"] else "구신(구제 글자)이 필요해요")
              if gk["pa_hit"] else f"파격 조건 ‘{gk['pa_name']}’ 없음" if gk["pa_name"] else "파격 조건 없음")
    out.append((
        "② 격국 팔정격 — 자평진전 순용·역용",
        f"<b>{gk['name']}</b> · {gk['kind']}{' · 천간 투출' if gk['tu'] else ''}<br/>"
        f"쓰는 법: {gk['yong']}<br/>"
        f"상신(相神): {', '.join(gk['sang']) or '-'} → <b>{'있음' if gk['sang_ok'] else '없음'}</b> · "
        f"구신(救神): {', '.join(gk['gu']) or '-'} → <b>{'있음' if gk['gu_ok'] else '없음'}</b><br/>"
        f"판정: <b>{gk['result']}</b> ({pa_txt})<br/>"
        f"조언: {gk['adv']}<br/><i>『자평진전』 — {gk['classic']}</i>"
    ))

    out.append((
        "③ 용신 3원칙 — 억부·조후·병약(적천수)",
        f"억부 용신: <b>{ys['eokbu']}</b> · 조후 용신: <b>{ys['johu']}</b> · "
        f"통관 용신: <b>{ys['tonggwan'] or '해당 없음'}</b><br/>"
        f"우선 원칙: <b>{ys['basis']}</b> → 최종 용신 <b>{ys['final']}</b> "
        f"(희신 {ys['hee']} · 기신 {ys['gi']})<br/>"
        f"적천수 병약: " + (f"병(病) <b>{ys['byeong']}</b> · 약(藥) <b>{ys['yak']}</b> → <b>{ys['cheongtak']}</b>"
                          if ys["byeong"] else f"<b>{ys['cheongtak']}</b>") + "<br/>"
        f"<i>『적천수』 — 병이 깊어도 좋은 약이 있으면 크게 발복한다.</i>"
    ))

    rws = "".join(
        f"<b>{r['pos']}</b> {r['pillar']}({r['branch_h']}) · {r['stage_label']} ({r['energy']}점)<br/>"
        for r in tw["rows"]
    )
    out.append((
        "④ 십이운성 120셀 — 연·월·일·시 에너지",
        f"{rws}<b>일지 십이운성: {tw['day_stage_label']}</b> ({tw['day_energy']}점) — {tw['day_mean']}<br/>"
        f"<i>{tw['note']}</i>"
    ))

    ng = cv["nangang"]
    ln = "<br/>".join(f"<b>『{x['book']}』</b> {x['text']}" for x in cv["liners"])
    out.append((
        "⑤ 난강망 십간 통변 · 고전 한 줄 평",
        f"<b>난강망 통변</b> — {ng.get('tip', '')} (필요 글자: {ng.get('need', '')})<br/>{ln}"
        + (f"<br/><b>일주 심화(60갑자)</b> — {cv['ilju']}" if cv.get("ilju") else "")
    ))
    return out


def mulsang_sections(cv):
    """build_mulsang의 sections에 이어 붙일 목(木) 편 심화 섹션."""
    ms = cv["mulsang"]
    if not ms.get("has_detail"):
        return [(
            "물상 확장 안내",
            ms.get("note", "") + " 지금은 기존 물상 해설(일간·오행 이미지)을 그대로 보세요."
        )]
    foods = " · ".join(f"{k}: {v}" for k, v in ms["foods"].items())
    st = ms.get("stem") or {}
    br = ms.get("branch") or {}
    out = [
        ("목(木) 물상 심화 — 직업·전공",
         f"{ms['story']}<br/><b>성질</b> {ms['nature']} · <b>숫자</b> {ms['numbers']}<br/>"
         f"<b>직업</b> {ms['jobs']}<br/><b>전공·학과</b> {ms['majors']}"),
        ("목(木) — 음식과 건강 관리",
         f"<b>음식 7류</b> {foods}<br/>"
         f"<b>적용 부위</b> {ms['organs']}<br/>"
         f"<b>얼굴</b> {ms['face']} · <b>장부</b> {ms['organs6']} · <b>계절</b> {ms['season']} · "
         f"<b>방향</b> {ms['direction']} · <b>대기</b> {ms['air']} · <b>색</b> {ms['color']}<br/>"
         f"<b>신경 쓸 증상</b> {', '.join(ms['health'])}<br/>"
         f"<b>돌보는 법</b> {ms['care']}<br/><b>제품</b> {ms['products']}"),
        ("목(木) — 천간·지지 물상과 성정",
         (f"<b>{st.get('char','')}({st.get('hangul','')})</b> 조후 {st.get('johu','')} · 물상 ‘{st.get('mulsang','')}’ · 특징 {st.get('feat','')}<br/>" if st else "")
         + (f"<b>{br.get('char','')}({br.get('hangul','')})</b> 조후 {br.get('johu','')} · 물상 ‘{br.get('mulsang','')}’ · 특징 {br.get('feat','')}<br/>" if br else "")
         + f"하루 <b>{ms['day_time']}</b> · 인생 <b>{ms['life']}</b> · 성격 {ms['character']} · 심성 {ms['mind']}<br/>"
         f"두뇌 {ms['brain']} · 문학 {ms['literature']} · 전쟁 {ms['war']} · 소리 {ms['sound']} · "
         f"입 {ms['mouth']} · 눈 {ms['eye']} · 코 {ms['nose']} · 생리현상 {ms['sigh']}<br/>"
         f"<b>밝은 성정</b> {ms['mind_bright']}<br/><b>기운이 흔들릴 때</b> {ms['mind_shadow']}")
    ]
    return out
