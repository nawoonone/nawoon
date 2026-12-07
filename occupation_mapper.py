"""
HF 데이터의 occupations_raw (영문 자유 문자열) → 한글 카테고리.
사주 이론을 강요하지 않고, 데이터에 실제 존재하는 직군을 기준으로 분류.
"""
import pandas as pd

# 다국어 키워드 매핑 (영문/한글 혼용 대응)
OCCUPATION_KEYWORDS = {
    "정치": ["politician", "president", "prime minister", "minister", "governor",
              "mayor", "assemblyman", "legislator", "diplomat", "ambassador",
              "정치", "대통령", "국회의원", "장관"],
    "연예": ["actor", "actress", "singer", "comedian", "entertainer", "idol",
              "rapper", "dancer", "musician", "voice actor", "model",
              "배우", "가수", "코미디언", "방송인", "아이돌"],
    "예술": ["painter", "writer", "poet", "novelist", "sculptor", "composer",
              "artist", "author", "photographer", "architect", "film director",
              "화가", "작가", "시인", "소설가", "작곡가"],
    "스포츠": ["athlete", "footballer", "baseball player", "basketball player",
                "coach", "sport shooter", "wrestler", "boxer", "swimmer",
                "선수", "감독", "코치"],
    "학술": ["professor", "researcher", "scientist", "philosopher", "historian",
              "economist", "mathematician", "physicist", "chemist", "biologist",
              "교수", "연구원", "과학자"],
    "경영": ["businessman", "entrepreneur", "ceo", "chairman", "executive",
              "businessperson", "founder", "manager",
              "회장", "사장", "기업인"],
    "법조": ["judge", "prosecutor", "lawyer", "attorney", "legal scholar",
              "판사", "검사", "변호사"],
    "의료": ["physician", "surgeon", "doctor", "nurse", "pharmacist",
              "dentist", "veterinarian", "medical",
              "의사", "간호사", "약사"],
    "교육": ["teacher", "educator", "lecturer", "school principal",
              "교사", "교수", "강사"],
    "언론": ["journalist", "reporter", "anchor", "broadcaster", "news presenter",
              "producer", "editor",
              "기자", "앵커", "PD"],
    "군인": ["general", "officer", "soldier", "military personnel", "admiral",
              "장군", "장교", "군인"],
    "종교": ["clergy", "priest", "pastor", "monk", "religious leader",
              "성직자", "목사", "스님"],
}


def categorize_occupation(occ_raw) -> str:
    """raw 문자열 → 단일 카테고리 (첫 매칭 우선)"""
    if pd.isna(occ_raw) or not str(occ_raw).strip():
        return "미분류"
    s = str(occ_raw).lower()
    for cat, keywords in OCCUPATION_KEYWORDS.items():
        if any(kw.lower() in s for kw in keywords):
            return cat
    return "기타"


def categorize_dataframe(df: pd.DataFrame, col: str = "occupations_raw") -> pd.DataFrame:
    """DataFrame에 '직업_카테고리' 컬럼 추가"""
    df = df.copy()
    df["직업_카테고리"] = df[col].apply(categorize_occupation)
    # 미분류·기타 제거 (학습 시 노이즈 감소)
    return df[~df["직업_카테고리"].isin(["미분류", "기타"])]
