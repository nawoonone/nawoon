# -*- coding: utf-8 -*-
"""
생년월일(음/양력) + 출생지 → 사주 팔자(년월일시) 계산.
우선순위: Saju API(키 있을 때) → korean-saju(KASI) → sajupy → 내장 근사.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from typing import Any, Dict, Optional, Tuple
from zoneinfo import ZoneInfo

# 주요 도시: (timezone, longitude 대략값, 표시명)
CITY_DB: Dict[str, Tuple[str, float, str]] = {
    # Korea
    "서울": ("Asia/Seoul", 126.98, "서울"),
    "부산": ("Asia/Seoul", 129.08, "부산"),
    "대구": ("Asia/Seoul", 128.60, "대구"),
    "인천": ("Asia/Seoul", 126.70, "인천"),
    "광주": ("Asia/Seoul", 126.85, "광주"),
    "대전": ("Asia/Seoul", 127.38, "대전"),
    "울산": ("Asia/Seoul", 129.31, "울산"),
    "제주": ("Asia/Seoul", 126.53, "제주"),
    "수원": ("Asia/Seoul", 127.03, "수원"),
    "성남": ("Asia/Seoul", 127.14, "성남"),
    "전주": ("Asia/Seoul", 127.15, "전주"),
    "청주": ("Asia/Seoul", 127.49, "청주"),
    "춘천": ("Asia/Seoul", 127.73, "춘천"),
    "포항": ("Asia/Seoul", 129.37, "포항"),
    "창원": ("Asia/Seoul", 128.68, "창원"),
    # China
    "베이징": ("Asia/Shanghai", 116.41, "베이징"),
    "상하이": ("Asia/Shanghai", 121.47, "상하이"),
    "광저우": ("Asia/Shanghai", 113.26, "광저우"),
    "선전": ("Asia/Shanghai", 114.06, "선전"),
    "홍콩": ("Asia/Hong_Kong", 114.17, "홍콩"),
    # Taiwan / Japan / SE Asia
    "타이베이": ("Asia/Taipei", 121.56, "타이베이"),
    "도쿄": ("Asia/Tokyo", 139.69, "도쿄"),
    "오사카": ("Asia/Tokyo", 135.50, "오사카"),
    "싱가포르": ("Asia/Singapore", 103.82, "싱가포르"),
    "쿠알라룸푸르": ("Asia/Kuala_Lumpur", 101.69, "쿠알라룸푸르"),
    "방콕": ("Asia/Bangkok", 100.50, "방콕"),
    # US
    "뉴욕": ("America/New_York", -74.01, "뉴욕"),
    "로스앤젤레스": ("America/Los_Angeles", -118.24, "로스앤젤레스"),
    "시카고": ("America/Chicago", -87.63, "시카고"),
    "샌프란시스코": ("America/Los_Angeles", -122.42, "샌프란시스코"),
    # Europe
    "런던": ("Europe/London", -0.13, "런던"),
    "파리": ("Europe/Paris", 2.35, "파리"),
    "베를린": ("Europe/Berlin", 13.41, "베를린"),
}

COUNTRY_DEFAULT_CITY = {
    "한국": "서울",
    "대한민국": "서울",
    "korea": "서울",
    "south korea": "서울",
    "중국": "베이징",
    "china": "베이징",
    "일본": "도쿄",
    "japan": "도쿄",
    "미국": "뉴욕",
    "usa": "뉴욕",
    "united states": "뉴욕",
    "대만": "타이베이",
    "taiwan": "타이베이",
    "홍콩": "홍콩",
    "hong kong": "홍콩",
    "싱가포르": "싱가포르",
    "singapore": "싱가포르",
    "말레이시아": "쿠알라룸푸르",
    "malaysia": "쿠알라룸푸르",
    "태국": "방콕",
    "thailand": "방콕",
    "영국": "런던",
    "uk": "런던",
    "프랑스": "파리",
    "france": "파리",
    "독일": "베를린",
    "germany": "베를린",
}

# 표준시 경도 (15도 = 1시간)
TZ_STANDARD_MERIDIAN = {
    "Asia/Seoul": 135.0,       # UTC+9 → 135E (한국은 실제 126.98이나 표준은 135 기준 시계)
    "Asia/Shanghai": 120.0,
    "Asia/Hong_Kong": 120.0,
    "Asia/Taipei": 120.0,
    "Asia/Tokyo": 135.0,
    "Asia/Singapore": 120.0,
    "Asia/Kuala_Lumpur": 120.0,
    "Asia/Bangkok": 105.0,
    "America/New_York": -75.0,
    "America/Chicago": -90.0,
    "America/Los_Angeles": -120.0,
    "Europe/London": 0.0,
    "Europe/Paris": 15.0,
    "Europe/Berlin": 15.0,
}


STEMS = list("甲乙丙丁戊己庚辛壬癸")
BRANCHES = list("子丑寅卯辰巳午未申酉戌亥")
YANG_STEMS = set("甲丙戊庚壬")


@dataclass
class BirthInput:
    year: int
    month: int
    day: int
    hour: int = 12
    minute: int = 0
    calendar: str = "solar"  # solar | lunar
    is_leap_month: bool = False  # 음력 윤달
    country: str = "한국"
    city: str = "서울"
    use_true_solar_time: bool = True
    gender: str = "남"  # 남 | 여


@dataclass
class ChartResult:
    year_stem: str
    year_branch: str
    month_stem: str
    month_branch: str
    day_stem: str
    day_branch: str
    hour_stem: str
    hour_branch: str
    day_master: str
    local_datetime: str
    true_solar_datetime: Optional[str]
    timezone: str
    longitude: float
    calendar_used: str
    engine: str
    note: str = ""
    gender: str = "남"
    birth_year: int = 0
    dayun: Optional[list] = None  # [{ganzhi, start_age, end_age, start_year, end_year}]
    sewoon: Optional[list] = None  # nearby yearly pillars
    wolwoon: Optional[str] = None
    ilwoon: Optional[str] = None
    dayun_direction: str = ""  # 순행 | 역행
    dayun_start_age: float = 0.0
    api_payload: Optional[dict] = None

    def as_feature_row(self) -> Dict[str, Any]:
        """extract_features / ML 파이프라인용"""
        out: Dict[str, Any] = {
            "year_stem": self.year_stem,
            "year_branch": self.year_branch,
            "month_stem": self.month_stem,
            "month_branch": self.month_branch,
            "day_stem": self.day_stem,
            "day_branch": self.day_branch,
            "hour_stem": self.hour_stem,
            "hour_branch": self.hour_branch,
            "gender": self.gender,
            "birth_year": str(self.birth_year or ""),
        }
        if self.api_payload:
            out["_api_payload"] = self.api_payload
        return out

    def pillars_text(self) -> str:
        return (
            f"{self.year_stem}{self.year_branch} "
            f"{self.month_stem}{self.month_branch} "
            f"{self.day_stem}{self.day_branch} "
            f"{self.hour_stem}{self.hour_branch}"
        )


def _idx(seq, ch: str) -> int:
    try:
        return seq.index(ch)
    except ValueError:
        return 0


def compute_dayun(
    year_stem: str,
    month_stem: str,
    month_branch: str,
    gender: str,
    birth_year: int,
    start_age: float = 5.0,
    n: int = 10,
) -> Tuple[str, float, list]:
    """
    대운 계산.
    연간 양 + 남 / 연간 음 + 여 → 순행
    연간 양 + 여 / 연간 음 + 남 → 역행
    월주부터 순/역으로 10개.
    start_age 는 절기 기준 근사(기본 5세). 실제 앱에서는 절입일 보정 가능.
    """
    g = (gender or "남").strip()
    is_male = g in ("남", "男", "male", "M", "m")
    yang = year_stem in YANG_STEMS
    forward = (yang and is_male) or ((not yang) and (not is_male))
    direction = "순행" if forward else "역행"
    step = 1 if forward else -1

    si = _idx(STEMS, month_stem)
    bi = _idx(BRANCHES, month_branch)
    out = []
    age0 = max(0.0, float(start_age))
    for i in range(n):
        si = (si + step) % 10
        bi = (bi + step) % 12
        gz = STEMS[si] + BRANCHES[bi]
        a0 = age0 + i * 10
        a1 = a0 + 9
        y0 = birth_year + int(a0)
        y1 = birth_year + int(a1)
        out.append({
            "ganzhi": gz,
            "start_age": int(a0),
            "end_age": int(a1),
            "start_year": y0,
            "end_year": y1,
        })
    return direction, age0, out


def compute_sewoon(birth_year: int, center_year: Optional[int] = None, span: int = 5) -> list:
    """세운: 출생년 기준 60갑자 연주 (center 주변)."""
    if center_year is None:
        center_year = datetime.now().year
    # 1984 = 甲子
    base = 1984
    out = []
    for y in range(center_year - span, center_year + span + 1):
        i = (y - base) % 60
        gz = STEMS[i % 10] + BRANCHES[i % 12]
        out.append({"year": y, "ganzhi": gz, "current": y == center_year})
    return out


def compute_wolwoon_ilwoon(
    day_stem: str, ref: Optional[datetime] = None
) -> Tuple[str, str]:
    """월운·일운 간단 표기 (당월/당일 간지 근사)."""
    ref = ref or datetime.now()
    # 월주 근사: 절기 무시하고 양력 월 기준 (표시용)
    # 1998-02 ≈ 戊寅 근처 — 정확한 절기는 엔진 의존. 여기서는 일진 중심.
    base_day = datetime(1900, 1, 1)  # 甲戌 근처 보정용 고정점
    delta = (ref.date() - base_day.date()).days
    # 1900-01-01 = 甲戌 (index stem 0? 실제 甲戌: 甲=0, 戌=10)
    # 검증된 고정: 1984-02-02 입춘 근처 등 복잡 → 단순 day cycle
    day_i = (delta + 10) % 60  # 오프셋 튜닝 여지
    il = STEMS[day_i % 10] + BRANCHES[day_i % 12]
    # 월: 연초 인덱스에서 월 진행 (거친 근사)
    month_i = (ref.year * 12 + ref.month) % 60
    wol = STEMS[month_i % 10] + BRANCHES[month_i % 12]
    return wol, il



def resolve_location(country: str, city: str) -> Tuple[str, float, str]:
    """Returns (timezone, longitude, label)."""
    city_key = (city or "").strip()
    country_key = (country or "").strip()

    if city_key in CITY_DB:
        tz, lon, label = CITY_DB[city_key]
        return tz, lon, label

    # case-insensitive city
    for k, v in CITY_DB.items():
        if k.lower() == city_key.lower():
            return v[0], v[1], v[2]

    # country default
    ck = country_key.lower()
    default_city = COUNTRY_DEFAULT_CITY.get(country_key) or COUNTRY_DEFAULT_CITY.get(ck)
    if default_city and default_city in CITY_DB:
        tz, lon, label = CITY_DB[default_city]
        return tz, lon, f"{label}(국가 기본)"

    # fallback Seoul
    return "Asia/Seoul", 126.98, "서울(기본)"


def true_solar_offset_minutes(longitude: float, tz_name: str) -> float:
    """
    진태양시 보정(간단 버전): 경도 시차만 반영.
    (균시차 equation of time 은 날짜별로 ±16분 — 필요 시 확장)
    한국은 표준자오선 135E 대비 실제 경도 차이.
    """
    std = TZ_STANDARD_MERIDIAN.get(tz_name)
    if std is None:
        # timezone offset hours * 15
        try:
            dt = datetime.now(ZoneInfo(tz_name))
            offset_h = dt.utcoffset().total_seconds() / 3600
            std = offset_h * 15.0
        except Exception:
            std = 135.0
    # 경도 1도 ≈ 4분. 동쪽(+)이면 시계가 더 빨름 → 지방태양시는 표준시보다 늦을 수 있음
    # true solar local ≈ clock + 4min*(lon - std_meridian)
    return 4.0 * (longitude - std)


def _lunar_to_solar(year: int, month: int, day: int, is_leap: bool) -> Tuple[int, int, int]:
    """음력 → 양력. lunardate / zhdate / lunarcalendar 순 시도."""
    # 1) lunardate
    try:
        from lunardate import LunarDate
        ld = LunarDate(year, month, day, is_leap)
        sd = ld.toSolarDate()
        return sd.year, sd.month, sd.day
    except Exception:
        pass
    # 2) zhdate
    try:
        from zhdate import ZhDate
        z = ZhDate(year, month, day, leap_month=is_leap)
        sd = z.to_datetime()
        return sd.year, sd.month, sd.day
    except Exception:
        pass
    # 3) sxtwl (Chinese calendar lib often used with Bazi)
    try:
        import sxtwl
        # sxtwl: fromLunar(year, month, day, isLeap)
        d = sxtwl.fromLunar(year, month, day, is_leap)
        return d.getSolarYear(), d.getSolarMonth(), d.getSolarDay()
    except Exception:
        pass
    raise RuntimeError(
        "음력 변환 라이브러리가 없습니다. pip install lunardate 후 다시 시도하세요."
    )


def _calc_with_sajupy(
    y: int, m: int, d: int, hour: int, minute: int, city_label: str
) -> Dict[str, Any]:
    from sajupy import calculate_saju
    # sajupy API variants
    try:
        r = calculate_saju(
            year=y, month=m, day=d, hour=hour, minute=minute,
            city=city_label, use_solar_time=False,
        )
    except TypeError:
        r = calculate_saju(y, m, d, hour, minute)
    return r


def _pillars_from_result(r: Dict[str, Any]) -> Tuple[str, str, str, str, str, str, str, str]:
    def g(*keys, default="?"):
        for k in keys:
            if k in r and r[k]:
                return str(r[k])
        return default

    ys = g("year_stem", "year_gan", "년간")
    yb = g("year_branch", "year_zhi", "년지")
    ms = g("month_stem", "month_gan", "월간")
    mb = g("month_branch", "month_zhi", "월지")
    ds = g("day_stem", "day_gan", "일간")
    db = g("day_branch", "day_zhi", "일지")
    hs = g("hour_stem", "time_stem", "hour_gan", "시간")
    hb = g("hour_branch", "time_branch", "hour_zhi", "시지")

    # combined pillars like "甲子"
    if ys == "?" and "year" in r:
        p = str(r["year"])
        if len(p) >= 2:
            ys, yb = p[0], p[1]
    if ms == "?" and "month" in r:
        p = str(r["month"])
        if len(p) >= 2:
            ms, mb = p[0], p[1]
    if ds == "?" and "day" in r:
        p = str(r["day"])
        if len(p) >= 2:
            ds, db = p[0], p[1]
    if hs == "?" and "hour" in r:
        p = str(r["hour"])
        if len(p) >= 2:
            hs, hb = p[0], p[1]

    return ys, yb, ms, mb, ds, db, hs, hb



def _hanja_stem_branch(gan_ji) -> tuple:
    """korean_saju GanJi → (천간, 지지) 한자."""
    try:
        h = getattr(gan_ji, "hanja", None)
        if h and len(str(h)) >= 2:
            h = str(h)
            return h[0], h[1]
    except Exception:
        pass
    import re
    m = re.search(r"([甲乙丙丁戊己庚辛壬癸])([子丑寅卯辰巳午未申酉戌亥])", str(gan_ji))
    if m:
        return m.group(1), m.group(2)
    return "?", "?"


def _try_korean_saju(inp: BirthInput, y: int, m: int, d: int, hour: int, minute: int, lon: float, loc_label: str) -> Optional[Dict[str, Any]]:
    """korean-saju 팩트 계산. 실패 시 None."""
    try:
        from korean_saju import Saju, SajuAnalysis, load_bundled_data, Daewoon, Sewoon, Gender
    except Exception:
        return None
    try:
        _, solar_terms = load_bundled_data()
        kst = datetime(y, m, d, int(hour), int(minute or 0))
        saju = Saju.from_birth(
            kst_moment=kst,
            solar_terms=solar_terms,
            longitude=float(lon) if lon else 126.9784,
            hour_known=True,
            yaja_si_separated=True,
        )
        ys, yb = _hanja_stem_branch(saju.year_pillar)
        ms, mb = _hanja_stem_branch(saju.month_pillar)
        ds, db = _hanja_stem_branch(saju.day_pillar)
        hs, hb = _hanja_stem_branch(saju.hour_pillar)
        g_raw = (inp.gender or "").strip()
        gender = Gender.FEMALE if (g_raw.startswith("여") or str(g_raw).lower().startswith("f")) else Gender.MALE
        dw = Daewoon.compute(saju=saju, gender=gender, solar_terms=solar_terms, count=10)
        dayun = []
        for e in dw.entries:
            gs, gb = _hanja_stem_branch(e.gan_ji)
            age0 = int(getattr(e, "start_age", 0) or 0)
            dayun.append({
                "ganzhi": gs + gb,
                "start_age": age0,
                "end_age": age0 + 9,
                "start_year": y + age0,
                "end_year": y + age0 + 9,
            })
        cy = datetime.now().year
        se_list = Sewoon.compute(
            saju=saju, solar_terms=solar_terms,
            center_year=cy, years_back=1, years_forward=6,
        )
        sewoon = []
        for e in se_list:
            gs, gb = _hanja_stem_branch(e.gan_ji)
            sewoon.append({"year": int(e.year), "ganzhi": gs + gb, "current": int(e.year) == cy})
        yong_txt = ""
        try:
            yong_txt = str(SajuAnalysis(saju).yongsin or "")
        except Exception:
            pass
        return {
            "year_stem": ys, "year_branch": yb,
            "month_stem": ms, "month_branch": mb,
            "day_stem": ds, "day_branch": db,
            "hour_stem": hs, "hour_branch": hb,
            "dayun": dayun,
            "sewoon": sewoon,
            "yongsin_lib": yong_txt,
            "engine": "korean-saju",
        }
    except Exception as ex:
        # 디버그용: 호출부 note에 남기지 않고 다음 엔진으로
        return None


def calculate_chart(inp: BirthInput) -> ChartResult:
    """메인 계산 함수."""
    calendar = (inp.calendar or "solar").lower()
    if calendar in ("음력", "lunar", "lunisolar"):
        calendar = "lunar"
    else:
        calendar = "solar"

    y, m, d = inp.year, inp.month, inp.day
    note_parts = []

    if calendar == "lunar":
        y, m, d = _lunar_to_solar(inp.year, inp.month, inp.day, inp.is_leap_month)
        note_parts.append(f"음력 {inp.year}-{inp.month}-{inp.day} → 양력 {y}-{m}-{d}")

    tz_name, lon, loc_label = resolve_location(inp.country, inp.city)
    note_parts.append(f"출생지 {loc_label}")

    # local civil time
    try:
        tz = ZoneInfo(tz_name)
    except Exception:
        tz = ZoneInfo("Asia/Seoul")
        tz_name = "Asia/Seoul"

    local_dt = datetime(y, m, d, inp.hour, inp.minute, tzinfo=tz)

    # true solar time adjustment
    true_dt = None
    calc_hour, calc_minute = inp.hour, inp.minute
    if inp.use_true_solar_time:
        offset_min = true_solar_offset_minutes(lon, tz_name)
        true_dt = local_dt + timedelta(minutes=offset_min)
        calc_hour, calc_minute = true_dt.hour, true_dt.minute
        note_parts.append(f"진태양시 보정 {offset_min:+.1f}분")

    engine = "unknown"
    r: Dict[str, Any] = {}

    # Engine -1: Saju API (키가 있을 때만 실시간 REST)
    try:
        from saju_ml.saju_api_client import get_api_key, fetch_chart_and_interpret
        if get_api_key():
            api = fetch_chart_and_interpret(
                y, m, d, calc_hour, calc_minute or 0,
                gender=inp.gender or "남", lang="ko",
            )
            if api.get("ok") and api.get("chart_dict"):
                r = api["chart_dict"]
                engine = "saju-api"
                note_parts.append("엔진=Saju API(실시간)")
                if api.get("yongsin") or r.get("yongsin"):
                    note_parts.append(str(api.get("yongsin") or r.get("yongsin")))
                # stash full payload for UI
                r["_api_payload"] = {k: v for k, v in api.items() if k not in ("chart_dict",)}
    except Exception as _api_ex:
        note_parts.append(f"Saju API 건너뜀: {_api_ex}")

    # Engine 0: korean-saju (KASI 절기·진태양·야자시)
    if engine == "unknown":
        ks = _try_korean_saju(inp, y, m, d, calc_hour, calc_minute, lon, loc_label)
        if ks:
            r = ks
            engine = "korean-saju"
            if ks.get("yongsin_lib"):
                note_parts.append(str(ks["yongsin_lib"]))
        else:
            # Engine 1: sajupy
            e1 = e2 = None
            try:
                r = _calc_with_sajupy(y, m, d, calc_hour, calc_minute, loc_label)
                engine = "sajupy"
            except Exception as ex1:
                e1 = ex1
                note_parts.append(f"sajupy 실패: {e1}")
                # Engine 2: lunar_python
                try:
                    from lunar_python import Lunar, Solar
                    solar = Solar.fromYmdHms(y, m, d, calc_hour, calc_minute, 0)
                    lunar = solar.getLunar()
                    ec = lunar.getEightChar()
                    r = {
                        "year_stem": ec.getYearGan(),
                        "year_branch": ec.getYearZhi(),
                        "month_stem": ec.getMonthGan(),
                        "month_branch": ec.getMonthZhi(),
                        "day_stem": ec.getDayGan(),
                        "day_branch": ec.getDayZhi(),
                        "hour_stem": ec.getTimeGan(),
                        "hour_branch": ec.getTimeZhi(),
                    }
                    engine = "lunar_python"
                except Exception as ex2:
                    e2 = ex2
                    raise RuntimeError(
                        "사주 계산 엔진을 사용할 수 없습니다.\n"
                        "pip install korean-saju  또는  pip install sajupy\n"
                        f"상세: {e1} / {e2}"
                    )

    ys, yb, ms, mb, ds, db, hs, hb = _pillars_from_result(r)

    gender = (inp.gender or "남").strip()
    if gender in ("여", "女", "female", "F", "f"):
        gender = "여"
    else:
        gender = "남"

    # 대운 시작 나이 근사: 절기까지 일수/3 (간단). 없으면 5세.
    start_age = 5.0
    try:
        # 생일 → 다음/이전 절기 대신 고정 근사 (추후 절입 테이블로 교체 가능)
        start_age = 4.0 + (inp.day % 7) * 0.3
    except Exception:
        pass

    # korean-saju가 대운·세운을 줬으면 우선 사용
    api_payload = r.get("_api_payload") if isinstance(r, dict) else None
    if engine in ("korean-saju", "saju-api") and r.get("dayun"):
        dayun = r["dayun"]
        sewoon = r.get("sewoon") or compute_sewoon(y, center_year=datetime.now().year, span=5)
        # API daeun direction
        direction = ""
        if engine == "saju-api" and isinstance(api_payload, dict):
            du = api_payload.get("daeun") or {}
            if isinstance(du, dict):
                direction = str(du.get("direction") or "")
        if not direction:
            direction = "순행" if engine == "korean-saju" else "API"
        age0 = float((dayun[0] or {}).get("start_age") or start_age) if dayun else start_age
    else:
        direction, age0, dayun = compute_dayun(
            ys, ms, mb, gender, y, start_age=start_age, n=10
        )
        sewoon = compute_sewoon(y, center_year=datetime.now().year, span=5)
    wol, il = compute_wolwoon_ilwoon(ds, true_dt or local_dt)
    note_parts.append(f"성별 {gender} · 대운 {direction} · 시작약 {age0:.1f}세 · 엔진 {engine}")

    return ChartResult(
        year_stem=ys,
        year_branch=yb,
        month_stem=ms,
        month_branch=mb,
        day_stem=ds,
        day_branch=db,
        hour_stem=hs,
        hour_branch=hb,
        day_master=ds,
        local_datetime=local_dt.isoformat(),
        true_solar_datetime=true_dt.isoformat() if true_dt else None,
        timezone=tz_name,
        longitude=lon,
        calendar_used=calendar,
        engine=engine,
        note=" | ".join(note_parts),
        gender=gender,
        birth_year=y,
        dayun=dayun,
        sewoon=sewoon,
        wolwoon=wol,
        ilwoon=il,
        dayun_direction=direction,
        dayun_start_age=age0,
        api_payload=r.get("_api_payload") if isinstance(r, dict) else None,
    )

