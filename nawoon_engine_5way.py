# -*- coding: utf-8 -*-
"""나운명리 5대 통합 해석 엔진.

기존 app.py 만세력(사주 계산·십성·격국·조후·용신·합충·신살·물상·점성) 로직을
그대로 활용해 5개 체계의 개별 해석과 체계 간 교차 점수화(종합 통합 해석)를 만든다.

- 고전 명리(격국·오행 생극·십성·신살)
- 현대 심리(성격·대인관계·커리어·스트레스·실천 전략)
- 점성학(태양 별자리·4원소·현재 하늘·2027 흐름)
- 수리학(인생수·생일수·2027 개인년)
- 물상(일간/월지 이미지·보완 공간/색/습관)
- 종합 통합(5대 체계 교차 점수화 → 공통 강점 TOP2·주의 신호·2027 핵심 전략·오늘 한 가지·공유 문구)

외부 패키지 없이 표준 라이브러리만 사용하며, 사주 계산은 app.py의 함수를 G로 받아 호출한다.
"""
from __future__ import annotations

import math
from datetime import date

try:  # 나운명리 정통 고전 심층 풀이(1차) — Drive 고전 17편 + 오행의 특징-목 원고
    import nawoon_classic_v2 as _cv2
except Exception:  # pragma: no cover
    _cv2 = None

try:  # 나운명리 엔진 v3 — 물상론(60갑자) · 신살 47종 · 4주 십이운성 · 개운/비방/풍수 처방전
    import nawoon_v3 as _v3
except Exception:  # pragma: no cover
    _v3 = None

THEMES = ["재물", "일·커리어", "관계·연애", "건강·활력", "학습·성장"]
SYSTEM_ORDER = ["classic", "modern", "astro", "numero", "mulsang"]
SYSTEM_META = {
    "classic": ("📜", "고전 명리", "격국·오행 생극·십성·신살 중심 정통 해석"),
    "modern": ("🧭", "현대 심리", "성격·대인관계·커리어·스트레스·실천 전략"),
    "astro": ("✨", "점성학", "태양 별자리·4원소·지금 하늘·올해의 에너지"),
    "numero": ("🔢", "수리학", "인생수 1~9·마스터 넘버 11/22/33·2027 개인년"),
    "mulsang": ("🌿", "물상(物象)", "일간/일주의 자연 이미지·강점·보완 공간/색/습관"),
}

# ==========================================================
# 정적 해석 표
# ==========================================================
STEM_PSY = {
    "甲": {
        "nick": "큰 나무",
        "trait": "곧게 뻗는 큰 나무처럼 목표가 생기면 앞장서는 개척자형입니다. 성장하고 성취할 때 에너지가 가장 크게 오릅니다.",
        "strength": "리더십·추진력·책임감이 강해 사람들이 기댈 기둥이 됩니다.",
        "shadow": "고집과 자존심이 세서 꺾이기 어려워하고, 남에게 기대는 일이 어색합니다.",
        "relation": "먼저 주도권을 잡는 편입니다. 상대의 속도를 존중하고 한 번 더 물어보면 신뢰가 깊어집니다.",
        "career": "기획·교육·창업·관리처럼 길을 열고 사람을 이끄는 자리가 맞습니다.",
        "stress": "통제권을 잃었다고 느낄 때 크게 흔들립니다. 큰 숲을 거닐며 몸을 쓰면 회복이 빠릅니다.",
        "practice": ["주 1회 가까운 사람에게 부탁 한 번 하기", "큰 결정 전 '최악의 경우'를 종이에 적기", "아침 햇빛 아래 10분 걷기"],
    },
    "乙": {
        "nick": "푸른 덩굴",
        "trait": "바람에 실처럼 휘어도 끊기지 않는 덩굴처럼 유연하고 섬세한 적응형입니다.",
        "strength": "공감력·감각·끈기가 좋아 좁은 틈에서도 길을 찾습니다.",
        "shadow": "눈치를 보며 속을 삭이다 관계에서 지치고, 결정을 미루기 쉽습니다.",
        "relation": "상대의 기분을 잘 읽지만 자기 필요는 늦게 말합니다. 한 번씩 솔직하게 표현해 주세요.",
        "career": "기획·상담·디자인·글·돌봄처럼 사람과 감각을 잇는 일이 잘 맞습니다.",
        "stress": "관계의 온도가 떨어지면 마음이 먼저 시듭니다. 식물을 돌보거나 손으로 창작하면 회복됩니다.",
        "practice": ["하루 한 번 거절을 말로 연습하기", "손으로 만드는 취미 20분", "결정은 24시간 안에 작게 내리기"],
    },
    "丙": {
        "nick": "한낮의 태양",
        "trait": "한낮의 태양처럼 밝고 솔직한 표현형입니다. 숨기지 못하고 드러내며 에너지를 나눕니다.",
        "strength": "열정·사교성·보여 주는 힘이 커서 사람을 웃게 하고 무대에서 빛납니다.",
        "shadow": "기분 기복이 크고, 지치면 급격히 꺼집니다. 말이 앞서 실수하기도 합니다.",
        "relation": "주변이 사람으로 채워져야 에너지가 오릅니다. 가끔은 조용한 1:1 시간도 필요합니다.",
        "career": "방송·영업·강연·마케팅·미디어처럼 드러나는 자리가 맞습니다.",
        "stress": "에너지를 감추거나 무시당할 때 상처받습니다. 땀나는 운동과 충분한 수면으로 충전하세요.",
        "practice": ["하루 10분 조용히 혼자 있는 시간", "말하기 전 3초 멈추기", "취침 1시간 전 화면 끄기"],
    },
    "丁": {
        "nick": "촛불·등불",
        "trait": "어둠을 밝히는 촛불처럼 따뜻하고 섬세한 통찰형입니다. 겉은 온화하지만 속은 열정적입니다.",
        "strength": "공감·직관·집중력이 좋아 가까운 사람을 깊이 돌봅니다.",
        "shadow": "생각이 많아 밤에 뒤척이고, 걱정을 안으로 쌓기 쉽습니다.",
        "relation": "좁고 깊은 관계를 선호합니다. 서운함을 말로 표현하면 관계가 훨씬 편안해집니다.",
        "career": "상담·연구·교육·콘텐츠·전문기술처럼 섬세한 손길과 통찰이 필요한 일이 맞습니다.",
        "stress": "수면이 부족하면 회복이 더디고 예민해집니다. 따뜻한 조명과 차 한 잔으로 리듬을 되찾으세요.",
        "practice": ["자기 전 걱정 3줄 적고 접어 두기", "따뜻한 물로 목욕·찜질 10분", "하루 한 번 밝은 소리로 감사 인사"],
    },
    "戊": {
        "nick": "큰 산",
        "trait": "큰 산처럼 묵묵히 버티는 안정형입니다. 말보다 행동으로 신뢰를 쌓습니다.",
        "strength": "포용력·책임감·지구력이 좋아 위기 때 중심을 지킵니다.",
        "shadow": "변화를 싫어해 때를 놓치기 쉽고, 속마음을 잘 드러내지 않습니다.",
        "relation": "말없이 챙겨 주지만 표현이 적어 오해받기 쉽습니다. 말로 한 번 더 확인하세요.",
        "career": "부동산·관리·행정·중재·건설처럼 기반을 다지는 일이 잘 맞습니다.",
        "stress": "책임을 떠안고 꿈쩍 않다가 한꺼번에 지칩니다. 가벼운 산책과 규칙적인 식사로 균형을 잡으세요.",
        "practice": ["주 1회 새로운 길로 걷기", "결정할 때 선택지 3가지 적어보기", "고마움을 말로 표현하기"],
    },
    "己": {
        "nick": "기름진 밭흙",
        "trait": "텃밭을 가꾸는 흙처럼 성실하고 세심한 실무형입니다. 곁을 조용히 돌봅니다.",
        "strength": "현실감각·인내·꼼꼼함으로 맡은 일을 끝까지 해냅니다.",
        "shadow": "남의 일을 떠안고 스스로를 뒤로 미루기 쉽습니다.",
        "relation": "돌봄이 자연스러워 많은 사람이 기대는데, 정작 자기 마음은 챙기지 못합니다.",
        "career": "회계·실무·돌봄·교육·요리처럼 생활의 기반을 다지는 일이 맞습니다.",
        "stress": "과로를 알아차리지 못하고 계속 달리다가 문이 닫힙니다. 혼자 있는 휴식 시간을 일정에 넣으세요.",
        "practice": ["도와주기 전 '내 몫' 먼저 확인", "하루 15분 아무것도 안 하기", "작은 성취도 스스로 칭찬하기"],
    },
    "庚": {
        "nick": "벼린 보검",
        "trait": "불에 담금질한 쇠처럼 결단이 빠른 실행형입니다. 옳고 그름이 분명합니다.",
        "strength": "실행력·의리·결단력으로 어려운 일도 밀어붙입니다.",
        "shadow": "직설적이어서 상처를 주거나, 한번 결심하면 융통성이 부족할 수 있습니다.",
        "relation": "믿고 맡기면 끝까지 갑니다. 표현을 부드럽게 다듬으면 신뢰가 더 두터워집니다.",
        "career": "기술·의료·현장·금융·법률처럼 정확함과 결단이 중요한 일이 맞습니다.",
        "stress": "일이 막히거나 불공정할 때 화가 먼저 오릅니다. 몸을 세게 움직이거나 공간을 정리하면 풀립니다.",
        "practice": ["대답 전 한 박자 쉬기", "미뤄 둔 일 하나 끝내기", "주 2회 근력·유산소 운동"],
    },
    "辛": {
        "nick": "다듬은 보석",
        "trait": "깎고 다듬은 보석처럼 정밀하고 품위를 중시하는 완성형입니다.",
        "strength": "미적 감각·정밀함·전문성으로 작은 결점까지 알아봅니다.",
        "shadow": "완벽을 바라다 스스로를 지치게 하고, 서운함을 잘 표현하지 못합니다.",
        "relation": "예의와 깔끔함을 중시합니다. '충분히 잘했어요'라고 스스로에게 말해 주세요.",
        "career": "디자인·회계·전문직·뷰티·정밀기술처럼 완성도를 다루는 일이 맞습니다.",
        "stress": "주변 환경이 어수선하면 마음까지 지칩니다. 물건과 공간을 정리하면 회복이 빠릅니다.",
        "practice": ["책상 주변 5분 정리", "완벽 대신 '80% 완성' 목표", "따뜻한 색 소품을 곁에 두기"],
    },
    "壬": {
        "nick": "큰 강과 바다",
        "trait": "큰 강과 바다처럼 넓게 흐르는 지혜형입니다. 판을 읽고 움직입니다.",
        "strength": "포용력·기획력·적응력으로 큰 흐름을 놓치지 않습니다.",
        "shadow": "생각이 넓어 오히려 흩어지기 쉽고, 감정의 깊이를 잘 드러내지 않습니다.",
        "relation": "누구와도 잘 어울리지만 속을 다 보이지는 않습니다. 한 사람에게 진심을 길게 보여 주세요.",
        "career": "무역·유통·기획·여행·콘텐츠처럼 판을 넓히는 일이 맞습니다.",
        "stress": "틀에 갇히면 답답해 먼 곳을 찾습니다. 물가 산책과 충분한 수분이 회복제입니다.",
        "practice": ["큰 일은 3단계로 쪼개기", "물을 자주 마시고 물가 걷기", "한 사람에게 마음 표현하기"],
    },
    "癸": {
        "nick": "이슬과 샘물",
        "trait": "이슬과 샘물처럼 부드럽게 스며들어 먼저 알아차리는 직관형입니다.",
        "strength": "직관·적응력·섬세한 지혜로 사람의 마음을 잘 읽습니다.",
        "shadow": "감정을 많이 흡수해 남의 기분에 흔들리고, 생각이 꼬리를 뭅니다.",
        "relation": "상대가 편안함을 느끼게 하지만 경계가 무너지면 지칩니다. 혼자만의 조용한 시간을 지켜 주세요.",
        "career": "연구·상담·기획·데이터·교육처럼 섬세한 통찰을 쓰는 일이 맞습니다.",
        "stress": "소음과 자극이 많으면 금세 고갈됩니다. 조용한 음악과 따뜻한 차로 리듬을 되찾으세요.",
        "practice": ["자기 전 1분 정적 명상", "남의 기분과 내 기분 구분해 적기", "따뜻한 색·조명을 곁에 두기"],
    },
}

GROUP_PSY = {
    "비겁": {
        "trait": "주체성과 독립심, 경쟁심이 강점으로 드러납니다.",
        "relation": "친구·동료와 어깨를 나란히 할 때 힘이 나지만, 비교가 시작되면 마음이 급해집니다.",
        "career": "팀을 이끌거나 전문가로 독립하는 방식이 어울립니다.",
        "stress": "남과 비교하거나 혼자 고립됐다고 느낄 때 소모가 큽니다.",
        "caution": "비교와 충동적인 경쟁은 피하고 내 속도를 지키세요.",
    },
    "식상": {
        "trait": "표현력과 창의성, 만들어 내는 힘이 드러납니다.",
        "relation": "말과 재능으로 사람을 끌어당깁니다. 표현이 넘치면 약속이 늘어 피곤해질 수 있습니다.",
        "career": "기술·콘텐츠·판매·강의처럼 내 표현을 밖으로 꺼내는 일이 맞습니다.",
        "stress": "과한 약속과 말실수, 체력 소모가 스트레스의 원인이 됩니다.",
        "caution": "말이 앞서기 쉬우니 약속은 한 번 더 확인하고, 표현은 셋으로 줄여 말하세요.",
    },
    "재성": {
        "trait": "현실감각과 결과 중심의 관리 능력이 드러납니다.",
        "relation": "책임과 현실적인 배려로 관계를 챙기지만, 바쁘면 마음 챙김을 잊기 쉽습니다.",
        "career": "영업·경영·투자·회계처럼 숫자와 성과를 다루는 일이 맞습니다.",
        "stress": "지출과 성과 압박이 겹칠 때 조급해집니다.",
        "caution": "큰 지출·투자는 하루 미루고, 문서와 숫자를 확인한 뒤 움직이세요.",
    },
    "관성": {
        "trait": "책임감과 규범의식, 조직 적응력이 드러납니다.",
        "relation": "예의와 신뢰로 관계를 쌓지만, 짊어지는 것이 많아지면 말수가 줄어듭니다.",
        "career": "관리·공직·전문 직함처럼 책임이 따르는 자리가 맞습니다.",
        "stress": "압박감과 완벽한 책임을 혼자 감당하려 할 때 지칩니다.",
        "caution": "맡을 일은 고르고, 거절할 일은 일찍 거절하세요.",
    },
    "인성": {
        "trait": "학습과 보호, 내실을 다지는 힘이 드러납니다.",
        "relation": "배려가 깊고 오래 믿는 편입니다. 다만 속으로만 생각하다 기대가 어긋나면 서운해집니다.",
        "career": "교육·연구·문서·기획처럼 배움과 정리를 쓰는 일이 맞습니다.",
        "stress": "생각이 많아져 결정을 미루고, 밤늦게까지 머리가 멈추지 않습니다.",
        "caution": "준비만 길어지지 않게 기한을 정하고, 생각을 한 줄 결론으로 좁혀 보세요.",
    },
}

ZODIAC_DESC = {
    "양자리": ("먼저 달려가는 개척자", "추진력과 용기로 분위기를 바꾸는 힘", "성급한 결정과 승부욕 조절", "직진형 연애, 솔직함이 무기", "새 프로젝트·영업·현장 개척"),
    "황소자리": ("느리지만 흔들리지 않는 대지", "꾸준함과 감각으로 신뢰를 쌓는 힘", "변화를 미루고 고집 부리기", "오래 가는 안정형, 표현은 아껴요", "재물 관리·요식·디자인·부동산"),
    "쌍둥이자리": ("호기심으로 세상을 잇는 소통가", "말과 정보로 사람을 잇는 재치", "산만함과 말이 많아지는 습관", "대화가 통하는 친구형 연애", "미디어·교육·영업·콘텐츠"),
    "게자리": ("품고 돌보는 달의 사람", "공감과 기억력으로 곁을 지키는 힘", "감정 기복과 상처 되새기기", "가정적 헌신형, 보호 본능 강함", "돌봄·요식·부동산·상담"),
    "사자자리": ("무대 위에서 빛나는 태양", "자신감과 표현력으로 사람을 이끄는 힘", "체면과 과한 자존심", "화려하고 헌신적인 연애", "리더십·방송·마케팅·교육"),
    "처녀자리": ("디테일을 완성하는 장인", "분석과 정리로 일을 완성하는 힘", "완벽주의와 과한 걱정", "실용적이고 챙겨 주는 연애", "회계·의료·편집·기획"),
    "천칭자리": ("균형과 미감을 아는 중재자", "공정함과 세련된 감각으로 관계를 다스림", "우유부단과 갈등 회피", "품위 있고 대등한 연애", "디자인·법무·영업·중재"),
    "전갈자리": ("깊게 파고드는 집중의 사람", "통찰과 결단으로 핵심을 꿰뚫는 힘", "의심과 감정의 몰입", "한 사람에게 깊이 몰입", "연구·금융·의료·전문직"),
    "사수자리": ("더 먼 곳을 향해 달리는 자유인", "낙천성과 확장으로 길을 여는 힘", "약속과 마무리가 느슨해짐", "친구처럼 편한 동행형 연애", "유통·교육·여행·미디어"),
    "염소자리": ("산을 차근차근 오르는 현실가", "책임감과 지구력으로 성취하는 힘", "혼자 짊어지고 감정을 숨김", "신뢰 쌓고 오래가는 연애", "경영·행정·부동산·전문직"),
    "물병자리": ("틀을 새로 그리는 발명가", "독창성과 공평함으로 판을 바꾸는 힘", "거리감과 고집스러운 자유", "지적 대화가 통하는 연인", "IT·연구·사회활동·기업가"),
    "물고기자리": ("경계를 부드럽게 넘는 감성가", "상상력과 공감으로 위로하는 힘", "경계가 무너져 지치기 쉬움", "로맨틱하고 헌신적인 연애", "예술·상담·치유·콘텐츠"),
}
_ZODIAC_ELEM_COLOR = {"불": "#ff9a7a", "흙": "#e6c17a", "공기": "#a9d6ff", "물": "#7fb3ff"}
ZODIAC_THEME_BONUS = {
    "불": {"재물": 2, "일·커리어": 10, "관계·연애": 5, "건강·활력": 6, "학습·성장": 2},
    "흙": {"재물": 10, "일·커리어": 4, "관계·연애": 2, "건강·활력": 6, "학습·성장": 4},
    "공기": {"재물": 2, "일·커리어": 4, "관계·연애": 10, "건강·활력": 0, "학습·성장": 12},
    "물": {"재물": 2, "일·커리어": 2, "관계·연애": 10, "건강·활력": 4, "학습·성장": 8},
}
ZODIAC_ELEM_THEME = {"불": "일·커리어", "흙": "재물", "공기": "학습·성장", "물": "관계·연애"}

LIFE_PATH = {
    1: {"title": "인생수 1 · 시작과 주도", "core": "스스로 길을 여는 개척자의 수입니다. 결정이 빠르고 앞장섭니다.",
        "strength": "추진력과 결단력으로 판을 여는 힘", "caution": "혼자 다 하려다 지치고, 남의 속도를 기다리기 어려워요.",
        "themes": {"재물": 74, "일·커리어": 92, "관계·연애": 64, "건강·활력": 78, "학습·성장": 72}},
    2: {"title": "인생수 2 · 협력과 배려", "core": "사람 사이를 잇는 조화의 수입니다. 공감과 중재가 강점입니다.",
        "strength": "공감과 중재로 신뢰를 얻는 힘", "caution": "눈치를 보다 자기 의견을 미루기 쉬워요.",
        "themes": {"재물": 66, "일·커리어": 72, "관계·연애": 92, "건강·활력": 70, "학습·성장": 76}},
    3: {"title": "인생수 3 · 표현과 창의", "core": "표현으로 세상을 즐겁게 하는 수입니다. 말과 창작에 재능이 있습니다.",
        "strength": "표현력과 유머로 분위기를 살리는 힘", "caution": "즐거움을 쫓다 집중이 흩어지고 마무리가 늦어질 수 있어요.",
        "themes": {"재물": 70, "일·커리어": 78, "관계·연애": 86, "건강·활력": 68, "학습·성장": 82}},
    4: {"title": "인생수 4 · 안정과 기초", "core": "기초를 쌓아 믿음을 만드는 성실한 수입니다.",
        "strength": "꼼꼼함과 지구력으로 시스템을 만드는 힘", "caution": "융통성 없이 버티다 변화의 때를 놓치기 쉬워요.",
        "themes": {"재물": 86, "일·커리어": 76, "관계·연애": 64, "건강·활력": 78, "학습·성장": 76}},
    5: {"title": "인생수 5 · 변화와 자유", "core": "새것을 즐기고 변화에 적응하는 자유의 수입니다.",
        "strength": "적응력과 도전 정신으로 기회를 잡는 힘", "caution": "벌여 놓은 일이 많아지고 지출이 새기 쉬워요.",
        "themes": {"재물": 72, "일·커리어": 84, "관계·연애": 82, "건강·활력": 70, "학습·성장": 78}},
    6: {"title": "인생수 6 · 사랑과 책임", "core": "곁을 챙기고 책임을 다하는 사랑의 수입니다.",
        "strength": "돌봄과 책임으로 사람을 안정시키는 힘", "caution": "남의 몫까지 떠안아 내 삶이 뒤로 밀리기 쉬워요.",
        "themes": {"재물": 76, "일·커리어": 72, "관계·연애": 92, "건강·활력": 72, "학습·성장": 68}},
    7: {"title": "인생수 7 · 탐구와 지혜", "core": "깊이 파고들어 진리를 찾는 탐구의 수입니다.",
        "strength": "분석과 통찰로 본질을 꿰뚫는 힘", "caution": "생각이 길어지고 혼자 고립되기 쉬워요.",
        "themes": {"재물": 64, "일·커리어": 74, "관계·연애": 68, "건강·활력": 66, "학습·성장": 94}},
    8: {"title": "인생수 8 · 성취와 풍요", "core": "노력으로 결실을 거두는 성취의 수입니다.",
        "strength": "현실 감각과 추진력으로 성과를 만드는 힘", "caution": "성과에 몰입해 관계와 건강을 뒷전으로 두기 쉬워요.",
        "themes": {"재물": 94, "일·커리어": 86, "관계·연애": 64, "건강·활력": 72, "학습·성장": 68}},
    9: {"title": "인생수 9 · 완성과 포용", "core": "큰 그림을 보고 넓게 품는 완성의 수입니다.",
        "strength": "포용력과 매듭짓는 힘으로 사람을 편하게 하는 재능", "caution": "다 챙기다 비워 내지 못해 지치기 쉬워요.",
        "themes": {"재물": 68, "일·커리어": 74, "관계·연애": 84, "건강·활력": 70, "학습·성장": 80}},
    11: {"title": "인생수 11 · 직관과 영감 (마스터 넘버)", "core": "마스터 수. 영감과 직관이 비상하게 강합니다.",
         "strength": "남다른 영감으로 사람을 이끄는 힘", "caution": "예민함이 커져 생각이 앞서고 몸이 뒤따르지 못할 수 있어요.",
         "themes": {"재물": 62, "일·커리어": 76, "관계·연애": 84, "건강·활력": 68, "학습·성장": 92}},
    22: {"title": "인생수 22 · 건설과 비전 (마스터 넘버)", "core": "마스터 수. 큰 꿈을 현실로 세우는 힘이 있습니다.",
         "strength": "큰 틀을 설계하고 현실로 옮기는 힘", "caution": "큰 부담을 혼자 지려다 지치기 쉬워요.",
         "themes": {"재물": 88, "일·커리어": 90, "관계·연애": 66, "건강·활력": 70, "학습·성장": 76}},
    33: {"title": "인생수 33 · 치유와 사랑 (마스터 넘버)", "core": "마스터 수. 가르치고 치유하는 힘이 있습니다.",
         "strength": "돌봄과 가르침으로 사람을 일으키는 힘", "caution": "모두를 돌보다 정작 내 마음은 돌보지 못하기 쉬워요.",
         "themes": {"재물": 64, "일·커리어": 74, "관계·연애": 94, "건강·활력": 70, "학습·성장": 84}},
}

PERSONAL_YEAR_2027 = {
    1: ("새 씨앗을 심는 해", "새로운 시작과 주도", {"일·커리어": 6, "관계·연애": 2}, "큰 목표 하나를 정해 첫 단추를 끼우세요."),
    2: ("관계를 다지는 해", "협력과 배려", {"관계·연애": 6, "학습·성장": 2}, "혼자보다 파트너·동료와 손을 잡으세요."),
    3: ("표현이 열리는 해", "표현과 확장", {"관계·연애": 4, "일·커리어": 4}, "미뤄 둔 연락·제안·글을 밖으로 꺼내세요."),
    4: ("기초를 다지는 해", "안정과 기초", {"재물": 5, "건강·활력": 4}, "건강·재정의 기본기를 차분히 점검하세요."),
    5: ("변화와 이동이 많은 해", "변화와 자유", {"일·커리어": 5, "관계·연애": 2}, "작은 변화부터 시도하되 큰 결정은 한 박자 쉬세요."),
    6: ("가족과 책임이 커지는 해", "사랑과 책임", {"관계·연애": 6, "재물": 2}, "곁을 챙기되 내 몫도 함께 챙기세요."),
    7: ("배움과 성찰의 해", "탐구와 지혜", {"학습·성장": 6, "건강·활력": 2}, "자격·공부·기록으로 안을 채우세요."),
    8: ("결실과 성취의 해", "성취와 풍요", {"재물": 8, "일·커리어": 4}, "미뤄 둔 계약·정산을 정리하면 수확이 커집니다."),
    9: ("매듭짓고 비우는 해", "완성과 정리", {"관계·연애": 4, "건강·활력": 2}, "안 맞는 관계·일을 정리하고 새 씨앗을 준비하세요."),
}

ELEM_LUCKY = {
    "목": {"color": "청록 · 연두색", "hex": "#7ee2a8", "dir": "동쪽 · 동남쪽", "food": "신선한 채소 · 따뜻한 녹차",
            "habit": "아침 산책 10분과 식물 돌보기", "space": "창가 책상 · 화분 · 나무 소품", "num": "3 · 8"},
    "화": {"color": "자주 · 와인 · 산호색", "hex": "#f28b82", "dir": "남쪽", "food": "따뜻한 곡물차 · 쓴맛 차",
            "habit": "햇빛 아래 걷기와 밝은 사람 만나기", "space": "밝은 조명 · 촛불 · 붉은 포인트", "num": "2 · 7"},
    "토": {"color": "황토 · 베이지 · 골드", "hex": "#e6c17a", "dir": "중앙 · 남서쪽", "food": "단호박 · 구수한 누룽지",
            "habit": "규칙적인 세 끼와 제때 쉬기", "space": "도자기 · 정돈된 거실 · 황토색 소품", "num": "5 · 0"},
    "금": {"color": "순백 · 실버 · 아이보리", "hex": "#f1f1f1", "dir": "서쪽 · 북서쪽", "food": "배 · 무 · 맑은 국물",
            "habit": "정리 정돈과 호흡 4초·6초", "space": "금속 소품 · 비운 수납 · 흰 톤", "num": "4 · 9"},
    "수": {"color": "딥네이비 · 블랙 · 파랑", "hex": "#7fb3ff", "dir": "북쪽", "food": "해조류 · 검은콩 · 충분한 물",
            "habit": "물 자주 마시기와 물가 걷기", "space": "어항 · 물그릇 · 조용한 방", "num": "1 · 6"},
}

ELEM_THEME_BONUS = {
    "목": {"재물": 0, "일·커리어": 2, "관계·연애": 2, "건강·활력": 2, "학습·성장": 6},
    "화": {"재물": 1, "일·커리어": 5, "관계·연애": 4, "건강·활력": 1, "학습·성장": 1},
    "토": {"재물": 5, "일·커리어": 1, "관계·연애": 1, "건강·활력": 3, "학습·성장": 1},
    "금": {"재물": 4, "일·커리어": 4, "관계·연애": 0, "건강·활력": -1, "학습·성장": 1},
    "수": {"재물": 1, "일·커리어": 1, "관계·연애": 4, "건강·활력": 2, "학습·성장": 4},
}

THEME_STRENGTH_TEXT = {
    "재물": "돈은 '쌓기'보다 '흐름 만들기'에서 커집니다. 수입·지출을 눈에 보이게 정리하고, 내 기술과 표현(식상)을 파는 통로를 하나 더 여세요.",
    "일·커리어": "맡은 일을 끝까지 해내는 신뢰가 가장 큰 무기입니다. 혼자 감당하기보다 역할을 나누고, 일은 문서로 남기는 습관이 평판과 승진을 앞당깁니다.",
    "관계·연애": "먼저 다가가는 힘이 인연을 부릅니다. 기대를 말로 표현하고 상대의 속도를 존중할 때 관계가 오래 깊어집니다.",
    "건강·활력": "몸의 리듬을 지키는 것이 운의 기본입니다. 수면·수분·가벼운 걷기를 무리 없이 매일 챙기면 기복이 눈에 띄게 줄어듭니다.",
    "학습·성장": "배움과 자격·문서가 당신의 운을 여는 열쇠입니다. 작게라도 꾸준히 기록하고, 배운 것을 오늘 한 번 써먹어 보세요.",
}
THEME_CAUTION_TEXT = {
    "재물": "지출이 새거나 투자 판단이 흔들리기 쉬운 자리입니다. 큰 지출·보증·동업은 문서로 확인하고, 비상금을 먼저 채우세요.",
    "일·커리어": "책임이 과해지거나 사람과 부딪히기 쉬운 자리입니다. 일을 한 번에 벌이지 말고, 기한과 역할을 글로 남기세요.",
    "관계·연애": "기대와 현실의 간격에서 서운함이 쌓이기 쉬운 자리입니다. 추측하지 말고 한 번 더 물어보고, 감정이 식은 대화는 미루세요.",
    "건강·활력": "과로와 수면 부족이 쌓이기 쉬운 자리입니다. 일정에 휴식과 검진을 먼저 넣고, 무리한 야간 작업은 줄이세요.",
    "학습·성장": "생각만 길어지고 실행이 늦어지기 쉬운 자리입니다. 기한을 정해 작게 시작하고, 배운 것을 바로 한 번 써보세요.",
}
TODAY_ACTION = {
    "주체·경쟁": "미뤄 둔 결정 하나를 오늘 30분 안에 끝내세요.",
    "성장·표현": "답장·제안·글 중 하나를 오늘 밖으로 꺼내 보세요.",
    "결실·재물": "지갑·통장·받을 돈 목록을 3분만 확인하고 정리하세요.",
    "책임·결단": "해야 할 일 목록에서 가장 중요한 하나를 먼저 끝내세요.",
    "안정·휴식": "물 한 잔 마시고 창밖을 1분 보며 호흡을 가다듬으세요.",
}


# ==========================================================
# 공통 유틸
# ==========================================================
def _g(G, name, default=None):
    if isinstance(G, dict):
        return G.get(name, default)
    return getattr(G, name, default)


def _clamp(v, lo=38, hi=95):
    return max(lo, min(hi, int(round(v))))


def _digitsum(n):
    s = 0
    n = abs(int(n))
    while n > 0:
        s += n % 10
        n //= 10
    return s


def _reduce_number(n, keep_master=True):
    steps = [n]
    while n > 9 and not (keep_master and n in (11, 22, 33)):
        n = _digitsum(n)
        steps.append(n)
    return n, steps


def _branch_relation(a, b):
    if not a or not b:
        return "무관"
    pair = {a, b}
    if len(pair) < 2:
        return "같음"
    hap = {frozenset("子丑"), frozenset("寅亥"), frozenset("卯戌"), frozenset("辰酉"), frozenset("巳申"), frozenset("午未")}
    chung = {frozenset("子午"), frozenset("丑未"), frozenset("寅申"), frozenset("卯酉"), frozenset("辰戌"), frozenset("巳亥")}
    harm = {frozenset("子未"), frozenset("丑午"), frozenset("寅巳"), frozenset("卯辰"), frozenset("申亥"), frozenset("酉戌")}
    if frozenset(pair) in hap:
        return "육합"
    if frozenset(pair) in chung:
        return "충"
    if frozenset(pair) in harm:
        return "해"
    if ({a, b} <= {"丑", "戌", "未"} or {a, b} <= {"寅", "巳", "申"} or {a, b} == {"子", "卯"}):
        if a != b:
            return "형"
    return "무관"


def _base_themes(v=60):
    return {t: v for t in THEMES}


def _fmt_counts(counts, order):
    return " · ".join(f"{e}{counts.get(e, 0)}" for e in order)


# ==========================================================
# 1) 고전 명리
# ==========================================================
def build_classic(wrow, G):
    emoji, name, tagline = SYSTEM_META["classic"]
    ELEMENT = _g(G, "ELEMENT", {})
    BRANCH_HANGUL = _g(G, "BRANCH_HANGUL", {})
    STEM_HANGUL = _g(G, "STEM_HANGUL", {})
    order = ["목", "화", "토", "금", "수"]

    day_stem = wrow.get("day_stem", "")
    day_branch = wrow.get("day_branch", "")
    day_elem = ELEMENT.get(day_stem, "")
    day_h = STEM_HANGUL.get(day_stem, day_stem)
    br_h = BRANCH_HANGUL.get(day_branch, day_branch)
    month_branch = wrow.get("month_branch", "")

    counts = _g(G, "_elem_counts")(wrow)
    gods = _g(G, "_god_counts")(wrow)
    spec = _g(G, "_specific_gods")(wrow)
    strength_label, deuk, sscore = _g(G, "_strength")(wrow)
    johu, johu_desc = _g(G, "_johu")(wrow)
    rels = _g(G, "_relations")(wrow)
    layers = _g(G, "_yongsin_layers")(wrow)
    gyeok, gyeok_god, tu = _g(G, "_gyeokguk")(wrow)
    patterns = _g(G, "_patterns")(wrow)
    sal = _g(G, "_sinsal")(wrow)
    cautions_base = _g(G, "_caution_list")(wrow) or []

    yong, hee, gi = layers.get("최종", ""), layers.get("희신", ""), layers.get("기신", "")
    strong_elems = [e for e in order if counts.get(e, 0) >= 2]
    missing_elems = [e for e in order if counts.get(e, 0) == 0]

    sections = []
    sections.append((
        "격국과 강약",
        f"{day_h}({day_elem}) 일간이 {month_branch}({BRANCH_HANGUL.get(month_branch, '')})월에 태어나 "
        f"{'월령을 얻은' if deuk else '월령을 얻지 못한'} {strength_label} 명식입니다. "
        f"격국은 {gyeok}(월지 본기 {gyeok_god}{' · 천간에 투출' if tu else ' · 천간 투출 없음'})입니다.",
    ))
    add = f"원국 오행은 {_fmt_counts(counts, order)}."
    if strong_elems:
        add += f" {('·'.join(strong_elems))} 기운이 두드러지고,"
    add += (f" {('·'.join(missing_elems))} 기운이 비어 있습니다." if missing_elems else " 오행이 모두 갖춰져 있습니다.")
    add += f" {johu_desc}"
    sections.append(("오행 생극과 조후", add))

    gs = " · ".join(f"{g}{gods.get(g, 0)}" for g in ["비겁", "식상", "재성", "관성", "인성"])
    add = f"십성 분포는 {gs}."
    top_spec = [f"{k}{v}" for k, v in sorted(spec.items(), key=lambda x: -x[1])[:3] if v]
    if top_spec:
        add += f" 세부 십성은 {' · '.join(top_spec)}."
    if patterns:
        add += " 구조는 " + " / ".join(f"{n}({d})" for n, d in patterns[:3]) + "."
    sections.append(("십성과 구조", add))

    if rels:
        rel_str = ", ".join(dict.fromkeys(f"{n}({p1}·{p2})" if p1 else n for n, p1, p2, _ in rels))
    else:
        rel_str = "두드러진 합충이 없어 원국이 비교적 담백합니다"
    sal_str = ", ".join(sal) if sal else "특이 신살 없음"
    sections.append(("합충형·신살", f"합충: {rel_str}. 신살: {sal_str}."))

    sections.append((
        "용신과 개운",
        f"용신은 {yong} 기운, 희신은 {hee}, 기신은 {gi}입니다. "
        f"(억부 {layers.get('억부', '-')}"
        f"{', 조후 ' + layers.get('조후', '') if layers.get('조후') else ''}). "
        f"{yong} 기운이 들어오는 대운·세운에 일이 풀리므로, 일상에서 {yong} 기운을 채우는 것이 개운의 핵심입니다.",
    ))

    if "신강" in strength_label:
        principle = ("『자평진전』의 억부 원리로 보면 일간이 강할수록 덜어 내는 기운(식상·재성·관성)을 써서 "
                     "균형을 맞추는 것이 길합니다. 주체성이 강한 만큼 내 힘을 밖으로 써 줄 통로가 필요합니다.")
    elif "신약" in strength_label:
        principle = ("『자평진전』의 억부 원리로 보면 일간이 약할수록 돕는 기운(인성·비겁)으로 뿌리를 보강한 뒤 "
                     "재성·관성을 감당하는 것이 길합니다. 무리한 확장보다 기반을 먼저 세우세요.")
    else:
        principle = ("『자평진전』의 억부 원리로 보면 중화에 가까운 명식은 용신을 살려 흐름을 유지하는 것이 좋습니다. "
                     "치우침이 적은 만큼 때에 맞춰 방향만 잡으면 됩니다.")
    johu_principle = {
        "조열": "『적천수』의 조후 원리로는 열이 오르는 명식이라 수 기운으로 열을 식혀야 귀가 편안합니다.",
        "한랭": "『적천수』의 조후 원리로는 몸이 차가운 명식이라 화 기운으로 데워 줘야 기가 살아납니다.",
        "습랭": "『적천수』의 조후 원리로는 습하고 찬 명식이라 화·토로 말려 주는 흐름이 좋습니다.",
        "건조": "『적천수』의 조후 원리로는 건조한 명식이라 수 기운으로 윤택하게 해 주는 흐름이 좋습니다.",
        "평이": "『적천수』가 말하는 조후가 고르게 흐르는 명식이라 대운의 기운을 무리 없이 받아들입니다.",
    }.get(johu, "")
    sections.append(("고전의 눈", (principle + " " + johu_principle).strip()))

    # ---- 1차 업그레이드: 조후 20셀 · 팔정격 · 용신 3원칙 · 십이운성 120셀 · 고전 한 줄 평 ----
    cv = None
    if _cv2 is not None:
        try:
            cv = _cv2.compute(wrow, G)
            for _t, _b in _cv2.classic_sections(cv):
                sections.append((_t, _b))
        except Exception:
            cv = None

    # --- 주제별 점수 ---
    th = _base_themes(62)
    jae, sik, gwan, in_ = gods.get("재성", 0), gods.get("식상", 0), gods.get("관성", 0), gods.get("인성", 0)
    bi = gods.get("비겁", 0)
    pat = dict(patterns)

    th["재물"] += min(24, jae * 8) + (8 if ("식신생재" in pat or (sik >= 1 and jae >= 1)) else 0) \
        + (6 if ("신강" in strength_label and jae >= 2) else 0) \
        - (14 if bi >= 3 else 0) - (12 if jae == 0 else 0) \
        - (12 if "재다신약" in pat else 0) + (6 if "재생관" in pat else 0) + (6 if yong in ("토", "금") else 0)

    th["일·커리어"] += min(24, gwan * 8) + min(8, in_ * 4) + (8 if "관인상생" in pat else 0) \
        + (6 if "살인상생" in pat else 0) - (8 if gwan >= 3 else 0) - (8 if "상관견관" in pat else 0) \
        + (5 if "신강" in strength_label else 0) + (5 if yong in ("화", "금") else 0)

    spouse_group = "관성" if wrow.get("gender") == "여" else "재성"
    hap_cnt = sum(1 for r in rels if r[3] in ("천간합", "육합", "삼합", "반합"))
    chung_spouse = any(r[3] == "충" and "일주" in (r[1], r[2]) for r in rels)
    hyung_cnt = sum(1 for r in rels if r[3] in ("형", "해"))
    th["관계·연애"] += min(24, gods.get(spouse_group, 0) * 8) + min(18, hap_cnt * 6) \
        - (12 if chung_spouse else 0) - min(8, hyung_cnt * 4) \
        + (6 if "도화" in sal else 0) + (4 if any("천을" in s for s in sal) else 0)

    if "신강" in strength_label:
        th["건강·활력"] += 10
    elif "신약" in strength_label:
        th["건강·활력"] -= 8
    else:
        th["건강·활력"] += 4
    th["건강·활력"] += (8 if not missing_elems else 0) - (10 if johu in ("조열", "한랭") else 0) \
        - min(10, sum(1 for r in rels if r[3] == "충") * 4) + (4 if johu == "평이" else 0)

    th["학습·성장"] += min(24, in_ * 8) + (10 if any("문창" in s for s in sal) else 0) + (4 if gwan >= 1 else 0) \
        - (6 if in_ >= 3 else 0) + (4 if yong == "목" else 0)

    th = {k: _clamp(v) for k, v in th.items()}

    strengths = []
    good_sal = [s for s in sal if "귀인" in s]
    if good_sal:
        strengths.append(f"{', '.join(good_sal)} — 어려울 때 돕는 사람이 붙는 명식")
    for nm in ("식신생재", "관인상생", "살인상생", "재생관"):
        if nm in pat:
            strengths.append(f"{nm} 구조 — {pat[nm]}")
    if "신강" in strength_label:
        strengths.append("신강한 일간 — 주체성과 추진력이 삶의 기반")
    elif "중화" in strength_label:
        strengths.append("중화에 가까운 균형 — 환경 변화에 무리 없이 적응")
    if deuk:
        strengths.append("월령 득령 — 시기의 흐름을 잘 받는 구조")
    if hap_cnt and len(strengths) < 4:
        strengths.append(f"합({', '.join(dict.fromkeys(r[0] for r in rels if r[3] in ('천간합', '육합', '삼합', '반합')))})이 있어 인연과 기회가 묶여 들어옴")
    if not strengths:
        strengths.append("격국의 흐름이 담백해 꾸준함으로 쌓는 힘이 강점")
    strengths = list(dict.fromkeys(strengths))

    cautions = list(dict.fromkeys(cautions_base))
    if cv and cv["gyeokguk"]["sang_ok"] and not cv["gyeokguk"]["pa_hit"]:
        strengths.append(f"{cv['gyeokguk']['name']} 성격(成格) — 상신({', '.join(cv['gyeokguk']['sang'])})이 받쳐 주는 구조")
    if cv and cv["johu"]["primary"] and not cv["johu"]["count"]:
        cautions.append(f"조후 보완: {cv['johu']['season']}생 {cv['johu']['pair_hangul']}에 필요한 {cv['johu']['primary']} 기운이 원국에 없어요. {cv['johu']['make']} — 일상에서 {cv['johu']['primary']} 기운을 채우세요.")
    if cv and cv["gyeokguk"]["pa_hit"] and not cv["gyeokguk"]["gu_ok"]:
        cautions.append(f"격국 파격 주의: {cv['gyeokguk']['name']}에 ‘{cv['gyeokguk']['pa_name']}’ 조건이 있어요. {', '.join(cv['gyeokguk']['gu'])} 기운으로 구제하면 좋아요.")
    strengths = strengths[:4]
    if not cautions:
        cautions = ["원국의 합충이 크지 않아 급격한 변화보다 완만한 흐름에 맞춘 계획이 좋습니다."]
    cautions = cautions[:4]

    overall = _clamp(sum(th.values()) / len(th))
    return {
        "key": "classic", "emoji": emoji, "name": name, "tagline": tagline,
        "headline": f"{day_stem}{day_branch} 일주 · {gyeok} · {strength_label}",
        "keyword": f"{gyeok} · 용신 {yong}",
        "pillar_note": f"일주 {day_h}{br_h}({day_elem})",
        "score": overall, "themes": th, "sections": sections,
        "strengths": strengths, "cautions": cautions, "v2": cv,
    }


# ==========================================================
# 2) 현대 심리
# ==========================================================
def build_modern(wrow, G):
    emoji, name, tagline = SYSTEM_META["modern"]
    day_stem = wrow.get("day_stem", "")
    psy = STEM_PSY.get(day_stem, STEM_PSY["甲"])
    gods = _g(G, "_god_counts")(wrow)
    strength_label = _g(G, "_strength")(wrow)[0]
    johu = _g(G, "_johu")(wrow)[0]

    ordered = sorted(gods.items(), key=lambda x: (-x[1], ["비겁", "식상", "재성", "관성", "인성"].index(x[0])))
    dom, dom_n = (ordered[0] if ordered else ("인성", 0))
    sec, sec_n = (ordered[1] if len(ordered) > 1 else ("", 0))
    if dom_n == 0:
        dom = "인성"
    gpsy = GROUP_PSY[dom]
    gpsy2 = GROUP_PSY.get(sec, None)

    sections = [
        ("기질 한 줄", f"{psy['trait']} 일간의 강약은 {strength_label}, 조후는 {johu}입니다."),
        ("핵심 심리", f"{psy['strength']} 다만 {psy['shadow']}"),
        ("대인관계", f"{psy['relation']} 십성으로는 {dom}({dom_n}) 기운이 앞서 {gpsy['relation']}"),
        ("커리어·일하는 방식", f"{psy['career']} {dom} 기운은 {gpsy['career']}"),
        ("스트레스 관리", f"{psy['stress']} 스트레스 신호는 {gpsy['stress']}"),
        ("실천 전략 3", "<br/>".join(f"{i + 1}. {p}" for i, p in enumerate(psy["practice"]))),
    ]

    th = _base_themes(62)
    for grp, cnt in ordered:
        w = 1.0 if grp == dom else (0.45 if grp == sec else 0.18)
        bonus = {
            "비겁": {"재물": -6, "일·커리어": 12, "관계·연애": -4, "건강·활력": 8, "학습·성장": 2},
            "식상": {"재물": 4, "일·커리어": 10, "관계·연애": 8, "건강·활력": -4, "학습·성장": 8},
            "재성": {"재물": 14, "일·커리어": 6, "관계·연애": 2, "건강·활력": -4, "학습·성장": 0},
            "관성": {"재물": 2, "일·커리어": 12, "관계·연애": 2, "건강·활력": -6, "학습·성장": 6},
            "인성": {"재물": -4, "일·커리어": 2, "관계·연애": 4, "건강·활력": 4, "학습·성장": 14},
        }[grp]
        for t in THEMES:
            th[t] += bonus[t] * w * (1 + min(cnt, 4) * 0.12)
    if "신강" in strength_label:
        th["일·커리어"] += 5
        th["건강·활력"] += 6
    elif "신약" in strength_label:
        th["건강·활력"] -= 6
        th["학습·성장"] += 4
    else:
        th["건강·활력"] += 2
    if johu in ("조열", "한랭"):
        th["건강·활력"] -= 6
    th = {k: _clamp(v) for k, v in th.items()}

    strengths = [psy["strength"], gpsy["trait"], f"{dom} 기운이 앞서 {gpsy['career']}"]
    if gpsy2 and sec_n:
        strengths.append(f"{sec} 기운이 더해져 {gpsy2['trait']}")
    cautions = [psy["shadow"], gpsy["caution"], f"스트레스가 오면 {gpsy['stress']}"]
    if johu in ("조열", "한랭"):
        cautions.append("조후가 치우쳐 기분 기복이 오기 쉬우니 수면·햇빛·수분 리듬을 먼저 지키세요.")

    overall = _clamp(sum(th.values()) / len(th))
    return {
        "key": "modern", "emoji": emoji, "name": name, "tagline": tagline,
        "headline": f"{psy['nick']}형 · {dom} 우세",
        "keyword": f"{dom} {dom_n} · {psy['nick']}",
        "score": overall, "themes": th, "sections": sections,
        "strengths": list(dict.fromkeys(strengths))[:3],
        "cautions": list(dict.fromkeys(cautions))[:3],
    }


# ==========================================================
# 3) 점성학
# ==========================================================
def build_astro(wrow, G):
    emoji, name, tagline = SYSTEM_META["astro"]
    ELEMENT = _g(G, "ELEMENT", {})
    _elem_to_zodiac = _g(G, "_ELEM_TO_ZODIAC_ELEM", {"목": "공기", "화": "불", "토": "흙", "금": "흙", "수": "물"})
    counts = _g(G, "_elem_counts")(wrow)
    sun = _g(G, "_sun_sign")(wrow)
    rising = _g(G, "_rising_sign")(wrow) or ""
    try:
        jup, sat = _g(G, "_transit_signs")()
    except Exception:
        jup, sat = "사자자리", "양자리"

    z_elem = {"불": 0, "흙": 0, "공기": 0, "물": 0}
    for e, c in counts.items():
        ze = _elem_to_zodiac.get(e)
        if ze in z_elem:
            z_elem[ze] += c

    if sun:
        sun_name, sun_elem, ruler = sun
        sdesc = ZODIAC_DESC.get(sun_name, ("", "", "", "", ""))
    else:
        sun_name, sun_elem, ruler, sdesc = "-", "흙", "-", ("", "", "", "", "")
    dom_ze = max(z_elem, key=lambda k: z_elem.get(k, 0)) if any(z_elem.values()) else sun_elem
    miss_ze = [k for k, v in z_elem.items() if v == 0]

    sections = [
        ("태양 별자리", f"태양은 {sun_name}({sun_elem} 원소, 지배 행성 {ruler})입니다. "
                     f"'{sdesc[0]}' — {sdesc[1]}. 주의할 점은 {sdesc[2]}."),
        ("상승궁", f"출생 시각 기준 상승궁은 {rising or '미상'} 근처입니다. 첫인상과 세상에 나서는 방식에 "
                  f"{rising or sun_name}의 결이 묻어납니다."),
        ("4원소 균형", f"불 {z_elem['불']} · 흙 {z_elem['흙']} · 공기 {z_elem['공기']} · 물 {z_elem['물']}로 "
                     f"{dom_ze} 원소가 가장 두드러집니다."
                     + (f" {('·'.join(miss_ze))} 원소가 비어 있어 그 영역을 의식적으로 채우면 균형이 잡힙니다." if miss_ze else " 네 원소가 모두 갖춰져 균형이 좋습니다.")),
        ("지금 하늘", f"현재 목성은 {jup}, 토성은 {sat}에 있습니다. 확장(목성)과 책임(토성)의 주제가 그 영역에서 움직입니다."),
        ("올해의 에너지 흐름", f"2027년에는 목성이 처녀자리로 옮겨 실무·건강·일의 완성도를 다지는 흐름이 이어지고, "
                          f"토성은 양자리에 머물러 스스로 기준을 세우는 책임이 커집니다. "
                          f"태양 별자리 {sun_name}에게는 {sdesc[4]} 분야가 올해 특히 열립니다."),
    ]

    th = _base_themes(62)
    for t in THEMES:
        th[t] += ZODIAC_THEME_BONUS.get(sun_elem, ZODIAC_THEME_BONUS["흙"])[t]
    if dom_ze != sun_elem:
        for t in THEMES:
            th[t] += round(ZODIAC_THEME_BONUS[dom_ze][t] * 0.5)
    for ze in miss_ze:
        th[ZODIAC_ELEM_THEME[ze]] -= 8
    # 현재 하늘(목성 사자자리 → 일·표현, 토성 양자리 → 책임·건강 주의)
    if jup == "사자자리":
        th["일·커리어"] += 4
        th["관계·연애"] += 2
    elif jup == "처녀자리":
        th["일·커리어"] += 4
        th["건강·활력"] += 4
    if sat == "양자리":
        th["건강·활력"] -= 3
        th["관계·연애"] -= 2
    if rising:
        rdesc = ZODIAC_DESC.get(rising)
        if rdesc:
            th["관계·연애"] += 3
    th = {k: _clamp(v) for k, v in th.items()}

    strengths = [f"{sun_name} — {sdesc[1]}", f"{dom_ze} 원소 우세 — {ZODIAC_ELEM_THEME[dom_ze]} 영역에서 에너지가 살아남"]
    if rising:
        strengths.append(f"상승궁 {rising} — 첫인상에서 {ZODIAC_DESC.get(rising, ('온화함',))[0]}의 결")
    cautions = [f"{sun_name}의 그림자 — {sdesc[2]}"]
    if miss_ze:
        cautions.append(f"{('·'.join(miss_ze))} 원소 부족 — {ZODIAC_ELEM_THEME[miss_ze[0]]} 영역을 의식적으로 채우세요.")
    cautions.append("토성이 양자리에 머무는 동안에는 즉흥적 결단보다 한 번 더 확인하는 책임이 필요합니다.")

    overall = _clamp(sum(th.values()) / len(th))
    return {
        "key": "astro", "emoji": emoji, "name": name, "tagline": tagline,
        "headline": f"태양 {sun_name} · 상승궁 {rising or '-'} · {dom_ze} 원소 우세",
        "keyword": f"{sun_name} · {sun_elem}",
        "score": overall, "themes": th, "sections": sections,
        "strengths": strengths[:3], "cautions": cautions[:3],
    }


# ==========================================================
# 4) 수리학
# ==========================================================
def build_numero(wrow, G):
    emoji, name, tagline = SYSTEM_META["numero"]
    try:
        y = int(wrow.get("birth_year") or 0)
        m = int(wrow.get("birth_month") or 0)
        d = int(wrow.get("birth_day") or 0)
    except Exception:
        y = m = d = 0

    if y and m and d:
        total = _digitsum(y) + _digitsum(m) + _digitsum(d)
        life, steps = _reduce_number(total, keep_master=True)
        birth_no, _ = _reduce_number(d, keep_master=False)
        py_raw = _digitsum(m) + _digitsum(d) + _digitsum(2027)
        py, _ = _reduce_number(py_raw, keep_master=False)
        if py == 0 or py > 9:
            py = 9
        birth_expr = f"{y}{m:02d}{d:02d}"
    else:
        life, birth_no, py, steps, total = 7, 7, 4, [7], 7
        birth_expr = "-"

    linfo = LIFE_PATH.get(life, LIFE_PATH[7])
    btitle = LIFE_PATH.get(birth_no, LIFE_PATH[7])["title"].split("·")[1].strip() if birth_no in LIFE_PATH else ""
    py_title, py_key, py_bonus, py_tip = PERSONAL_YEAR_2027.get(py, PERSONAL_YEAR_2027[4])

    steps_str = " → ".join(str(s) for s in steps)
    sections = [
        ("인생수", f"{linfo['title']} — {linfo['core']} (계산: {birth_expr} 숫자 합 {total} → {steps_str})"),
        ("생일수", f"태어난 날 {d}일의 수는 {birth_no}{' · ' + btitle if btitle else ''}입니다. "
                 f"타고난 재능과 일상에서 반복되는 습관의 결을 보여 줍니다."),
        ("2027 개인년", f"2027 정미년의 개인년 수는 {py}({py_title})입니다. {py_key}의 해로, {py_tip}"),
        ("수리 배치 요약", f"인생수 {life} · 생일수 {birth_no} · 2027 개인년 {py}. "
                       f"인생수는 큰 방향, 개인년은 올해의 속도를 말합니다."),
    ]

    th = {t: float(linfo["themes"][t]) for t in THEMES}
    for t, b in py_bonus.items():
        th[t] += b
    th = {k: _clamp(v) for k, v in th.items()}

    strengths = [linfo["strength"], f"2027 개인년 {py} — {py_title}"]
    cautions = [linfo["caution"], f"개인년 {py}의 주의 — {py_tip}"]

    overall = _clamp(sum(th.values()) / len(th))
    return {
        "key": "numero", "emoji": emoji, "name": name, "tagline": tagline,
        "headline": f"인생수 {life} · 2027 개인년 {py}",
        "keyword": f"인생수 {life} · 개인년 {py}",
        "score": overall, "themes": th, "sections": sections,
        "strengths": strengths, "cautions": cautions,
    }


# ==========================================================
# 5) 물상(物象)
# ==========================================================
def build_mulsang(wrow, G):
    emoji, name, tagline = SYSTEM_META["mulsang"]
    ELEMENT = _g(G, "ELEMENT", {})
    STEM_HANGUL = _g(G, "STEM_HANGUL", {})
    STEM_MULSANG = _g(G, "STEM_MULSANG", {})
    BRANCH_MULSANG = _g(G, "BRANCH_MULSANG", {})
    ELEM_MULSANG = _g(G, "ELEM_MULSANG", {})
    season_map = _g(G, "_SEASON", {})

    day_stem = wrow.get("day_stem", "")
    month_branch = wrow.get("month_branch", "")
    counts = _g(G, "_elem_counts")(wrow)
    layers = _g(G, "_yongsin_layers")(wrow)
    yong = layers.get("최종", "토")
    scene = _g(G, "_mulsang_scene")(wrow) or ""

    stem_classic, stem_modern = STEM_MULSANG.get(day_stem, ("", ""))
    br_classic, _br_modern = BRANCH_MULSANG.get(month_branch, ("", ""))
    season = season_map.get(month_branch, "")
    strong = max(ELEM_THEME_BONUS.keys(), key=lambda e: counts.get(e, 0))
    weak = [e for e in ["목", "화", "토", "금", "수"] if counts.get(e, 0) == 0]
    lucky = ELEM_LUCKY.get(yong, ELEM_LUCKY["토"])
    yong_desc = ELEM_MULSANG.get(yong, ("", ""))

    sections = [
        ("일간 물상", f"{STEM_HANGUL.get(day_stem, day_stem)} 일간은 '{stem_classic}'의 형상입니다. 현대적으로는 '{stem_modern}' 쪽 분야와 닿습니다."),
        ("월지·계절 물상", f"{season}의 {br_classic} 위에 놓여 있습니다. " + scene),
        ("원국 균형 이미지", f"{strong} 기운이 가장 두드러져 {ELEM_MULSANG.get(strong, ('', ''))[0]}의 물상({ELEM_MULSANG.get(strong, ('', ''))[1]})이 삶의 주된 배경이 됩니다. "
                       + (f"비어 있는 {('·'.join(weak))} 기운은 그 영역을 의식적으로 채울 때 삶이 균형을 찾습니다." if weak else "오행 물상이 골고루 갖춰져 있습니다.")),
        ("보완하는 공간·색·습관", f"용신 {yong} 기운을 채우는 것이 개운의 핵심입니다. "
                          f"색은 {lucky['color']}, 방향은 {lucky['dir']}, 공간에는 {lucky['space']}. "
                          f"음식은 {lucky['food']}, 습관은 {lucky['habit']}, 행운 숫자는 {lucky['num']}입니다."),
        ("강점 이미지", f"'{stem_classic}'의 기개와 {ELEM_MULSANG.get(strong, ('', ''))[0]}의 기운이 합쳐져 "
                    f"{yong_desc[1] if yong_desc else stem_modern} 영역에서 빛을 발합니다."),
    ]

    th = _base_themes(62)
    for e, cnt in counts.items():
        for t in THEMES:
            th[t] += ELEM_THEME_BONUS.get(e, {}).get(t, 0) * cnt
    # 용신 기운 보강
    yong_top = max(THEMES, key=lambda t: ELEM_THEME_BONUS.get(yong, {}).get(t, 0))
    th[yong_top] += 10
    for e in weak:
        worst = max(THEMES, key=lambda t: ELEM_THEME_BONUS.get(e, {}).get(t, 0))
        th[worst] -= 5
    th = {k: _clamp(v) for k, v in th.items()}

    strengths = [f"'{stem_classic}' 일간 — {stem_modern}", f"{strong} 기운 우세 — {ELEM_MULSANG.get(strong, ('', ''))[0]}의 물상"]
    cautions = []
    if weak:
        for e in weak[:2]:
            ec, em = ELEM_MULSANG.get(e, ("", ""))
            cautions.append(f"{e} 기운이 비어 {ec}의 물상이 약합니다. {lucky['space']}처럼 {yong} 기운으로 보완하세요.")
    cautions.append(f"기신 {layers.get('기신', '')} 기운의 공간·색은 과하게 쓰지 말고, {lucky['dir']} 방향과 {lucky['color']}을 활용하세요.")

    ms_v2 = None
    if _cv2 is not None:
        try:
            _cv = _cv2.compute(wrow, G)
            ms_v2 = _cv["mulsang"]
            for _t, _b in _cv2.mulsang_sections(_cv):
                sections.append((_t, _b))
        except Exception:
            ms_v2 = None

    overall = _clamp(sum(th.values()) / len(th))
    return {
        "key": "mulsang", "emoji": emoji, "name": name, "tagline": tagline,
        "headline": f"{stem_classic} · {season}의 {br_classic}",
        "keyword": f"{stem_classic} · 용신 {yong}",
        "score": overall, "themes": th, "sections": sections,
        "strengths": strengths[:3], "cautions": cautions[:3], "v2": ms_v2,
    }


# ==========================================================
# 6) 종합 통합
# ==========================================================
def _build_year_2027(wrow, G, layers, day_fortune_theme):
    ELEMENT = _g(G, "ELEMENT", {})
    GG = _g(G, "_GOD_GROUP", {})
    sipsung = _g(G, "get_sipsung_label")
    day_stem = wrow.get("day_stem", "")
    day_branch = wrow.get("day_branch", "")
    year_branch = wrow.get("year_branch", "")
    yong, hee, gi = layers.get("최종", ""), layers.get("희신", ""), layers.get("기신", "")

    ding_god = sipsung(day_stem, "丁") if sipsung else ""
    ding_group = GG.get(ding_god, "")
    wei_god = sipsung(day_stem, "未") if sipsung else ""
    wei_group = GG.get(wei_god, "")

    score = 68
    for e in ("화", "토"):
        if e == yong:
            score += 12
        elif e == hee:
            score += 7
        elif e == gi:
            score -= 8
    score += {"식상": 6, "재성": 6, "인성": 2, "관성": 3, "비겁": 0}.get(ding_group, 0)
    score += {"재성": 5, "식상": 4, "인성": 3, "관성": 2, "비겁": 0}.get(wei_group, 0)

    rel_day = _branch_relation(day_branch, "未")
    rel_year = _branch_relation(year_branch, "未")
    for rel, adj in (("육합", 8), ("충", -6), ("형", -4), ("해", -3), ("같음", 2)):
        if rel_day == rel:
            score += adj
        if rel_year == rel:
            score += adj // 2
    score = _clamp(score, 50, 95)

    if score >= 86:
        grade = "대운이 활짝 트이는 해"
    elif score >= 78:
        grade = "기회를 잡는 해"
    elif score >= 70:
        grade = "고르게 흐르는 해"
    elif score >= 62:
        grade = "차분히 다지는 해"
    else:
        grade = "몸과 마음을 지키는 해"

    # 1) 재물·일 전략 — 정미년 천간 丁(정화)의 십성
    line1 = {
        "비겁": "정미년은 내 주관과 체력이 앞서는 해입니다. 경쟁보다 실력을 쌓는 데 쓰면 한 단계 올라섭니다.",
        "식상": "정미년은 표현과 기술이 결실로 이어지는 해입니다. 미뤄 둔 제안·콘텐츠·영업을 밖으로 꺼내세요.",
        "재성": "정미년은 재물과 결실이 드러나는 해입니다. 미뤄 둔 정산·계약을 정리하고 큰 지출은 문서로 확인하세요.",
        "관성": "정미년은 책임과 직함이 커지는 해입니다. 맡을 일은 고르고, 기한과 서류를 분명히 하세요.",
        "인성": "정미년은 배움과 준비가 힘이 되는 해입니다. 자격·공부·휴식에 투자하면 내년이 쉬워집니다.",
    }.get(ding_group, "정미년은 새 기운이 들어오는 해입니다. 한 가지 목표를 정해 꾸준히 밀고 나가세요.")
    if ding_group in ("식상", "재성") and ding_group == wei_group:
        line1 += " 천간·지지가 같은 결이라 흐름이 더 또렷합니다."

    # 2) 관계·건강 전략 — 지지 未의 합충과 십성
    rel_text = {
        "육합": f"일지 {day_branch}와 未가 육합해 인연과 기회가 자연스레 묶여 들어옵니다.",
        "충": f"일지 {day_branch}와 未가 충해 이사·이직·관계의 변화가 오기 쉬우니 큰 결정은 서두르지 마세요.",
        "형": f"일지 {day_branch}와 未가 형해 말과 문서의 마찰이 생기기 쉬우니 계약·약속을 확인하세요.",
        "해": f"일지 {day_branch}와 未가 해해 가까운 사이의 오해가 생기기 쉬우니 한 번 더 확인하세요.",
        "같음": f"일지와 未가 같은 기운이라 익숙한 환경에서 안정을 찾기 쉬운 해입니다.",
        "무관": "일지와 큰 충합 없이 잔잔한 흐름이라 꾸준함이 이깁니다.",
    }.get(rel_day, "일지와 큰 충합 없이 잔잔한 흐름이라 꾸준함이 이깁니다.")
    grp_health = {
        "인성": "몸과 마음을 채우는 휴식·배움에 지출이 느는 해입니다.",
        "재성": "현실적인 씀씀이와 성과를 챙기는 해라 건강 리듬도 함께 봐야 합니다.",
        "관성": "책임과 규율이 늘어나는 해라 압박을 혼자 감당하지 마세요.",
        "식상": "표현과 활동량이 늘어나는 해라 수면과 체력을 먼저 챙기세요.",
        "비겁": "동료·친구와의 관계가 힘이 되지만 비교와 과로는 피하세요.",
    }.get(wei_group, "관계와 건강의 균형을 고르게 챙기세요.")
    line2 = rel_text + " " + grp_health

    # 3) 마음가짐·용신 전략
    lucky = ELEM_LUCKY.get(yong, ELEM_LUCKY["토"])
    if yong in ("화", "토"):
        line3 = (f"용신 {yong} 기운이 정미년의 화·토 기운과 맞닿아 운이 실리는 해입니다. "
                 f"{lucky['color']} 소품과 {lucky['dir']} 방향을 활용하고, {lucky['habit']}를 꾸준히 하세요.")
    elif gi in ("화", "토"):
        line3 = (f"기신 {gi} 기운이 강해지는 해라 서두른 확장은 금물입니다. "
                 f"{lucky['habit']}로 중심을 잡고, 큰 지출·계약은 하루 미루세요.")
    else:
        line3 = (f"정미년의 화·토 기운이 용신 {yong}과 무겁지 않게 어울립니다. "
                 f"{lucky['habit']}로 용신 {yong}을 채우는 것이 가장 좋은 전략입니다.")

    today_one = TODAY_ACTION.get(day_fortune_theme, TODAY_ACTION["안정·휴식"])
    return {
        "stem_branch": "丁未", "hangul": "정미년", "animal": "붉은 양의 해",
        "score": score, "grade": grade,
        "ding_god": ding_god, "ding_group": ding_group,
        "wei_god": wei_god, "wei_group": wei_group,
        "day_rel": rel_day, "year_rel": rel_year,
        "three_lines": [line1, line2, line3],
        "today_one": today_one,
        "yong": yong, "gi": gi,
    }


def build_integrated(report, wrow, G, layers, birth_label, pillars_label):
    systems = [report[k] for k in SYSTEM_ORDER]

    # 체계별·주제별 점수 행렬
    matrix = {}
    for t in THEMES:
        vals = {s["key"]: s["themes"][t] for s in systems}
        arr = list(vals.values())
        avg = sum(arr) / len(arr)
        mean = avg
        var = sum((x - mean) ** 2 for x in arr) / len(arr)
        sd = math.sqrt(var)
        agreement = max(0, min(100, int(round(100 - sd * 2.4))))
        support = [s["key"] for s in systems if s["themes"][t] >= 70]
        low = [s["key"] for s in systems if s["themes"][t] <= 55]
        matrix[t] = {
            "scores": vals, "avg": round(avg, 1), "agreement": agreement,
            "support": support, "low": low,
        }

    def sname(k):
        return report[k]["name"]

    # 공통 강점 TOP 2
    ranked = sorted(THEMES, key=lambda t: (-len(matrix[t]["support"]), -matrix[t]["avg"], -matrix[t]["agreement"]))
    common = []
    for t in ranked:
        m = matrix[t]
        if len(m["support"]) >= 3 and len(common) < 2:
            common.append({
                "theme": t, "avg": m["avg"], "agreement": m["agreement"],
                "support": [sname(k) for k in m["support"]],
                "support_keys": m["support"],
                "text": THEME_STRENGTH_TEXT[t],
            })
    for t in ranked:
        if len(common) >= 2:
            break
        if all(c["theme"] != t for c in common):
            m = matrix[t]
            common.append({
                "theme": t, "avg": m["avg"], "agreement": m["agreement"],
                "support": [sname(k) for k in m["support"]],
                "support_keys": m["support"],
                "text": THEME_STRENGTH_TEXT[t],
                "fallback": True,
            })

    # 주의 신호: 평균이 낮거나 여러 체계가 낮게 본 주제
    caution_rank = sorted(THEMES, key=lambda t: (matrix[t]["avg"], -len(matrix[t]["low"])))
    cautions = []
    for t in caution_rank:
        m = matrix[t]
        if (m["avg"] < 66 or len(m["low"]) >= 2) and len(cautions) < 2:
            low_keys = m["low"] or sorted(m["scores"], key=lambda k: m["scores"][k])[:2]
            cautions.append({
                "theme": t, "avg": m["avg"], "agreement": m["agreement"],
                "systems": [sname(k) for k in low_keys],
                "text": THEME_CAUTION_TEXT[t],
            })
    # 조건(평균 66점 미만 또는 2개 이상 체계가 55점 이하)에 맞는 영역만 주의 신호로 올린다.
    # 높은 점수의 영역을 억지로 주의 신호로 넣지 않는다 — 나머지 관점은 아래 '체계별 한 줄 주의'에서 다룬다.
    if not cautions:
        t = caution_rank[0]
        m = matrix[t]
        cautions.append({
            "theme": t, "avg": m["avg"], "agreement": m["agreement"],
            "systems": [sname(k) for k in sorted(m["scores"], key=lambda k: m["scores"][k])[:2]],
            "text": THEME_CAUTION_TEXT[t],
            "fallback": True,
        })

    # 체계별 한 줄 주의(서로 다른 관점이 짚는 신호)
    system_cautions = []
    for s in systems:
        if s["cautions"]:
            system_cautions.append({"system": s["name"], "emoji": s["emoji"], "text": s["cautions"][0]})

    # 2027 전략
    day_fortune = _g(G, "get_daily_fortune")(wrow.get("day_stem", "甲"), row=wrow)
    y2027 = _build_year_2027(wrow, G, layers, day_fortune.get("theme", "안정·휴식"))

    overall = _clamp(sum(matrix[t]["avg"] for t in THEMES) / len(THEMES))

    # 통합 요약 한 문단
    top_names = " · ".join(f"{c['theme']}({c['avg']}점)" for c in common)
    theme_top = max(THEMES, key=lambda t: matrix[t]["avg"])
    summary = (
        f"5개 체계의 점수를 교차 분석한 결과, 가장 힘이 실리는 영역은 {top_names}입니다. "
        f"반대로 {cautions[0]['theme']} 영역은 {', '.join(cautions[0]['systems'])} 등이 낮게 보아 주의가 필요합니다. "
        f"체계 간 의견이 가장 일치하는 영역은 {max(THEMES, key=lambda t: matrix[t]['agreement'])}"
        f"(일치도 {matrix[max(THEMES, key=lambda t: matrix[t]['agreement'])]['agreement']}%)입니다. "
        f"2027 정미년은 '{y2027['grade']}'({y2027['score']}점)으로, 위 세 줄 전략을 중심에 두고 오늘의 한 가지를 바로 실천해 보세요."
    )

    share_lines = [
        "☯ 나운명리 5대 통합 사주풀이 결과",
        f"· {birth_label or '생년월일'} · {pillars_label}",
        f"· 종합 {overall}점 / 2027 정미년 {y2027['score']}점 '{y2027['grade']}'",
        f"· 공통 강점 ① {common[0]['theme']}({common[0]['avg']}점) ② {common[1]['theme']}({common[1]['avg']}점)",
        f"· 주의 포인트 {cautions[0]['theme']} — {cautions[0]['text'].split('.')[0]}.",
        f"· 2027 한 줄: {y2027['three_lines'][0].split('.')[0]}.",
        "👉 내 사주도 무료로: https://nawoon.onrender.com/?tab=5way",
    ]
    share_text = "\n".join(share_lines)

    return {
        "overall": overall, "matrix": matrix, "common": common, "cautions": cautions,
        "system_cautions": system_cautions, "year2027": y2027, "summary": summary,
        "share_text": share_text,
        "agreement_avg": round(sum(matrix[t]["agreement"] for t in THEMES) / len(THEMES)),
    }


# ==========================================================
# 공개 진입점
# ==========================================================
def build_report(row, G, pillars=None, has_hour=True, birth_label=None):
    """row(app.calculate_chart 결과 dict)를 받아 5대 통합 리포트 dict를 만든다.

    G: app.py 모듈 전역(dict 또는 모듈) — 만세력·십성·격국·조후·용신·신살·물상·점성 함수를 그대로 활용.
    """
    if not isinstance(row, dict) or not row.get("day_stem"):
        return None
    wrow = dict(row)
    if not has_hour:
        wrow["hour_stem"] = ""
        wrow["hour_branch"] = ""
    report = {}
    report["classic"] = build_classic(wrow, G)
    report["modern"] = build_modern(wrow, G)
    report["astro"] = build_astro(wrow, G)
    report["numero"] = build_numero(wrow, G)
    report["mulsang"] = build_mulsang(wrow, G)
    layers = _g(G, "_yongsin_layers")(wrow)

    STEM_HANGUL = _g(G, "STEM_HANGUL", {})
    BRANCH_HANGUL = _g(G, "BRANCH_HANGUL", {})
    day_stem = wrow.get("day_stem", "")
    day_branch = wrow.get("day_branch", "")
    if pillars:
        pillars_label = pillars
    else:
        pl = [wrow.get(k, "") for k in ("year_stem", "month_stem", "day_stem", "hour_stem")]
        pb = [wrow.get(k, "") for k in ("year_branch", "month_branch", "day_branch", "hour_branch")]
        pillars_label = " ".join(a + b for a, b in zip(pl, pb) if a and b)
    if not birth_label:
        y, m, d = wrow.get("birth_year"), wrow.get("birth_month"), wrow.get("birth_day")
        birth_label = f"{y}.{int(m):02d}.{int(d):02d}" if y and m and d else "생년월일 미상"

    report["integrated"] = build_integrated(report, wrow, G, layers, birth_label, pillars_label)
    report["pillars_label"] = pillars_label
    report["birth_label"] = birth_label
    report["day_master_hangul"] = STEM_HANGUL.get(day_stem, day_stem)
    report["day_branch_hangul"] = BRANCH_HANGUL.get(day_branch, day_branch)
    report["has_hour"] = bool(has_hour)
    report["systems"] = [report[k] for k in SYSTEM_ORDER]
    report["classic_v2"] = report["classic"].get("v2")

    # 나운명리 엔진 v3 — 물상론 × 신살 × 12운성 × 개운 처방전 (첫 화면 히어로)
    v3 = None
    if _v3 is not None:
        try:
            v3 = _v3.compute(wrow, G)
        except Exception:
            v3 = None
    report["v3"] = v3
    if v3:
        _line = v3["share"]["line"]
        report["integrated"]["share_text"] = _line + "\n" + report["integrated"]["share_text"]
        report["share_line"] = _line
    return report


if __name__ == "__main__":
    # 자체 점검용: app.py가 같은 폴더에 있으면 실제 만세력으로 리포트를 만든다.
    try:
        import warnings
        warnings.filterwarnings("ignore")
        import app as _app
        from datetime import date as _date, time as _time
        for (yy, mm, dd, hh, mi, g) in [(1990, 5, 15, 10, 30, "남"), (1970, 1, 27, 12, 0, "여"), (2001, 11, 3, 23, 40, "남")]:
            r, p = _app.calculate_chart(_date(yy, mm, dd), _time(hh, mi))
            r["gender"] = g
            r["birth_hour"], r["birth_minute"] = hh, mi
            rep = build_report(r, _app, pillars=p)
            print(p, "종합", rep["integrated"]["overall"], [c["theme"] for c in rep["integrated"]["common"]],
                  "2027", rep["integrated"]["year2027"]["score"], rep["integrated"]["year2027"]["grade"])
    except Exception as e:  # pragma: no cover
        print("self-check skipped:", e)
