# -*- coding: utf-8 -*-
"""나운명리 엔진 v3 — 물상론(60갑자) × 신살 47종 × 4주 십이운성 × 개운·비방·풍수 처방전.

- 2026-12-26 업그레이드: 결과 첫 화면을 '그림으로 보는 내 사주 · 물상 & 핵심 신살'로 재구성.
- 신살 47종은 전통 공식(일간·월지·삼합·일주·지지짝·순(旬) 기준)으로 정확히 계산한다.
- 데이터 원본: nawoon_v3_data.py (PWA JS와 동일한 표를 쓴다 — 교차검증으로 불일치 0건 확인).
"""
from __future__ import annotations

import nawoon_v3_data as _D

STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
ELEMS = ["목", "화", "토", "금", "수"]

# 천간·지지 오행 (app.py ELEMENT와 동일 규칙 — 독립 실행 가능하도록 상수로 둠)
EL = {}
for _i, _ch in enumerate(STEMS):
    EL[_ch] = ELEMS[_i // 2]
for _i, _ch in enumerate(BRANCHES):
    EL[_ch] = ["수", "토", "목", "목", "토", "화", "화", "토", "금", "금", "토", "수"][_i]
# 음양(+1 양, -1 음)
PL = {}
for _i, _ch in enumerate(STEMS):
    PL[_ch] = 1 if _i % 2 == 0 else -1
for _i, _ch in enumerate(BRANCHES):
    PL[_ch] = 1 if _i % 2 == 0 else -1
# 지지 본기(정기) 천간
JB = {"子": "癸", "丑": "己", "寅": "甲", "卯": "乙", "辰": "戊", "巳": "丙",
      "午": "丁", "未": "己", "申": "庚", "酉": "辛", "戌": "戊", "亥": "壬"}

POS = [("년주", "year_stem", "year_branch"), ("월주", "month_stem", "month_branch"),
       ("일주", "day_stem", "day_branch"), ("시주", "hour_stem", "hour_branch")]

# ---------------- 전통 신살 표 ----------------
CHEONEUL = {"甲": "丑未", "乙": "子申", "丙": "亥酉", "丁": "亥酉", "戊": "丑未",
            "己": "子申", "庚": "丑未", "辛": "寅午", "壬": "卯巳", "癸": "卯巳"}
MUNCHANG = {"甲": "巳", "乙": "午", "丙": "申", "丁": "酉", "戊": "申", "己": "酉",
            "庚": "亥", "辛": "子", "壬": "寅", "癸": "卯"}
HAKDANG = {"甲": "亥", "乙": "午", "丙": "寅", "丁": "酉", "戊": "寅", "己": "酉",
           "庚": "巳", "辛": "子", "壬": "申", "癸": "卯"}
GEUMYEO = {"甲": "辰", "乙": "巳", "丙": "未", "丁": "申", "戊": "未", "己": "申",
           "庚": "戌", "辛": "亥", "壬": "丑", "癸": "寅"}
AMLOCK = {"甲": "亥", "乙": "戌", "丙": "申", "丁": "未", "戊": "申", "己": "未",
          "庚": "巳", "辛": "辰", "壬": "寅", "癸": "丑"}
BOKSEONG = {"甲": "寅子", "乙": "丑卯", "丙": "寅子", "丁": "亥", "戊": "申", "己": "未",
            "庚": "午", "辛": "巳", "壬": "辰", "癸": "丑卯"}
TAEGEUK = {"甲": "子午", "乙": "子午", "丙": "卯酉", "丁": "卯酉", "戊": "辰戌丑未",
           "己": "辰戌丑未", "庚": "寅亥", "辛": "寅亥", "壬": "巳申", "癸": "巳申"}
GUUKIN = {"甲": "戌", "乙": "亥", "丙": "丑", "丁": "寅", "戊": "丑", "己": "寅",
          "庚": "辰", "辛": "巳", "壬": "未", "癸": "申"}
CHEONJU = {"甲": "巳", "乙": "午", "丙": "巳", "丁": "午", "戊": "申", "己": "酉",
           "庚": "亥", "辛": "子", "壬": "寅", "癸": "卯"}
GWANGWI = {"甲": "巳", "乙": "巳", "丙": "申", "丁": "申", "戊": "亥", "己": "亥",
           "庚": "寅", "辛": "寅", "壬": "申", "癸": "申"}
GEONROK = {"甲": "寅", "乙": "卯", "丙": "巳", "丁": "午", "戊": "巳", "己": "午",
           "庚": "申", "辛": "酉", "壬": "亥", "癸": "子"}
YANGIN = {"甲": "卯", "乙": "寅", "丙": "午", "丁": "巳", "戊": "午", "己": "巳",
          "庚": "酉", "辛": "申", "壬": "子", "癸": "亥"}
HONGYEOM = {"甲": "午", "乙": "午申", "丙": "寅", "丁": "未", "戊": "辰", "己": "辰",
            "庚": "戌", "辛": "酉", "壬": "子", "癸": "申"}
CHEONDEOK = {"寅": "丁", "卯": "申", "辰": "壬", "巳": "辛", "午": "亥", "未": "甲",
             "申": "癸", "酉": "寅", "戌": "丙", "亥": "乙", "子": "巳", "丑": "庚"}
CHEONDEOK_HAP = {"寅": "壬", "卯": "巳", "辰": "丁", "巳": "丙", "午": "寅", "未": "己",
                 "申": "戊", "酉": "亥", "戌": "辛", "亥": "庚", "子": "申", "丑": "乙"}
WOLDOEK = {"寅": "丙", "午": "丙", "戌": "丙", "申": "壬", "子": "壬", "辰": "壬",
           "亥": "甲", "卯": "甲", "未": "甲", "巳": "庚", "酉": "庚", "丑": "庚"}
WOLDOEK_HAP = {"寅": "辛", "午": "辛", "戌": "辛", "申": "丁", "子": "丁", "辰": "丁",
               "亥": "己", "卯": "己", "未": "己", "巳": "乙", "酉": "乙", "丑": "乙"}
CHEONUI = {"寅": "丑", "卯": "寅", "辰": "卯", "巳": "辰", "午": "巳", "未": "午",
           "申": "未", "酉": "申", "戌": "酉", "亥": "戌", "子": "亥", "丑": "子"}

# 12신살 — 삼합(연지·일지) 기준. 사주클래스·올바른사주·스미스 공통표.
G12 = {
    "申子辰": {"겁살": "巳", "재살": "午", "천살": "未", "지살": "申", "도화살": "酉", "월살": "戌",
             "망신살": "亥", "장성살": "子", "반안살": "丑", "역마살": "寅", "육해살": "卯", "화개살": "辰"},
    "寅午戌": {"겁살": "亥", "재살": "子", "천살": "丑", "지살": "寅", "도화살": "卯", "월살": "辰",
             "망신살": "巳", "장성살": "午", "반안살": "未", "역마살": "申", "육해살": "酉", "화개살": "戌"},
    "巳酉丑": {"겁살": "寅", "재살": "卯", "천살": "辰", "지살": "巳", "도화살": "午", "월살": "未",
             "망신살": "申", "장성살": "酉", "반안살": "戌", "역마살": "亥", "육해살": "子", "화개살": "丑"},
    "亥卯未": {"겁살": "申", "재살": "酉", "천살": "戌", "지살": "亥", "도화살": "子", "월살": "丑",
             "망신살": "寅", "장성살": "卯", "반안살": "辰", "역마살": "巳", "육해살": "午", "화개살": "未"},
}
TWELVE_NAMES = ["겁살", "재살", "천살", "지살", "도화살", "월살", "망신살", "장성살", "반안살", "역마살", "육해살", "화개살"]

CHUNG = {"子": "午", "午": "子", "丑": "未", "未": "丑", "寅": "申", "申": "寅",
         "卯": "酉", "酉": "卯", "辰": "戌", "戌": "辰", "巳": "亥", "亥": "巳"}
HAP6 = [frozenset(x) for x in ("子丑", "寅亥", "卯戌", "辰酉", "巳申", "午未")]
HARM6 = [frozenset(x) for x in ("子未", "丑午", "寅巳", "卯辰", "申亥", "酉戌")]
WONJIN = [frozenset(x) for x in ("子未", "丑午", "寅酉", "卯申", "辰亥", "巳戌")]
GWIMUN = [frozenset(x) for x in ("子酉", "丑午", "寅未", "卯申", "辰亥", "巳戌")]
SAMHYUNG = [("인사신형", set("寅巳申")), ("축술미형", set("丑戌未"))]
GOSIN = {"寅": "巳", "卯": "巳", "辰": "巳", "巳": "申", "午": "申", "未": "申",
         "申": "亥", "酉": "亥", "戌": "亥", "亥": "寅", "子": "寅", "丑": "寅"}
GWASUK = {"寅": "丑", "卯": "丑", "辰": "丑", "巳": "辰", "午": "辰", "未": "辰",
          "申": "未", "酉": "未", "戌": "未", "亥": "戌", "子": "戌", "丑": "戌"}
PAIR_CHUNG = [frozenset(x) for x in ("子午", "丑未", "寅申", "卯酉", "辰戌", "巳亥")]

GWAEGANG = {"庚辰", "庚戌", "壬辰", "戊戌"}
BAEKHO = {"甲辰", "乙未", "丙戌", "丁丑", "戊辰", "壬戌", "癸丑"}
GORAN = {"甲寅", "乙巳", "丙午", "丁巳", "戊午", "戊申", "辛亥", "壬子"}
EUMYANG = {"丙子", "丁丑", "戊寅", "辛卯", "壬辰", "癸巳", "丙午", "丁未", "戊申", "辛酉", "壬戌", "癸亥"}
SIPAK = {"甲辰", "乙巳", "丙申", "丁亥", "戊戌", "己丑", "庚辰", "辛巳", "壬申", "癸亥"}
HYEONCHIM_STEM = set("甲辛")
HYEONCHIM_BRANCH = set("卯午申")
GOKGAK_STEM = set("乙癸己辛丁")
GOKGAK_BRANCH = set("丑巳")

# 십이운성 120셀 표 — 나운명리 연구소 원고 <오행의 특징-목> 표 7 (음양순행·동생동사·수토동궁)
# nawoon_classic_v2.json 의 twelve.table 과 같은 값 (교차검증 완료).
TW_ORDER = ["장생", "목욕", "관대", "건록", "제왕", "쇠", "병", "사", "묘", "절", "태", "양"]
TW_START = {"甲": "亥", "乙": "亥", "丙": "寅", "丁": "寅", "戊": "申", "己": "申",
            "庚": "巳", "辛": "巳", "壬": "申", "癸": "申"}
TW_ENERGY = {"장생": 85, "목욕": 55, "관대": 70, "건록": 90, "제왕": 100, "쇠": 65,
             "병": 45, "사": 30, "묘": 25, "절": 0, "태": 15, "양": 35}
TW_LABEL = {"묘": "묘(葬墓)", "절": "절(胞絶)", "건록": "건록(臨官)", "양": "양(養)", "태": "태(胎)"}

TOP_PRIORITY = ["천을귀인", "천덕귀인", "월덕귀인", "도화살", "역마살", "화개살", "괴강살",
                "문창귀인", "학당귀인", "홍염살", "금여록", "양인살", "백호대살", "천의성",
                "장성살", "반안살", "건록", "천주귀인", "복성귀인", "태극귀인", "관귀학관",
                "국인귀인", "암록", "천덕합", "월덕합", "현침살", "곡각살", "비인살",
                "지살", "겁살", "재살", "천살", "망신살", "육해살", "월살",
                "원진살", "귀문관살", "공망", "고란살", "고신살", "과숙살", "삼형", "상충",
                "효신살", "음양차착", "십악대패", "천라지망"]
JOB_SAL_PRIORITY = ["역마살", "화개살", "문창귀인", "학당귀인", "도화살", "천을귀인",
                    "괴강살", "천의성", "관귀학관"]

V3_NOTICE = "전통 명리·풍수 기반 생활 참고 팁이며 의료·재무 효능을 보장하지 않습니다."
STEM_H = dict(zip(STEMS, "갑을병정무기경신임계"))
BRANCH_H = dict(zip(BRANCHES, "자축인묘진사오미신유술해"))


# ---------------- 유틸 ----------------
def _josa_iga(word):
    w = str(word or "")
    for ch in reversed(w):
        code = ord(ch)
        if 0xAC00 <= code <= 0xD7A3:
            return "이" if (code - 0xAC00) % 28 != 0 else "가"
    return "가"


def twelve_stage(stem, branch):
    """오행의 특징-목 PDF 표 7 — 십이운성 120셀."""
    if stem not in TW_START or branch not in BRANCHES:
        return ""
    start = BRANCHES.index(TW_START[stem])
    idx = BRANCHES.index(branch)
    return TW_ORDER[(idx - start) % 12]


def sipsung(ds, t):
    if not ds or not t or ds not in EL or t not in EL:
        return "-"
    di = ELEMS.index(EL[ds])
    ti = ELEMS.index(EL[t])
    df = (ti - di) % 5
    same = PL[ds] == PL[t]
    if df == 0:
        return "비견" if same else "겁재"
    if df == 1:
        return "식신" if same else "상관"
    if df == 2:
        return "편재" if same else "정재"
    if df == 3:
        return "편관" if same else "정관"
    return "편인" if same else "정인"


def _rel(a, b):
    """두 지지의 관계 (육합/충/형/해/같음/무관) — 5way 엔진과 같은 규칙."""
    if not a or not b:
        return "무관"
    if a == b:
        return "같음"
    pair = frozenset((a, b))
    if pair in HAP6:
        return "육합"
    if pair in PAIR_CHUNG:
        return "충"
    if pair in HARM6:
        return "해"
    if (a in "丑戌未" and b in "丑戌未") or (a in "寅巳申" and b in "寅巳申") or pair == frozenset("子卯"):
        return "형"
    return "무관"


def _pillars(wrow):
    out = []
    for label, sk, bk in POS:
        st = wrow.get(sk) or ""
        br = wrow.get(bk) or ""
        if not st and not br:
            continue
        out.append({"label": label, "stem": st, "branch": br})
    return out


def _uniq(seq):
    return list(dict.fromkeys(seq))


def _hit_branch(branches, targets):
    return _uniq([label for label, b in branches if b in targets])


def _hit_stem(stems, targets):
    return _uniq([label for label, s in stems if s in targets])


def _hit_any(stems, branches, target):
    """천덕귀인·천덕합처럼 천간/지지 중 하나로 지정된 경우."""
    if target in STEMS:
        return _hit_stem(stems, target)
    return _hit_branch(branches, target)


def _g12_map(branch):
    for g, m in G12.items():
        if branch in g:
            return m
    return {}


# ---------------- 신살 47종 계산 ----------------
def compute_shinsal(wrow):
    P = _pillars(wrow)
    branches = [(x["label"], x["branch"]) for x in P if x["branch"]]
    stems = [(x["label"], x["stem"]) for x in P if x["stem"]]
    day_stem = wrow.get("day_stem", "")
    day_branch = wrow.get("day_branch", "")
    month_branch = wrow.get("month_branch", "")
    year_branch = wrow.get("year_branch", "")
    day_pillar = (day_stem or "") + (day_branch or "")
    bset = {b for _, b in branches}

    found = {}

    # --- 귀인·길신: 일간 기준 ---
    def day_branch_hit(table, allow_empty=False):
        t = table.get(day_stem, "")
        return _hit_branch(branches, t) if t else []

    found["천을귀인"] = day_branch_hit(CHEONEUL)
    found["문창귀인"] = day_branch_hit(MUNCHANG)
    found["학당귀인"] = day_branch_hit(HAKDANG)
    found["금여록"] = day_branch_hit(GEUMYEO)
    found["암록"] = day_branch_hit(AMLOCK)
    found["복성귀인"] = day_branch_hit(BOKSEONG)
    found["태극귀인"] = day_branch_hit(TAEGEUK)
    found["국인귀인"] = day_branch_hit(GUUKIN)
    found["천주귀인"] = day_branch_hit(CHEONJU)
    found["관귀학관"] = day_branch_hit(GWANGWI)
    found["건록"] = day_branch_hit(GEONROK)

    # --- 월지 기준: 천덕·월덕·천덕합·월덕합·천의성 ---
    mb = month_branch
    found["천덕귀인"] = _hit_any(stems, branches, CHEONDEOK.get(mb, "")) if mb else []
    found["월덕귀인"] = _hit_stem(stems, WOLDOEK.get(mb, "")) if mb else []
    found["천덕합"] = _hit_any(stems, branches, CHEONDEOK_HAP.get(mb, "")) if mb else []
    found["월덕합"] = _hit_stem(stems, WOLDOEK_HAP.get(mb, "")) if mb else []
    found["천의성"] = _hit_branch(branches, CHEONUI.get(mb, "")) if mb else []

    # --- 12신살(연지·일지 삼합) ---
    g12_hit = {n: [] for n in TWELVE_NAMES}
    for base in (year_branch, day_branch):
        if not base:
            continue
        m = _g12_map(base)
        for n in TWELVE_NAMES:
            t = m.get(n, "")
            if t and t in bset:
                for label, b in branches:
                    if b == t:
                        g12_hit[n].append(label)
    for n in TWELVE_NAMES:
        found[n] = _uniq(g12_hit[n])

    # --- 일간 기준 (양인·비인·홍염) ---
    yg = YANGIN.get(day_stem, "")
    found["양인살"] = _hit_branch(branches, yg) if yg else []
    found["비인살"] = _hit_branch(branches, CHUNG.get(yg, "")) if yg else []
    found["홍염살"] = day_branch_hit(HONGYEOM)

    # --- 일주 기준 ---
    found["괴강살"] = ["일주"] if day_pillar in GWAEGANG else []
    found["백호대살"] = ["일주"] if day_pillar in BAEKHO else []
    found["고란살"] = ["일주"] if day_pillar in GORAN else []
    found["음양차착"] = ["일주"] if day_pillar in EUMYANG else []
    found["십악대패"] = ["일주"] if day_pillar in SIPAK else []

    # --- 글자 모양(현침·곡각) ---
    hc = []
    for x in P:
        if x["stem"] in HYEONCHIM_STEM or x["branch"] in HYEONCHIM_BRANCH:
            hc.append(x["label"])
    found["현침살"] = _uniq(hc)
    gk_stems = [x["label"] for x in P if x["stem"] in GOKGAK_STEM]
    gk_branches = [x["label"] for x in P if x["branch"] in GOKGAK_BRANCH]
    found["곡각살"] = _uniq(gk_stems + gk_branches) if (gk_stems and gk_branches) else []

    # --- 지지 짝(원진·귀문) : 서로 다른 기둥 ---
    def pair_hits(pair_list):
        pos = []
        for i in range(len(branches)):
            for j in range(i + 1, len(branches)):
                la, ba = branches[i]
                lb, bb = branches[j]
                if frozenset((ba, bb)) in pair_list and la != lb:
                    pos.append(la)
                    pos.append(lb)
        return _uniq(pos)

    found["원진살"] = pair_hits(WONJIN)
    found["귀문관살"] = pair_hits(GWIMUN)

    # --- 공망 (일주 순(旬) 기준) ---
    if day_stem in STEMS and day_branch in BRANCHES:
        si, bi = STEMS.index(day_stem), BRANCHES.index(day_branch)
        k = next((n for n in range(60) if n % 10 == si and n % 12 == bi), None)
        if k is not None:
            xun_start = k - (k % 10)
            empty = {BRANCHES[(xun_start + 10) % 12], BRANCHES[(xun_start + 11) % 12]}
            found["공망"] = _hit_branch(branches, empty)
        else:
            found["공망"] = []
    else:
        found["공망"] = []

    # --- 고신·과숙 (연지·일지 삼합 계절 기준) ---
    gs_pos, gw_pos = [], []
    for base in (year_branch, day_branch):
        if not base:
            continue
        if GOSIN.get(base) and GOSIN[base] in bset:
            gs_pos += [label for label, b in branches if b == GOSIN[base]]
        if GWASUK.get(base) and GWASUK[base] in bset:
            gw_pos += [label for label, b in branches if b == GWASUK[base]]
    found["고신살"] = _uniq(gs_pos)
    found["과숙살"] = _uniq(gw_pos)

    # --- 삼형·상충 ---
    sh_pos = []
    for nm, grp in SAMHYUNG:
        hit = [label for label, b in branches if b in grp]
        if len({b for _, b in branches if b in grp}) >= 2:
            sh_pos += hit
    if "子" in bset and "卯" in bset:
        sh_pos += [label for label, b in branches if b in ("子", "卯")]
    found["삼형"] = _uniq(sh_pos)

    ch_pos = []
    for i in range(len(branches)):
        for j in range(i + 1, len(branches)):
            la, ba = branches[i]
            lb, bb = branches[j]
            if frozenset((ba, bb)) in PAIR_CHUNG and la != lb:
                ch_pos += [la, lb]
    found["상충"] = _uniq(ch_pos)

    # --- 효신살(편인) ---
    ef_pos = []
    for x in P:
        if x["label"] != "일주" and x["stem"] and sipsung(day_stem, x["stem"]) == "편인":
            ef_pos.append(x["label"])
        b = x["branch"]
        if b and sipsung(day_stem, JB.get(b, "")) == "편인":
            ef_pos.append(x["label"])
    found["효신살"] = _uniq(ef_pos)

    # --- 천라지망 ---
    tl = []
    if "戌" in bset and "亥" in bset:
        tl += [label for label, b in branches if b in ("戌", "亥")]
    if "辰" in bset and "巳" in bset:
        tl += [label for label, b in branches if b in ("辰", "巳")]
    found["천라지망"] = _uniq(tl)

    out = []
    for sid in _D.SHINSAL_ORDER:
        pos = _uniq(found.get(sid, []))
        if not pos:
            continue
        meta = _D.SHINSAL[sid]
        out.append({
            "id": sid, "name": sid, "hanja": _D.SHINSAL_HANJA.get(sid, ""),
            "cat": _D.SHINSAL_CAT.get(sid, ""), "pos": pos,
            "short": meta[0], "strength": meta[1], "caution": meta[2],
            "use2027": meta[3], "rx": meta[4],
        })
    return out


# ---------------- 종합 v3 ----------------
def compute(wrow, G=None):
    """row(app.calculate_chart) → v3 dict. G(app 모듈/dict)에서 용신·조후를 가져온다."""
    day_stem = wrow.get("day_stem", "")
    day_branch = wrow.get("day_branch", "")
    pillar = day_stem + day_branch
    pillar_h = STEM_H.get(day_stem, day_stem) + BRANCH_H.get(day_branch, day_branch)
    nick, scene = _D.ILJU60.get(pillar, ("", ""))

    # 오행 개수
    counts = {e: 0 for e in ELEMS}
    P = _pillars(wrow)
    for x in P:
        if x["stem"] in EL:
            counts[EL[x["stem"]]] += 1
        if x["branch"] in EL:
            counts[EL[x["branch"]]] += 1

    # 용신·희신·기신·조후
    yong, hee, gi, johu_key = "", "", "", "평이"
    if G is not None:
        try:
            fn = G.get if isinstance(G, dict) else getattr
            layers = (G.get("_yongsin_layers") if isinstance(G, dict) else G._yongsin_layers)(wrow)
            yong = layers.get("최종", "") or ""
            hee = layers.get("희신", "") or ""
            gi = layers.get("기신", "") or ""
            johu_key = (G.get("_johu") if isinstance(G, dict) else G._johu)(wrow)[0] or "평이"
        except Exception:
            yong = ""
    if yong not in ELEMS:
        yong = min(ELEMS, key=lambda e: (counts.get(e, 0), ELEMS.index(e)))
    if hee not in ELEMS:
        hee = ELEMS[(ELEMS.index(yong) + 1) % 5]
    if gi not in ELEMS:
        gi = ELEMS[(ELEMS.index(yong) + 2) % 5]
    if johu_key not in _D.JOHU_TIP:
        johu_key = "평이"

    sal = compute_shinsal(wrow)
    ids = [x["id"] for x in sal]
    idset = set(ids)

    # 핵심 신살 3~5개
    top = [i for i in TOP_PRIORITY if i in idset][:5]
    if len(top) < 3:
        for x in sal:
            if x["id"] not in top:
                top.append(x["id"])
            if len(top) >= 3:
                break

    # 나만의 신살 캐릭터 한 줄
    prefix = _D.CHAR_DEFAULT
    for keys, pref in _D.CHAR_PREFIX:
        if any(k in idset for k in keys):
            prefix = pref
            break
    s1 = top[0] if top else ""
    s2 = top[1] if len(top) > 1 else ""
    if s1 and s2:
        character = f"{prefix} 사주 · {s1} × {s2}"
    elif s1:
        character = f"{prefix} 사주 · {s1}"
    else:
        character = f"{prefix} 사주"

    # 4주 십이운성 — 봉법(일간 기준) + 거법(일지 본기 기준 보조)
    bong, geo = [], []
    ref_geo = JB.get(day_branch, "")
    for x in P:
        br = x["branch"]
        if not br:
            continue
        stg = twelve_stage(day_stem, br)
        if stg:
            tw = _D.TWELVE.get(stg, ("", "", ""))
            bong.append({
                "pos": x["label"], "pillar": x["stem"] + br, "branch": br, "stage": stg,
                "stage_label": TW_LABEL.get(stg, stg), "energy": TW_ENERGY.get(stg, 0),
                "analogy": tw[0], "strength": tw[1], "caution": tw[2],
            })
        gstg = twelve_stage(ref_geo, br) if ref_geo else ""
        geo.append({"pos": x["label"], "branch": br, "stage": gstg})
    day_stage = twelve_stage(day_stem, day_branch)

    # 오행 물상 균형
    balance = []
    for e in ELEMS:
        c = counts[e]
        b = _D.ELEM_BAL[e]
        if c == 0:
            balance.append({"elem": e, "count": c, "level": "none", "text": b["none"]})
        elif c == 1:
            balance.append({"elem": e, "count": c, "level": "weak", "text": b["weak"]})
        elif c >= 3:
            balance.append({"elem": e, "count": c, "level": "strong", "text": b["strong"]})

    day_elem = EL.get(day_stem, "목")
    # 4대 물상 장면
    job = _D.SCENE_JOB[day_elem].format(nick=nick)
    for sid in JOB_SAL_PRIORITY:
        if sid in idset:
            job += " " + _D.SCENE_JOB_SAL[sid]
            break
    dc = counts[day_elem]
    money_key = "strong" if dc >= 3 else ("weak" if dc <= 1 else "mid")
    money = _D.SCENE_MONEY[money_key].format(yong=yong)
    love = _D.SCENE_LOVE["charm" if ("도화살" in idset or "홍염살" in idset) else "plain"]
    if "원진살" in idset or "귀문관살" in idset:
        love += " " + _D.SCENE_LOVE["warn"]
    rel27 = _rel(day_branch, "未")
    y2027 = _D.SCENE_2027.get(rel27, _D.SCENE_2027["무관"])

    # 개운·비방·풍수 처방전
    rx = [{"name": x["id"], "text": x["rx"]} for x in sal if x["id"] in top][:5]
    gaewoon = {
        "yong": yong, "hee": hee, "gi": gi, "johu": johu_key,
        "el": dict(_D.ELEM_GAEWOON[yong]),
        "gi_avoid": _D.ELEM_GI_AVOID[gi],
        "johu_tip": _D.JOHU_TIP[johu_key],
        "bubang": list(_D.ELEM_BIBANG[yong]),
        "fengshui": dict(_D.ELEM_FENGSHUI[yong]),
        "rx": rx,
        "notice": V3_NOTICE,
    }

    return {
        "ilju": {"pillar": pillar, "hangul": pillar_h, "nick": nick, "scene": scene},
        "shinsal": sal,
        "shinsal_ids": ids,
        "top": top,
        "character": character,
        "twelve": {"bong": bong, "geo": geo, "day_stage": day_stage,
                   "day_stage_label": TW_LABEL.get(day_stage, day_stage)},
        "balance": balance,
        "counts": counts,
        "scenes": {"job": job, "money": money, "love": love, "y2027": y2027, "rel2027": rel27},
        "gaewoon": gaewoon,
        "share": {
            "badge": f"{nick} · {s1}" if s1 else nick,
            "line": f"나는 {nick} · {s1} 사주래요!" if s1 else f"나는 {nick} 사주래요!",
            "character": character,
        },
    }


if __name__ == "__main__":
    sample = {"year_stem": "庚", "year_branch": "午", "month_stem": "戊", "month_branch": "子",
              "day_stem": "庚", "day_branch": "午", "hour_stem": "丙", "hour_branch": "子"}
    v = compute(sample)
    print(v["ilju"], v["character"])
    print([x["id"] for x in v["shinsal"]])
    print(v["twelve"]["bong"])
