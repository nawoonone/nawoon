# -*- coding: utf-8 -*-
"""
사주 상담 지식 베이스 + 특성 매핑.
- 공공인물 ML 규칙(직업)과 사주 특성(십신·오행·강약·충합)을 결합
- 재물/진로/시기/연애 등은 '확정 예언'이 아니라 근거 있는 확률·성향 서술
"""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# ----- 오행·십신 실무 매핑 (시중 사주 실무에서 공통으로 쓰는 프레임) -----
ELEMENT_INDUSTRY = {
    "목": ["교육", "출판", "목재·가구", "섬유", "기획", "스타트업 성장 업무", "상담"],
    "화": ["미디어", "광고", "공연", "요식·주점", "에너지", "뷰티", "영업 현장"],
    "토": ["부동산", "건축", "중개", "농업·식품 유통", "행정", "관리직", "보험"],
    "금": ["금융", "법률", "회계", "기계·금속", "IT 인프라", "의료기기", "군인·경찰"],
    "수": ["물류", "무역", "연구", "온라인 커머스", "관광", "정보·데이터", "종교·철학"],
}

SHISHEN_MEANING = {
    "비견": "동료·경쟁, 자영업 시 동업 이슈, 독립 성향",
    "겁재": "경쟁·쟁재, 투기·급전, 형제·친구 이슈",
    "식신": "기술·생산·표현, 꾸준한 결과물, 의식주 안정",
    "상관": "창의·비판·돌파, 기술 혁신, 조직 마찰 가능",
    "편재": "유동 재물, 사업·투자·영업, 한 탕보다 회전",
    "정재": "고정 수입, 급여·계약금, 안정 자산",
    "편관": "압박·도전·권력, 승부·군인·경영 긴장",
    "정관": "직위·명예·자격, 조직 내 승진·공직",
    "편인": "특수 학습·연구·종교·비정형 지식",
    "정인": "학업·문서·자격증·보호·부동산 인덕",
}

SEASON_MONTHS = {
    "봄": ("인묘진", "대략 2~5월", "시작·확장·채용·런칭"),
    "여름": ("사오미", "대략 5~8월", "노출·매출·대회·발표"),
    "가을": ("신유술", "대략 8~11월", "계약·수확·평가·결산"),
    "겨울": ("해자축", "대략 11~2월", "준비·연구·저축·내실"),
}

# 자주 묻는 질문 (UI·봇 공통)
FAQ_LIST: List[Tuple[str, str]] = [
    ("wealth_scale", "재물 규모와 성격이 궁금해요"),
    ("wealth_how", "어떤 일로 돈을 벌 수 있나요?"),
    ("wealth_when", "돈이 들어올 시기 프레임은?"),
    ("job_fit", "나에게 맞는 직업·업종은?"),
    ("job_change", "이직이 나을까요, 남을까요?"),
    ("business", "사업해도 되는 사주인가요?"),
    ("year_luck", "올해 일·재물에서 조심할 점은?"),
    ("promo", "승진·연봉 상승 가능성이 보이나요?"),
    ("love", "연애·결혼운과 배우자 성향은?"),
    ("health", "건강에서 챙길 부분은?"),
    ("move", "이사·주거·활동 지역 힌트는?"),
    ("people", "귀인과 조심할 인연은?"),
    ("study", "학업·시험·자격증 운은?"),
    ("life", "인생 전체 흐름을 한 줄로"),
]


def active_shishen(feats: dict) -> List[str]:
    out = []
    for k in ["비견", "겁재", "식신", "상관", "편재", "정재", "편관", "정관", "편인", "정인"]:
        if int(feats.get(k, 0) or 0) >= 1:
            out.append(k)
    return out


def wealth_profile(feats: dict) -> Dict[str, Any]:
    jj = int(feats.get("정재", 0) or 0)
    pj = int(feats.get("편재", 0) or 0)
    ss = int(feats.get("식신", 0) or 0)
    sg = int(feats.get("상관", 0) or 0)
    gj = int(feats.get("겁재", 0) or 0)
    strength = str(feats.get("강약", ""))
    day_el = str(feats.get("일간_오행", ""))

    score = jj * 3 + pj * 2 + ss * 2 + max(sg, 0) - gj
    if strength == "신강":
        score += 1
    elif strength == "신약":
        score -= 1

    if score >= 6:
        band = "중상"
        band_txt = "중상 규모까지 노려볼 수 있는 구조. 다만 ‘한 방’보다 사업·전문 수입의 누적 확장에 가깝습니다."
    elif score >= 3:
        band = "중간"
        band_txt = "중간 규모·안정형. 급여·전문 수임·소규모 사업 매출이 현실적인 중심축입니다."
    else:
        band = "소~중"
        band_txt = "소~중 규모. 규모 확장보다 현금흐름·지출 관리·기술 단가가 핵심입니다."

    paths = []
    if jj:
        paths.append("급여·연봉·고정 계약 (정재)")
    if pj:
        paths.append("영업·매매·투자·부업 회전 (편재)")
    if ss:
        paths.append("기술·콘텐츠·제품 생산 후 판매 (식신)")
    if sg:
        paths.append("창의·컨설팅·비정형 서비스 (상관, 리스크 관리 필요)")
    if not paths:
        paths.append("전문 자격·기술 단가 상승이 우선")

    leaks = []
    if gj >= 1:
        leaks.append("겁재: 공동투자·보증·친구 관련 지출 주의")
    if sg >= 2:
        leaks.append("상관 과다: 말·계약 실수, 이직 빈도로 수입 공백")
    if strength == "신약" and (pj + jj) >= 2:
        leaks.append("신약+재성: 재물을 감당·운영할 체력/인력이 필요")

    return {
        "band": band,
        "band_txt": band_txt,
        "paths": paths,
        "leaks": leaks,
        "industries": ELEMENT_INDUSTRY.get(day_el, ["본업 전문 분야"]),
        "score": score,
    }


def career_profile(feats: dict) -> Dict[str, Any]:
    day_el = str(feats.get("일간_오행", ""))
    strength = str(feats.get("강약", ""))
    sh = active_shishen(feats)
    industries = ELEMENT_INDUSTRY.get(day_el, [])

    org = "조직 적응"
    if "정관" in sh or "정인" in sh:
        org = "조직·자격·공직/대기업 프레임에 상대적 유리"
    elif "편재" in sh or "비견" in sh:
        org = "영업·사업·프리랜서 등 자율형에 상대적 유리"
    elif "상관" in sh:
        org = "창의·기술직·비정형 조직. 딱딱한 관료형과는 마찰 가능"

    change = "현상 유지와 이직을 50:50으로 실익 비교"
    if strength == "신강" and ("비견" in sh or "겁재" in sh):
        change = "본인 주도로 판을 바꾸는 이직·독립 검토 가능"
    if strength == "신약":
        change = "단독 이직보다 추천·팀·안정 회사 쪽이 안전"

    biz = "부업·작은 실험부터"
    if "편재" in sh and strength == "신강":
        biz = "사업 적성 상대적 있음 (현금흐름 관리 전제)"
    elif "정재" in sh and "정관" in sh:
        biz = "사업보다 직장·전문직 안정이 통계적으로 무난"

    return {
        "industries": industries,
        "org": org,
        "change": change,
        "business": biz,
        "shishen_note": [f"{k}: {SHISHEN_MEANING[k]}" for k in sh[:5]],
    }


def timing_profile(feats: dict) -> List[str]:
    season = str(feats.get("계절", ""))
    lines = []
    if season in SEASON_MONTHS:
        br, months, theme = SEASON_MONTHS[season]
        lines.append(f"출생 계절({season}) 프레임: {months} ({br}) — {theme}")
    w = wealth_profile(feats)
    if w["band"] in ("중상", "중간"):
        lines.append("재물 실행: 결산·계약이 몰리는 가을 프레임과, 본인 오행 성수기를 겹치세요.")
    strength = str(feats.get("강약", ""))
    if strength == "신약":
        lines.append("신약: 큰 투자·보증은 피하고, 귀인·팀과 动하는 구간을 택하세요.")
    elif strength == "신강":
        lines.append("신강: 본인이 계약서에 사인하는 구간이 성과로 이어지기 쉽습니다.")
    lines.append("연·월 대운 확정은 대운수·세운 조합이 필요합니다. 중요 결정은 만세력 대운표와 병행하세요.")
    return lines


def love_profile(feats: dict) -> List[str]:
    sh = active_shishen(feats)
    lines = []
    if "정재" in sh or "정관" in sh:
        lines.append("안정·책임형 파트너와 인연이 닿기 쉬운 글자 조합이 있습니다.")
    if "편재" in sh or "상관" in sh:
        lines.append("만남 자체는 활발할 수 있으나 관계 기복·선택 기준 필요.")
    if "비견" in sh or "겁재" in sh:
        lines.append("독립 성향이 강해 밀착형 관계에서는 조율이 필요합니다.")
    if not lines:
        lines.append("배우자 성은 시주·대운이 핵심이라, 현 단계에서는 대인 태도 수준으로만 참고하세요.")
    lines.append("결혼 시기는 대운·세운의 관·재 촉기를 보는 것이 실무 표준입니다.")
    return lines


def health_profile(feats: dict) -> List[str]:
    day_el = str(feats.get("일간_오행", ""))
    map_h = {
        "목": "간·담낭·근골격·스트레스성 긴장",
        "화": "심장·혈압·수면·염증",
        "토": "비위·소화·혈당",
        "금": "폐·대장·피부·호흡기",
        "수": "신장·비뇨·피로·순환",
    }
    lines = [f"일간 오행({day_el}) 기준 점검: {map_h.get(day_el, '전반 컨디션')}"]
    if int(feats.get("충", 0) or 0) >= 1:
        lines.append("충이 있어 이동·변동 많은 해에 피로 누적 주의.")
    if str(feats.get("강약")) == "신약":
        lines.append("신약: 과로·수면 부족이 운 기복을 키웁니다.")
    return lines


def people_profile(feats: dict) -> List[str]:
    sh = active_shishen(feats)
    lines = []
    if "정인" in sh or "편인" in sh:
        lines.append("선생·상사·문서/인허가 관련 귀인 운 상대적 유리.")
    if "정관" in sh:
        lines.append("공식 직위·심사·평가자가 도움되는 구조.")
    if "겁재" in sh:
        lines.append("친구·동업 명의 대출·보증은 특히 경계.")
    if int(feats.get("합", 0) or 0) >= 1:
        lines.append("합: 파트너십이 열리지만 조건·지분 문서를 명확히.")
    return lines or ["특정 귀인 글자가 약합니다. 실력과 평판이 귀인을 대체합니다."]
