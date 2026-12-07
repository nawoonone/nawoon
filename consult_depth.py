# -*- coding: utf-8 -*-
"""
상담자가 실제로 묻는 세부 질문 → 사주 맞춤 단정형 답변
연애/결혼/직장/취업/금전 — 언제·어디서·어떻게 수준
"""
from __future__ import annotations
from datetime import date
from typing import Dict, List, Optional

from saju_ml.practical_guide import env_for, YONG_ENV

# 일간 한글
STEM_KO = {
    "甲": "갑목", "乙": "을목", "丙": "병화", "丁": "정화", "戊": "무토",
    "己": "기토", "庚": "경금", "辛": "신금", "壬": "임수", "癸": "계수",
}


def _age_years(birth_year: Optional[int], years: List[int]) -> str:
    if not birth_year or not years:
        return ", ".join(str(y) for y in years[:4]) if years else "-"
    parts = []
    for y in years[:4]:
        try:
            parts.append(f"{y}년(약 {y - int(birth_year)}세)")
        except Exception:
            parts.append(str(y))
    return ", ".join(parts)


def _good_bad(ranked: List[dict]):
    good = [r for r in (ranked or []) if r.get("label") == "유리"]
    bad = [r for r in (ranked or []) if r.get("label") == "주의"]
    mid = [r for r in (ranked or []) if r.get("label") == "보통"]
    return good, bad, mid


def _season_from_months(months: List[int]) -> str:
    if not months:
        return "추천 월을 우선"
    bags = {"봄": 0, "여름": 0, "가을": 0, "겨울": 0}
    for m in months:
        if m in (2, 3, 4):
            bags["봄"] += 1
        elif m in (5, 6, 7):
            bags["여름"] += 1
        elif m in (8, 9, 10):
            bags["가을"] += 1
        else:
            bags["겨울"] += 1
    best = max(bags, key=bags.get)
    return f"{best} 비중 높음 (" + ", ".join(f"{k}{v}" for k, v in bags.items() if v) + ")"


def love_depth(
    yong: str, xi: str, ji: str, gender: str, day: str,
    ranked: List[dict], birth_year: Optional[int],
    good_months: List[int],
) -> List[str]:
    e = env_for(yong)
    good, bad, _ = _good_bad(ranked)
    gy = [r["year"] for r in good]
    by = [r["year"] for r in bad]
    g = (gender or "")
    role = "재성" if g.startswith("남") else ("관성" if g.startswith("여") else "재성·관성")
    route = {
        "목": "스터디·강의·동호회·콘텐츠 협업, 소개보다 ‘같이 배우는 자리’",
        "화": "모임·행사·직장 대외 업무·소개팅·소셜 모임",
        "토": "지인 소개·직장 안정 라인·지역 모임",
        "금": "전문 직역 모임·자격 과정·소개로 검증된 자리",
        "수": "온라인·취미 커뮤니티·조용한 카페·여행 소규모",
    }.get(yong, "지인 소개와 일상 동선")
    flow = "상승" if good and (not bad or good[0]["year"] <= (bad[0]["year"] if bad else 9999)) else (
        "주의·정체 혼재" if bad else "보통 유지"
    )
    lines = [
        "### 연애운 심화 답변",
        f"**인연 루트:** {route}. 용신 {yong} 동선에 몸을 두는 것이 우선입니다.",
        f"**전반 흐름:** 현재 세운 점수상 **{flow}**. 감정만 보지 말고 유리 해에 만남을 열고 주의 해에는 정리·관망합니다.",
        f"**만날 나이·시기:** {_age_years(birth_year, gy) if gy else '강한 유리 세가 드물어 상대 점수 높은 해를 실무 해로 사용'}.",
        f"**짝사랑·고백 타이밍:** 추천 월 {', '.join(str(m)+'월' for m in good_months[:3]) or '추천 월 참고'} · 계절은 {_season_from_months(good_months)}. 주의 해({', '.join(map(str, by[:3])) or '-'}) 고백은 갈등만 키웁니다.",
        f"**어디서:** {e['view']} / 색·분위기 {e['color']}. 너무 시끄러운 유흥보다 대화가 되는 장소.",
        f"**어떤 성격:** {e['partner_vibe']} (희신 {xi} 기질 가점, 기신 {ji} 일색 상대는 장기 마찰).",
        f"**이성 십성 기준:** {role}이 용신·희신으로 오는 세에 진도. 일간 {STEM_KO.get(day, day)} 기준.",
        f"**도화·홍염 성격(일반 통변):** 식상·비겁이 밝고 외향이면 이성 인기가 늘고, 기신 과다 해에는 감정적 소모·삼각 이슈를 경계합니다. (개별 살 단정은 명식 전체 재확인)",
        f"**자주 싸움:** 오행 충돌·속도 차이. 결론 강요는 주의 달에 하지 말고, 추천 월에 다시 이야기하세요.",
        f"**헤어진 연인:** 주의 해 재회 시도는 소모. 유리 해에 ‘조건 있는 대화’만. 같은 패턴 반복이면 붙잡지 않는 편이 맞습니다.",
        f"**새로운 인연:** 유리 해 진입 후 3~6개월 동선을 열어 두세요. {_age_years(birth_year, gy[:2]) if gy else ''}",
    ]
    return lines


def marriage_depth(
    yong: str, xi: str, ji: str, gender: str, day: str,
    ranked: List[dict], birth_year: Optional[int], good_months: List[int],
) -> List[str]:
    e = env_for(yong)
    good, bad, _ = _good_bad(ranked)
    gy = [r["year"] for r in good]
    by = [r["year"] for r in bad]
    lines = [
        "### 결혼운 심화 답변",
        f"**지금 사람과 혼인:** 상대 일·생활이 용신 {yong}·희신 {xi} 과 맞으면 진도, 기신 {ji} 일색·주의 해 충동 혼인은 비권합니다. (상대 사주가 있으면 궁합을 따로 넣으세요)",
        f"**결혼 연령·시기:** {_age_years(birth_year, gy) if gy else '유리 세 확보 후'} · 서류·예식은 만남 해와 달라도 됩니다.",
        f"**좋은 계절·월:** {_season_from_months(good_months)} · 월 {', '.join(str(m)+'월' for m in good_months[:4]) or '-'}",
        f"**피할 시기:** 주의 해 {', '.join(map(str, by[:4])) or '-'} 및 기신 {ji} 월. 이 구간에 혼인신고·고액 혼수 결정을 몰지 마세요.",
        f"**배우자복:** 용신·희신이 세운에 반복해 오는 명식은 배우자 복이 실무적으로 ‘관리 가능’합니다. 기신만 연속이면 관계 보수 비용이 큽니다.",
        f"**시부모·가족:** 토·인성 안정 해에 상견례·거주 결정을. 충·형 느낌의 주의 해에는 주거 분리·거리 조절.",
        f"**자녀 계획:** 식상·인성이 용신을 돕는 해에 임신·양육 계획을 모읍니다. 인원수는 건강·재정 현실과 같이 보세요.",
        f"**재혼:** 이혼·이별 정리 후 유리 해에 새 인연. 같은 기신 패턴 상대는 반복됩니다.",
        f"**외도·불안정 이슈:** 기신 {ji} 세·비겁 과다 해에 감정 기복이 커집니다. 규칙을 합의하고 주의 해에 독단 결정을 피하세요.",
        f"**배우자 성향:** {e['partner_vibe']}",
    ]
    return lines


def career_depth(
    yong: str, xi: str, ji: str, ranked: List[dict], birth_year: Optional[int],
    good_months: List[int],
) -> List[str]:
    e = env_for(yong)
    good, bad, _ = _good_bad(ranked)
    gy = [r["year"] for r in good]
    by = [r["year"] for r in bad]
    return [
        "### 직장운 심화 답변",
        f"**지금 직장 적합:** 하는 일이 {e['career']} 축에 가까우면 유지 가점. 완전히 반대 축이면 이직 준비를 유리 해에 맞춥니다.",
        f"**언제까지:** 주의 해({', '.join(map(str, by[:3])) or '-'})에 무리한 사표 금지. 이직·이동은 {_age_years(birth_year, gy) if gy else '상대 점수 높은 해'}.",
        f"**이직 시기:** 유리 해·월 {', '.join(str(m)+'월' for m in good_months[:3]) or '-'}. 최종 서명·입사일은 추천 일진.",
        f"**승진·출세:** 관성·인성이 용신 {yong} 을 돕는 세에 직함·권한이 열립니다. 식상 세는 실적·개인 브랜드.",
        f"**상사운:** 인성·관 기운이 살아있는 해에 평가·면담을 요청. 기신 {ji} 월에 감정 대립 회의를 피하세요.",
        f"**동료·후배:** 희신 {xi} 성향 동료와 협업 비중을 높이면 소모가 줄습니다.",
        f"**목표 일의 행복도:** {e['career']} 방향이 장기 만족도가 높습니다. 돈만 보고 기신 업종으로 가면 소진이 빠릅니다.",
        f"**조직 내 위치:** 등 뒤 안정·실적 숫자로 말하는 자리. 책상 방향 {e['dir']} 쪽 가점.",
    ]


def job_depth(
    yong: str, xi: str, ji: str, ranked: List[dict], birth_year: Optional[int],
    good_months: List[int],
) -> List[str]:
    e = env_for(yong)
    good, bad, _ = _good_bad(ranked)
    gy = [r["year"] for r in good]
    return [
        "### 취업운 심화 답변",
        f"**어울리는 직업군:** {e['career']}",
        f"**공무원 vs 민간:** 안정·규칙 성향(금·토 용신)은 공·공공 가점, 확장·표현(목·화)은 민간·성장 기업 가점. 수 용신은 연구·IT·분석 축.",
        f"**유리한 전형:** 포트폴리오·실무 과제형과 면접형 중, 식상이 살면 과제·작품, 관성이 살면 면접·조직 적합도 평가에 힘을 주세요.",
        f"**면접·합격 시기:** {_age_years(birth_year, gy) if gy else '상대 점수 높은 해'} · 월 {', '.join(str(m)+'월' for m in good_months[:4]) or '-'}",
        f"**지원 전략:** 유리 월에 지원·필기·면접을 몰고, 주의 해에는 자격·스펙 보강만.",
        f"**시험·공채:** 인성·관이 오는 세에 합격운이 붙기 쉽습니다. 원서 마감·면접일을 추천 일진에 맞추세요.",
        f"**피할 것:** 기신 {ji} 이 강한 달에 충동 사표 후 공백. 이직·취업 공백이 길면 유리 해 진입 전 단기 프로젝트로 공백을 메우세요.",
    ]


def wealth_depth(
    yong: str, xi: str, ji: str, ranked: List[dict], birth_year: Optional[int],
    good_months: List[int],
) -> List[str]:
    e = env_for(yong)
    good, bad, _ = _good_bad(ranked)
    gy = [r["year"] for r in good]
    by = [r["year"] for r in bad]
    return [
        "### 금전운 심화 답변",
        f"**재물 수준(실무):** 용신 {yong} 이 세운에 반복되면 상위 구간 진입이 가능하고, 기신 {ji} 연속이면 ‘벌어도 새는’ 구조가 됩니다. 절대 금액이 아니라 **새지 않게 모이는 구조**가 점수입니다.",
        f"**돈 루트:** {e['invest']} / 일 축 {e['career']}. 직장·사업·부업 중 식상생재가 되는 쪽을 메인으로.",
        f"**가장 큰 돈이 모이는 시기:** {_age_years(birth_year, gy) if gy else '유리 세 확보 후'} · 대운이 재·관을 용신으로 도우는 10년 구간.",
        f"**주식·투자 타이밍:** 유리 해·월({', '.join(str(m)+'월' for m in good_months[:3]) or '-'})에 분할 집행. 주의 해({', '.join(map(str, by[:3])) or '-'})에는 신규 레버리지 금지·비중 축소.",
        f"**보유 자산 매도:** 주의 해 공포 매도보다, 추천 월에 목표 수익률·손절 규칙을 실행. 기신 세에 ‘몰빵 추가 매수’ 금지.",
        f"**큰 지출:** 결혼·이사·사업 확장은 유리 해에 묶고, 주의 해에는 필수 지출만.",
        f"**사업 확장:** 용신 세에 확장, 기신 세에 점포·인력 축소·현금 비중. 성공 확률 숫자 단정 대신 **확장 가능/보류**로 결정하세요.",
        f"**사기·보증:** 지인 투자·보증은 기신 {ji} 해에 특히 금지. 서류·등기 없는 수익 약속 거절.",
        f"**대운 트이는 시점:** 현재 이후 유리 해 {', '.join(map(str, gy[:3])) or '-'} 를 기회 확대로 보고 준비를 그 전에 끝냅니다.",
    ]




def common_depth(
    yong: str, xi: str, ji: str, day: str, gender: str,
    ranked: List[dict], birth_year: Optional[int],
    dayun: Optional[List[dict]] = None,
) -> List[str]:
    """공통 질문: 대운 시기, 흉한 시기, 타고난 분야, 일주 특징, 신살 성격."""
    e = env_for(yong)
    good, bad, mid = _good_bad(ranked)
    gy = [r["year"] for r in good]
    by = [r["year"] for r in bad]
    # 대운 구간
    du_lines = []
    if dayun:
        for d in dayun[:6]:
            if not isinstance(d, dict):
                continue
            gz = d.get("ganzhi") or ""
            a0, a1 = d.get("start_age"), d.get("end_age")
            y0 = d.get("start_year")
            du_lines.append(f"{gz} {a0}~{a1}세" + (f"({y0}~)" if y0 else ""))
    lines = [
        "### 공통 · 사주 구조 심화",
        f"**일주:** {STEM_KO.get(day, day)} — 성격·관계·일의 기본 톤이 여기서 나옵니다. 용신 {yong} 을 살리는 선택이 곧 ‘내 길’입니다.",
        f"**타고난 분야:** {e['career']} 축. 오행상 용신 {yong}·희신 {xi} 이 쓰이는 일에서 성과와 만족이 동시에 나기 쉽습니다.",
        f"**대운이 열리는 시기:** " + (", ".join(du_lines) if du_lines else "결과 탭 대운표를 기준으로 현재 구간·다음 구간을 확인하세요.") ,
        f"**세운상 기회 해:** {_age_years(birth_year, gy) if gy else '상대 점수 높은 해'} — 직업 전환·인연·계약에 사용.",
        f"**가장 조심할 시기:** 주의 해 {', '.join(map(str, by[:4])) or '-'} (기신 {ji} 과부하). 이 구간에는 확장 대신 정리·수비·건강검진.",
        f"**신살·이슈 성격(일반 통변):** 식상·비겁이 밝으면 이성·표현 이슈(도화 성향), 관살이 거칠면 충돌·압박, 재가 흔들리면 지출·보증 이슈. 개별 살 이름은 명식 전체로 재확인하며, 행동 원칙은 ‘주의 해에 큰 결정 금지’입니다.",
        f"**행동 지침:** 유리 해에는 공개·계약·만남, 주의 해에는 공부·저축·관계 정리. 색·방향 포인트 {e['color']} / {e['dir']}.",
        f"**긍정 메시지:** 용신 {yong} 이 세운에 반복되는 해에는 분명히 판이 열립니다. 준비는 그 전에 끝내세요.",
    ]
    return lines


def health_depth(
    yong: str, xi: str, ji: str, ranked: List[dict], good_months: List[int],
    strength: str = "",
) -> List[str]:
    """건강 심화 — 상징 해석만, 진단·치료 대체 금지."""
    e = env_for(yong)
    je = env_for(ji) if ji else None
    good, bad, _ = _good_bad(ranked)
    by = [r["year"] for r in bad]
    gy = [r["year"] for r in good]
    # 오행 장부 표
    organ = {
        "목": "간·담·눈·힘줄·신경 긴장 상징",
        "화": "심장·혈관·수면·열감·조급함 상징",
        "토": "비위·소화·식욕·체중·당류 상징",
        "금": "폐·대장·피부·호흡·건조 상징",
        "수": "신장·방광·뼈·귀·보온·부종 상징",
    }
    over = {
        "목": "긴장·분노·눈 피로·과로",
        "화": "열감·불면·카페인·혈압 관리",
        "토": "과식·정체·소화 부담",
        "금": "건조·호흡기·피부 예민",
        "수": "냉감·부종·과로 후 기력 저하",
    }
    lack = {
        "목": "무기력·눈 건조·근육 긴장",
        "화": "의욕 저하·순환 둔함",
        "토": "소화 약함·피로·식욕 변동",
        "금": "호흡 얕음·피부 건조·변비 경향",
        "수": "허리·기력·수분 부족 상징",
    }
    life = {
        "목": "스트레칭·수면·눈 휴식",
        "화": "규칙 수면·과음/카페인 조절",
        "토": "정해진 식사·과식 금지",
        "금": "환기·수분·금연",
        "수": "보온·수분 균형·무리한 다이어트 금지",
    }
    lines = [
        "### 건강운 심화 (전통 상징 · 의학적 진단 아님)",
        "사주는 질병을 진단·치료하는 도구가 아닙니다. 오행·일간 강약·조후·십성·세운 충합을 **몸의 경향과 생활 리듬**을 돌아보는 상징으로만 씁니다. **증상이 있으면 병원 진료가 우선**입니다.",
        f"**용신 {yong} 상징 부위:** {organ.get(yong, '')} / 생활 체크: {life.get(yong, '')}",
        f"**기신 {ji or '-'} 과부하 시:** {over.get(ji, '과로·컨디션 변동') if ji else '주의 해의 과로·수면 부족'}",
        f"**일간 강약 참고:** " + (
            "신강 상징이면 과로·열·소모 관리, 신약 상징이면 기력·회복·수면 확보가 핵심입니다."
            if strength else
            "신강이면 과로·열·소모, 신약이면 기력·면역·회복 쪽을 먼저 챙기세요."
        ),
        f"**조후 참고:** 사주·계절이 뜨거우면 열·수면·수분, 차가우면 보온·소화·활동량을 점검합니다.",
        f"**조심 시기:** 주의 해 {', '.join(map(str, by[:4])) or '-'} — ‘큰 병이 온다’가 아니라 **과로·사고·컨디션 변동 주의** 구간입니다. 큰 시술·과로 일정을 이 구간에 몰지 마세요.",
        f"**회복·검진 배치:** 유리 해 {', '.join(map(str, gy[:3])) or '-'} · 추천 월 {', '.join(str(m)+'월' for m in (good_months or [])[:4]) or '-'} 에 검진·재활 루틴을 넣으세요. **길일보다 병원 일정·증상이 우선**입니다.",
        f"**오행 대응:** 과다 시({over.get(yong, '')}), 부족 시({lack.get(yong, '')}). ‘목이 약하니 간병’ 같은 단정은 하지 않습니다. 간수치·혈압·혈당·신장은 **검사**로 확인하세요.",
        f"**십성 생활 포인트:** 비겁 과다→경쟁·과로 줄이기 / 식상 과다→번아웃·수면 / 재성 과다→성과 압박·식사 / 관성 과다→긴장·불안 루틴 / 인성 과다→생각 과다·가벼운 운동.",
        f"**정신·수면:** 불면·불안·번아웃이 이어지면 사주 해석으로 대체하지 말고 **수면 위생 + 필요 시 전문 상담**을 병행하세요.",
        f"**음식·운동:** {e['food']} · {life.get(yong, '')}. 전통 색·맛 상징은 참고만 하고, 질환이 있으면 의사·영양사 지시를 따릅니다.",
        f"**수술·택일:** 수술·시술 일정은 **의료진 판단이 최우선**입니다. 사주 길일로 미루지 마세요.",
        f"**여성·임신:** 임신·출산 일정은 산부인과 상담이 우선이며, 사주로 임신·성별·수술일을 단정하지 않습니다.",
        "조건부 총평: 회복 흐름은 생활 리듬(수면·식사·과로)에 달려 있습니다. **‘큰병 없음’ 단정은 하지 않습니다.**",
    ]
    if je:
        lines.append(f"기신 **{ji}** 연관 상징({je['body']})은 특히 과부하를 피하세요.")
    return lines



def build_depth_section(
    topic: str,
    question: str,
    yong: str,
    xi: str,
    ji: str,
    gender: str,
    day: str,
    ranked: List[dict],
    birth_year: Optional[int],
    good_months: Optional[List[int]] = None,
    dayun: Optional[List[dict]] = None,
) -> List[str]:
    """토픽별 심화 Q&A 블록 전체 — 공통·직업·연애·금전·건강."""
    good_months = good_months or []
    q = question or ""
    lines: List[str] = []

    # 공통 구조 질문 (대운·일주·흉한 시기 등) — 대부분의 상담에서 기반
    want_common = topic in ("general", "partner") or any(
        k in q for k in ("대운", "일주", "신살", "도화", "타고난", "운 안 좋", "구조", "사주 특징")
    )
    if want_common or topic == "general":
        lines += common_depth(yong, xi, ji, day, gender, ranked, birth_year, dayun)
        lines.append("")

    if topic in ("marriage",) or any(k in q for k in ("연애", "고백", "짝사랑", "도화", "헤어진", "인연", "이상형", "연상", "연하")):
        lines += love_depth(yong, xi, ji, gender, day, ranked, birth_year, good_months)
        lines.append("")
    if topic == "marriage" or any(k in q for k in ("결혼", "혼인", "시부모", "재혼", "외도")):
        lines += marriage_depth(yong, xi, ji, gender, day, ranked, birth_year, good_months)
        lines.append("")
    if topic == "career" or any(k in q for k in ("이직", "승진", "직장", "상사", "출세", "직무", "커리어", "동료")):
        lines += career_depth(yong, xi, ji, ranked, birth_year, good_months)
        lines.append("")
    if any(k in q for k in ("취업", "면접", "공채", "공무원", "합격", "시험")):
        lines += job_depth(yong, xi, ji, ranked, birth_year, good_months)
        lines.append("")
    if topic == "wealth" or any(k in q for k in ("재물", "돈", "투자", "주식", "지출", "사업 확장", "집 사", "재물운")):
        lines += wealth_depth(yong, xi, ji, ranked, birth_year, good_months)
        lines.append("")
    if topic == "health" or any(k in q for k in ("건강", "체질", "병", "검진", "수면", "피로", "음식", "운동")):
        lines += health_depth(yong, xi, ji, ranked, good_months, strength="")
        lines.append("")
    if topic == "estate":
        lines += wealth_depth(yong, xi, ji, ranked, birth_year, good_months)
        lines.append("")

    if not lines:
        lines += common_depth(yong, xi, ji, day, gender, ranked, birth_year, dayun)
        if topic == "partner":
            lines += love_depth(yong, xi, ji, gender, day, ranked, birth_year, good_months)
        elif topic == "move":
            lines += common_depth(yong, xi, ji, day, gender, ranked, birth_year, dayun)

    return lines
