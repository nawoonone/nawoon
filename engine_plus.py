# -*- coding: utf-8 -*-
"""
engine_plus.py — 해석 문장 품질 · 사례 매칭 표현 · API 연동 깊이 강화
원본 saju_ml 위에 얹는 해석/표현 레이어 (엔진 교체 아님, 출력 품질 업).
"""
from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional

STEMS = list("甲乙丙丁戊己庚辛壬癸")
BRANCHES = list("子丑寅卯辰巳午未申酉戌亥")
ELEMENT = {
    "甲": "목", "乙": "목", "丙": "화", "丁": "화", "戊": "토", "己": "토",
    "庚": "금", "辛": "금", "壬": "수", "癸": "수",
    "子": "수", "丑": "토", "寅": "목", "卯": "목", "辰": "토", "巳": "화",
    "午": "화", "未": "토", "申": "금", "酉": "금", "戌": "토", "亥": "수",
}
STEM_KR = dict(zip(STEMS, ["갑목", "을목", "병화", "정화", "무토", "기토", "경금", "신금", "임수", "계수"]))
BRANCH_KR = dict(zip(BRANCHES, ["자", "축", "인", "묘", "진", "사", "오", "미", "신", "유", "술", "해"]))

DAY_MASTER_PERSONA = {
    "甲": {
        "title": "큰 나무 · 개척형",
        "core": "앞에서 길을 내는 힘이 있습니다. 혼자 서기보다 ‘방향’을 제시할 때 빛이 납니다.",
        "work": "신규 사업, 리더십, 교육·컨설팅처럼 방향을 잡는 역할이 잘 맞습니다.",
        "love": "솔직하고 큰 그림을 보여주는 관계가 오래갑니다. 잔소리보다 비전 공유가 통합니다.",
        "money": "한 방에 크게 먹기보다, 뿌리(실력·신용)를 박은 뒤 가지를 치는 식이 안전합니다.",
        "health": "간·눈·근골격 과로에 주의. 앉아서만 일하면 기운이 막힙니다.",
    },
    "乙": {
        "title": "덩굴 · 유연 적응형",
        "core": "부러지지 않고 휘어지며 올라갑니다. 환경에 맞춰 전략을 바꾸는 센스가 강점입니다.",
        "work": "조율·협상·디자인·서비스처럼 ‘사람 사이’를 잇는 일이 성과로 이어집니다.",
        "love": "세심한 배려가 매력입니다. 다만 본심을 숨기면 오해가 쌓이니 표현을 연습하세요.",
        "money": "여러 갈래 수입이 잘 맞습니다. 한곳에만 올인하기보다 포트폴리오형 접근이 유리합니다.",
        "health": "간·소화·알레르기 체질 점검. 스트레스가 위로 올라오기 쉽습니다.",
    },
    "丙": {
        "title": "태양 · 확산·표현형",
        "core": "빛나고 드러나는 기운입니다. 숨기면 답답하고, 무대·발표·브랜딩에서 살아납니다.",
        "work": "마케팅, 공연, 교육, 콘텐츠, 영업처럼 ‘보이는 성과’가 있는 현장이 맞습니다.",
        "love": "열정과 솔직함이 강점. 상대 페이스를 무시하면 관계가 타니 호흡 조절이 필요합니다.",
        "money": "인지도·신뢰가 돈이 됩니다. 과시성 소비만 줄이면 수입 창구가 넓어집니다.",
        "health": "심장·혈압·수면. 과로 후 번아웃이 오기 쉬워 쉬는 일정도 일정에 넣으세요.",
    },
    "丁": {
        "title": "촛불 · 집중·정밀형",
        "core": "작아 보여도 한곳을 밝히는 힘입니다. 디테일과 전문성에서 대체 불가능해집니다.",
        "work": "연구, 분석, 전문직, 공예, 상담처럼 깊게 파고드는 역할이 유리합니다.",
        "love": "진심이 깊습니다. 다만 속으로만 삭이면 관계가 식으니 ‘짧게라도 표현’이 필요합니다.",
        "money": "전문 수수료·지적 재산·장기 계약형 수입이 잘 맞습니다. 투기는 비추천 구간이 많습니다.",
        "health": "눈·혈액순환·불안성 긴장. 밤샘을 반복하면 집중력이 급락합니다.",
    },
    "戊": {
        "title": "큰 산 · 신뢰·중심형",
        "core": "흔들리지 않는 중심이 무기입니다. 약속과 책임을 지키면 사람이 모입니다.",
        "work": "관리, 부동산, 제조, 공공·조직의 허브 역할이 안정적으로 성과를 냅니다.",
        "love": "든든함이 매력. 감정 표현이 늦으면 ‘무관심’으로 오해받으니 의식적으로 말을 보태세요.",
        "money": "자산·담보·장기 보유형에 강합니다. 레버리지는 숫자로 한도 정한 뒤만 쓰세요.",
        "health": "소화기·관절·체중 관리. 움직임이 줄면 토 기운이 정체됩니다.",
    },
    "己": {
        "title": "밭 · 양육·실무형",
        "core": "사람을 키우고 일을 다듬는 힘입니다. ‘완성도’와 ‘케어’가 경쟁력입니다.",
        "work": "HR, 교육, 농업·식품, 운영, 고객성공처럼 키우고 관리하는 일이 맞습니다.",
        "love": "헌신형이지만 희생만 하면  Exhausted 됩니다. 받을 것도 분명히 하세요.",
        "money": "꾸준한 적립·배당·구독형 수입이 잘 맞습니다. 한방 투기보다 시스템이 답입니다.",
        "health": "비위·습·부종. 단 음식·야식을 줄이면 컨디션이 눈에 띄게 좋아집니다.",
    },
    "庚": {
        "title": "강철 · 결단·실행형",
        "core": "자르고 결정하는 힘이 있습니다. 미루지 않을 때 가장 강한 사주입니다.",
        "work": "법률, 수술·기술, 금융, 군·경찰, 구조조정처럼 ‘결정’이 필요한 현장이 맞습니다.",
        "love": "직선적 표현이 매력이나 상처도 됩니다. 중요한 말은 한 번 걸러 전하세요.",
        "money": "협상·매각·구조화에서 돈을 법니다. 감정으로 베팅하면 손실이 커집니다.",
        "health": "호흡기·대장·피부. 날카로운 기운이 몸으로는 염증으로 오기 쉽습니다.",
    },
    "辛": {
        "title": "보석 · 품격·정교형",
        "core": "작고 빛나는 완성도를 추구합니다. 브랜드·품질·취향이 곧 경쟁력입니다.",
        "work": "디자인, 보석·패션, 전문 컨설팅, 감사·품질관리처럼 ‘완성도’가 보이는 일.",
        "love": "센스와 배려가 돋보입니다. 자존심 싸움만 피하면 관계가 고급스럽게 유지됩니다.",
        "money": "고마진·소수 정예 고객이 맞습니다. 싸게 많이 팔기보다 가치를 올리세요.",
        "health": "호흡기·피부·스트레스성 긴장. 완벽주의가 수면을 해칩니다.",
    },
    "壬": {
        "title": "큰 물 · 흐름·확장형",
        "core": "막히면 우회하고, 트이면 멀리 갑니다. 정보·인맥·이동이 돈을 만듭니다.",
        "work": "무역, 물류, 미디어, 여행, 투자, 외교·협상처럼 흐름을 다루는 일.",
        "love": "자유와 솔직함이 매력. 상대가 안정형을 원할 때는 일정·약속을 문서화하세요.",
        "money": "순환·회전이 핵심입니다. 묶인 자금이 길면 답답해지니 유동성 관리가 우선입니다.",
        "health": "신장·방광·부종·과로. 물을 다루듯 수면과 휴식을 일정에 넣으세요.",
    },
    "癸": {
        "title": "비·이슬 · 직관·스며듦형",
        "core": "보이지 않게 스며들어 판을 바꿉니다. 직관과 리서치가 무기입니다.",
        "work": "연구, 심리, 데이터, 치유, 글쓰기, 전략 스태프처럼 뒤에서 판을 짜는 역할.",
        "love": "깊은 공감이 강점. 다만 안개처럼 입장을 흐리면 상대가 불안해합니다.",
        "money": "로열티·지식·장기 투자 수익이 잘 맞습니다. 충동 매매는 피하세요.",
        "health": "신장·호르몬·면역. 추위·야근에 약하니 보온과 수면이 보약입니다.",
    },
}

TOPIC_SCRIPTS = {
    "연애": {
        "hooks": ["관계의 문", "만남·진전 타이밍", "상대와 호흡"],
        "do": "상대에게 ‘구체적 한 가지’만 제안해 보세요. (만남 일정, 대화 주제, 관계 정의 중 하나)",
        "dont": "모호한 기대만 키운 채 연락을 늘리지 마세요. 신호가 없으면 한 템포 쉬세요.",
    },
    "결혼": {
        "hooks": ["혼인 창", "가족·조건 조율", "생활 리듬 합의"],
        "do": "조건·일정·주거 중 가장 막힌 한 가지를 문서로 정리해 상대와 맞춰 보세요.",
        "dont": "주변 시선 때문에 서두르지 마세요. 창이 열릴 때 움직이는 편이 갈등가 적습니다.",
    },
    "재물": {
        "hooks": ["현금 흐름", "수입 창구", "지출 누수"],
        "do": "이번 달 수입·고정비·투자 가능액을 숫자 세 줄로 적어 보세요.",
        "dont": "감으로 레버리지를 키우지 마세요. 한도·손절을 미리 정한 뒤에만 움직이세요.",
    },
    "사업": {
        "hooks": ["아이템 검증", "고객 한 명", "현금 회전"],
        "do": "아이디어를 최소 제품(또는 제안서)로 만들어 실제 고객 한 명에게 보여 주세요.",
        "dont": "간판·인테리어·대규모 고정비부터 쓰지 마세요. 수요 확인이 먼저입니다.",
    },
    "직장": {
        "hooks": ["역할 재정의", "평가·가시성", "이동 타이밍"],
        "do": "이번 분기 성과를 ‘숫자 한 줄’로 만들어 상사·동료에게 공유할 준비를 하세요.",
        "dont": "불만만 쌓아 두고 不动하지 마세요. 이직·이동은 서류와 일정부터 잡으세요.",
    },
    "건강": {
        "hooks": ["회복 리듬", "과로 신호", "검진 포인트"],
        "do": "이번 주 수면·식사·움직임 중 하나만 고정 루틴으로 만드세요.",
        "dont": "충·형 해에 무리한 스케줄·장거리 이동을 겹치지 마세요.",
    },
    "종합": {
        "hooks": ["올해 테마", "쓸 힘 vs 아낄 힘", "한 가지 실행"],
        "do": "오늘 할 일 중 ‘사주 흐름과 맞는 한 가지’만 골라 끝마치세요.",
        "dont": "모든 영역을 동시에 고치려 하지 마세요. 창이 열린 영역부터입니다.",
    },
}


def detect_topic(question: str) -> str:
    q = (question or "").lower()
    pairs = [
        ("연애", ["연애", "썸", "이성", "남자친구", "여자친구", "재회"]),
        ("결혼", ["결혼", "혼인", "예식", "배우자"]),
        ("재물", ["재물", "돈", "투자", "주식", "저축", "빚", "대출"]),
        ("사업", ["사업", "창업", "가게", "매출"]),
        ("직장", ["직장", "이직", "승진", "취업", "면접", "커리어", "진로"]),
        ("건강", ["건강", "병원", "아픈", "수술", "수면"]),
    ]
    for name, keys in pairs:
        if any(k in q for k in keys):
            return name
    return "종합"


def persona_block(day_stem: str) -> str:
    p = DAY_MASTER_PERSONA.get(day_stem) or DAY_MASTER_PERSONA["戊"]
    kr = STEM_KR.get(day_stem, day_stem)
    return (
        f"### 일간 캐릭터 · {kr} ({p['title']})\n"
        f"{p['core']}\n\n"
        f"- **일·역할:** {p['work']}\n"
        f"- **관계:** {p['love']}\n"
        f"- **재물:** {p['money']}\n"
        f"- **건강:** {p['health']}\n"
    )


def strength_block(feats: dict) -> str:
    strength = feats.get("강약") or ""
    season = feats.get("계절") or ""
    lines = ["### 몸·쓰기 (강약 운영)"]
    if strength == "신약":
        lines.append(
            f"월령·계절({season or '-'}) 기준으로 **신약** 기미가 있습니다. "
            "인성·비겁으로 몸을 먼저 세우고, 관·재는 ‘자리가 열릴 때만’ 취하는 편이 실전에서 덜 다칩니다."
        )
    elif strength == "신강":
        lines.append(
            f"월령·계절({season or '-'}) 기준으로 **신강** 기미가 있습니다. "
            "식상으로 빼거나 재·관으로 흘려보내는 해가 성과가 납니다. 막힌 채 힘만 쓰면 충돌이 커집니다."
        )
    else:
        lines.append(
            "강약이 한쪽으로 극단이지 않습니다. 대운·세운이 어느 오행을 살리느냐에 따라 "
            "‘쓸 해’와 ‘아낄 해’를 나누는 운영이 맞습니다."
        )
    five = " · ".join(f"{k}{feats.get(k, 0)}" for k in ["목", "화", "토", "금", "수"])
    lines.append(f"오행 분포: {five}")
    rel = f"충{feats.get('충', 0)} 합{feats.get('합', 0)} 형{feats.get('형', 0)}"
    lines.append(f"관계 구조: {rel}")
    return "\n".join(lines)


def timing_block(day_stem: str, gender: str, meta: dict, topic: str, feats: dict) -> str:
    sewoon = meta.get("sewoon") or []
    dayun = meta.get("dayun") or []
    my_e = ELEMENT.get(day_stem or "甲", "토")
    # topic -> ten god category
    cat_map = {
        "연애": "관성" if gender == "여" else "재성",
        "결혼": "관성" if gender == "여" else "재성",
        "재물": "재성",
        "사업": "식상",
        "직장": "관성",
        "건강": "인성",
        "종합": "비겁",
    }
    cat = cat_map.get(topic, "비겁")
    ten = {
        "목": {"비겁": "목", "식상": "화", "재성": "토", "관성": "금", "인성": "수"},
        "화": {"비겁": "화", "식상": "토", "재성": "금", "관성": "수", "인성": "목"},
        "토": {"비겁": "토", "식상": "금", "재성": "수", "관성": "목", "인성": "화"},
        "금": {"비겁": "금", "식상": "수", "재성": "목", "관성": "화", "인성": "토"},
        "수": {"비겁": "수", "식상": "목", "재성": "화", "관성": "토", "인성": "금"},
    }
    target_e = ten.get(my_e, ten["토"]).get(cat, "토")
    target_chars = [k for k, v in ELEMENT.items() if v == target_e]

    triggers = []
    for sy in sewoon:
        gz = sy.get("ganzhi") or ""
        if any(c in gz for c in target_chars):
            mark = " ★올해" if sy.get("current") else ""
            triggers.append(f"- **{sy.get('year')}년 ({gz}) 세운**{mark}")
    for dy in dayun[:8]:
        gz = dy.get("ganzhi") or ""
        if any(c in gz for c in target_chars):
            triggers.append(
                f"- **{dy.get('start_age')}~{dy.get('end_age')}세 ({gz} 대운)** "
                f"{dy.get('start_year')}~{dy.get('end_year')}"
            )

    script = TOPIC_SCRIPTS.get(topic) or TOPIC_SCRIPTS["종합"]
    lines = [
        f"### {topic} · 시기와 행동",
        f"일간 **{day_stem}** 기준, {topic}을 건드리는 핵심 에너지는 **{cat}({target_e})** 쪽입니다.",
        "",
        "**주목 구간**",
    ]
    if triggers:
        lines.extend(triggers[:6])
    else:
        lines.append("- 뚜렷한 발동 구간이 약합니다. 아래 일상 지침을 기본 운영으로 두세요.")
    lines += [
        "",
        f"**오늘/이번 주 실행**",
        f"- DO: {script['do']}",
        f"- DON'T: {script['dont']}",
    ]
    if feats.get("충") or feats.get("형"):
        lines.append(
            "\n원국에 충·형이 있어 변동·스트레스가 커질 수 있는 해입니다. "
            "해당 세운에는 계약·이동·건강 일정을 한 번 더 고정하세요."
        )
    return "\n".join(lines)


def cases_block(cases: List[dict], limit: int = 5) -> str:
    if not cases:
        return (
            "### 유사 실전 사례\n"
            "아직 매칭된 생애 기록이 부족합니다. 데이터가 로드되면 "
            "결혼·직업·재물 연도를 내 대운표에 옮겨 보는 비교가 가능합니다."
        )
    lines = ["### 유사 실전 사례로 본 패턴",
             "명식이 닮은 공개 사례입니다. 연도를 그대로 따르라는 뜻이 아니라, "
             "**같은 십신·대운 자리에서 어떤 종류의 일이 열렸는지** 보는 참고입니다.", ""]
    for i, c in enumerate(cases[:limit], 1):
        sim = c.get("similarity")
        sim_s = f"{float(sim):.0%}" if sim is not None else "-"
        pillars = c.get("pillars_text") or c.get("pillars") or ""
        name = c.get("name") or f"사례 {i}"
        lines.append(f"**{i}. {name}** · 유사도 {sim_s} · `{pillars}`")
        life = c.get("life") or {}
        if isinstance(life, dict) and life:
            # compact life hints
            bits = []
            for k in ("직업", "결혼", "재물", "건강", "학력", "career", "marriage"):
                if k in life and life[k]:
                    bits.append(f"{k}: {life[k]}")
            if bits:
                lines.append("- " + " / ".join(str(b) for b in bits[:4]))
            else:
                # try nested summary
                summary = life.get("summary") or life.get("요약")
                if summary:
                    lines.append(f"- {summary}")
        src = c.get("contest") or c.get("source_file") or ""
        if src:
            lines.append(f"- 출처: {src}")
        lines.append("")
    return "\n".join(lines)


def api_enrich_block(api_payload: Optional[dict]) -> str:
    """Saju API interpret 응답을 사람이 읽는 문장으로만 정리."""
    if not api_payload or not isinstance(api_payload, dict):
        return ""
    yong = api_payload.get("yongsin") or api_payload.get("용신") or api_payload.get("interpret") or {}
    if isinstance(yong, str):
        return f"### API 보강 해석\n{yong}"
    if not isinstance(yong, dict):
        return ""
    lines = ["### API 보강 해석 (실시간)"]
    mapping = [
        ("일간강약", "일간 강약"),
        ("strength_label", "일간 강약"),
        ("용신", "용신"),
        ("useful_element_label", "용신"),
        ("희신", "희신"),
        ("기신", "기신(주의)"),
        ("설명", "요약"),
        ("summary", "요약"),
    ]
    seen = set()
    for key, label in mapping:
        val = yong.get(key)
        if val and label not in seen:
            lines.append(f"- **{label}:** {val}")
            seen.add(label)
    return "\n".join(lines) if len(lines) > 1 else ""


def build_rich_reading(
    feats: dict,
    row: dict,
    meta: dict,
    cases: List[dict],
    question: str,
    api_payload: Optional[dict] = None,
    case_limit: int = 5,
) -> str:
    """고품질 종합 상담 문장."""
    day_stem = feats.get("일간") or row.get("day_stem") or meta.get("day_stem") or "甲"
    gender = meta.get("gender") or row.get("gender") or ""
    topic = detect_topic(question)
    pillars = (
        f"{row.get('year_stem','')}{row.get('year_branch','')} "
        f"{row.get('month_stem','')}{row.get('month_branch','')} "
        f"{row.get('day_stem','')}{row.get('day_branch','')} "
        f"{row.get('hour_stem','')}{row.get('hour_branch','')}"
    ).strip()

    parts = [
        f"## 상담 리포트 · {topic}",
        f"명식 `{pillars}` · 일간 **{day_stem}{STEM_KR.get(day_stem, '')}** · 성별 {gender or '-'}",
        "",
        persona_block(day_stem),
        strength_block(feats or {}),
        "",
        timing_block(day_stem, gender, meta or {}, topic, feats or {}),
        "",
        cases_block(cases or [], limit=case_limit),
    ]
    api_txt = api_enrich_block(api_payload)
    if api_txt:
        parts += ["", api_txt]

    parts += [
        "",
        "### 한 줄 결론",
        TOPIC_SCRIPTS.get(topic, TOPIC_SCRIPTS["종합"])["do"],
        "",
        "※ 시기와 선택의 패턴을 제시합니다. 특정 금액·질병명·혼인 확정이 아닙니다.",
    ]
    return "\n".join(parts)


def build_chat_reply(
    question: str,
    feats: dict,
    row: dict,
    meta: dict,
    cases: List[dict],
    api_payload: Optional[dict] = None,
) -> str:
    """채팅용 — 질문에 바로 답하는 밀도 높은 단답 + 근거."""
    day_stem = feats.get("일간") or row.get("day_stem") or meta.get("day_stem") or "甲"
    gender = meta.get("gender") or row.get("gender") or ""
    topic = detect_topic(question)
    persona = DAY_MASTER_PERSONA.get(day_stem) or DAY_MASTER_PERSONA["戊"]
    script = TOPIC_SCRIPTS.get(topic) or TOPIC_SCRIPTS["종합"]

    head = (
        f"**질문 의도:** {topic}\n"
        f"일간 **{day_stem}** ({persona['title']}) 기준으로 보면, "
        f"{script['hooks'][0]}이 핵심입니다.\n"
    )
    body = timing_block(day_stem, gender, meta or {}, topic, feats or {})
    # trim cases to 2 for chat
    cases_txt = cases_block(cases or [], limit=2)
    api_txt = api_enrich_block(api_payload)
    tail = f"\n**바로 실행:** {script['do']}\n**피하기:** {script['dont']}"
    chunks = [head, body, cases_txt, tail]
    if api_txt:
        chunks.insert(2, api_txt)
    return "\n\n".join(chunks)


def try_fetch_api_interpret(birth: dict, api_key: Optional[str]) -> Optional[dict]:
    """Optional live API call. Returns payload or None. Never raises."""
    if not api_key:
        return None
    try:
        import requests
        base = "https://saju-api.pages.dev"
        # best-effort endpoints; ignore failures
        r = requests.post(
            f"{base}/api/v1/interpret",
            headers={"Content-Type": "application/json", "X-API-Key": api_key},
            json=birth,
            timeout=12,
        )
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None
