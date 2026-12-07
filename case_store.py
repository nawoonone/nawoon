# -*- coding: utf-8 -*-
"""
실전 사례 로드 + 유사도 검색
- BaziQA contest charts (명식·대운)
- celebrity50_zh.json (감정/재물/사업/건강/육친 실생애 이벤트)
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

PROJECT = Path(__file__).resolve().parent.parent
CASE_DIRS = [
    PROJECT / "data" / "cases",
    PROJECT / "data" / "cases" / "baziqa",
    PROJECT / "data" / "cases" / "baziqa" / "charts",
    PROJECT / "data" / "raw" / "baziqa",
]
CELEB_PATHS = [
    PROJECT / "data" / "cases" / "baziqa" / "celebrity50_zh.json",
    PROJECT / "data" / "cases" / "celebrity50_zh.json",
]

SHISHEN_ZH2KO = {
    "比肩": "비견", "劫财": "겁재", "食神": "식신", "伤官": "상관",
    "偏财": "편재", "正财": "정재", "七杀": "편관", "偏官": "편관",
    "正官": "정관", "偏印": "편인", "正印": "정인", "日主": "일간",
}
STEM_EL = {
    "甲": "목", "乙": "목", "丙": "화", "丁": "화", "戊": "토",
    "己": "토", "庚": "금", "辛": "금", "壬": "수", "癸": "수",
}
CAT_KO = {
    "感情": "감정·결혼",
    "财富": "재물·자산",
    "事业": "사업·직업",
    "健康": "건강",
    "六亲": "육친·가족",
}


def _split_gz(gz: str) -> Tuple[str, str]:
    gz = (gz or "").strip()
    if len(gz) >= 2:
        return gz[0], gz[1]
    return "?", "?"


def _case_vector(pillars: dict) -> Dict[str, Any]:
    out = {}
    for key in ("year", "month", "day", "hour"):
        node = pillars.get(key) or {}
        gz = node.get("ganzhi") or ""
        s, b = _split_gz(gz)
        out[f"{key}_stem"] = s
        out[f"{key}_branch"] = b
    out["day_master"] = out.get("day_stem", "?")
    out["day_el"] = STEM_EL.get(out["day_master"], "?")
    sh_set = set()
    for key in ("year", "month", "day", "hour"):
        node = pillars.get(key) or {}
        zh = node.get("gan_shishen") or ""
        ko = SHISHEN_ZH2KO.get(zh)
        if ko and ko != "일간":
            sh_set.add(ko)
        for cg in node.get("zhi_canggan") or []:
            ko2 = SHISHEN_ZH2KO.get(cg.get("shishen", ""))
            if ko2 and ko2 != "일간":
                sh_set.add(ko2)
    out["shishen"] = sh_set
    return out


def _row_vector(row: dict) -> Dict[str, Any]:
    out = {
        "year_stem": row.get("year_stem") or "?",
        "year_branch": row.get("year_branch") or "?",
        "month_stem": row.get("month_stem") or "?",
        "month_branch": row.get("month_branch") or "?",
        "day_stem": row.get("day_stem") or "?",
        "day_branch": row.get("day_branch") or "?",
        "hour_stem": row.get("hour_stem") or "?",
        "hour_branch": row.get("hour_branch") or "?",
    }
    out["day_master"] = out["day_stem"]
    out["day_el"] = STEM_EL.get(out["day_master"], "?")
    out["shishen"] = set()
    return out


def _feat_vector(feats: dict, row: Optional[dict] = None) -> Dict[str, Any]:
    row = row or {}
    out = {
        "year_stem": row.get("year_stem") or "?",
        "year_branch": row.get("year_branch") or "?",
        "month_stem": row.get("month_stem") or "?",
        "month_branch": row.get("month_branch") or feats.get("월지") or "?",
        "day_stem": row.get("day_stem") or feats.get("일간") or "?",
        "day_branch": row.get("day_branch") or "?",
        "hour_stem": row.get("hour_stem") or "?",
        "hour_branch": row.get("hour_branch") or "?",
        "day_master": feats.get("일간") or row.get("day_stem") or "?",
        "day_el": feats.get("일간_오행") or "?",
        "shishen": set(),
    }
    for k in ["비견", "겁재", "식신", "상관", "편재", "정재", "편관", "정관", "편인", "정인"]:
        if int(feats.get(k, 0) or 0) >= 1:
            out["shishen"].add(k)
    return out


def similarity(a: Dict[str, Any], b: Dict[str, Any]) -> float:
    score = 0.0
    wsum = 0.0

    def add(cond: bool, w: float):
        nonlocal score, wsum
        wsum += w
        if cond:
            score += w

    add(a.get("day_master") == b.get("day_master"), 3.0)
    add(a.get("day_el") == b.get("day_el"), 1.5)
    add(a.get("day_branch") == b.get("day_branch"), 2.0)
    add(a.get("month_branch") == b.get("month_branch"), 2.5)
    add(a.get("month_stem") == b.get("month_stem"), 1.0)
    add(a.get("year_branch") == b.get("year_branch"), 0.8)
    add(a.get("hour_branch") == b.get("hour_branch"), 0.8)
    sa, sb = a.get("shishen") or set(), b.get("shishen") or set()
    if sa or sb:
        inter = len(sa & sb)
        union = len(sa | sb) or 1
        score += 2.0 * (inter / union)
        wsum += 2.0
    return score / wsum if wsum else 0.0


def _summarize_life(categories: dict) -> Dict[str, List[str]]:
    """중문 생애 이벤트를 카테고리별 핵심 bullet (최대 4) 로."""
    out: Dict[str, List[str]] = {}
    for zh, items in (categories or {}).items():
        ko = CAT_KO.get(zh, zh)
        bullets = []
        for t in items or []:
            t = re.sub(r"（知识库[^）]*）", "", str(t))
            t = re.sub(r"\(지식[^)]*\)", "", t)
            t = t.strip()
            if len(t) > 12:
                bullets.append(t[:220])
            if len(bullets) >= 4:
                break
        if bullets:
            out[ko] = bullets
    return out


def _life_one_liner(life: Dict[str, List[str]]) -> str:
    parts = []
    for k in ["사업·직업", "감정·결혼", "재물·자산", "건강", "육친·가족"]:
        if k in life and life[k]:
            parts.append(f"{k}: {life[k][0][:80]}")
    return " / ".join(parts[:3])


STEMS = list("甲乙丙丁戊己庚辛壬癸")
BRANCHES = list("子丑寅卯辰巳午未申酉戌亥")


def _pure_pillars(y: int, m: int, d: int, hour: int) -> dict:
    """엔진 없이 양력 근사 사주 (절기 보정 없는 표시·유사도용)."""
    # 연주: 입춘 이전이면 전년 처리 생략(근사) — 1984=甲子
    yi = (y - 1984) % 60
    ys, yb = STEMS[yi % 10], BRANCHES[yi % 12]
    # 월주: 인월 시작 근사 (절기 무시)
    base = {0: 2, 5: 2, 1: 4, 6: 4, 2: 6, 7: 6, 3: 8, 8: 8, 4: 0, 9: 0}[yi % 10]
    # 양력 월→절기월 근사: 2월≈인 ... 사용 month-1
    mi = (m - 2) % 12
    if m == 1:
        mi = 11  # 축월 근사
    ms, mb = STEMS[(base + mi) % 10], BRANCHES[(2 + mi) % 12]
    # 일주: 1900-01-01 = 甲戌 근처 고정 오프셋
    from datetime import date
    delta = (date(y, m, d) - date(1900, 1, 1)).days
    di = (delta + 10) % 60
    ds, db = STEMS[di % 10], BRANCHES[di % 12]
    # 시주: 일간 기준 자시 시작
    day_stem_i = STEMS.index(ds)
    hour_branch_i = ((hour + 1) // 2) % 12
    stem_base = {0: 0, 5: 0, 1: 2, 6: 2, 2: 4, 7: 4, 3: 6, 8: 6, 4: 8, 9: 8}[day_stem_i]
    hs = STEMS[(stem_base + hour_branch_i) % 10]
    hb = BRANCHES[hour_branch_i]
    return {
        "year_stem": ys, "year_branch": yb,
        "month_stem": ms, "month_branch": mb,
        "day_stem": ds, "day_branch": db,
        "hour_stem": hs, "hour_branch": hb,
    }


def _calc_pillars_from_birth(profile: dict) -> Optional[dict]:
    """4GB 환경: 무거운 chart_calculator 호출 없이 순수 근사 사주만 사용."""
    birth = (profile or {}).get("birth") or {}
    y, m, d = birth.get("year"), birth.get("month"), birth.get("day")
    if not (y and m and d):
        return None
    hour = int(birth.get("hour") or 12)
    gender = (profile or {}).get("gender") or "male"
    g = "남" if str(gender).lower().startswith("m") else "여"
    pure = _pure_pillars(int(y), int(m), int(d), hour)
    pure["gender"] = g
    pure["dayun"] = []
    return pure



class CaseStore:
    """저메모리: JSON 사례만, 최대 MAX_CASES건, parquet/HF 미사용."""
    MAX_CASES = 180  # 4GB 노트북 안전 상한

    def __init__(self, dirs: Optional[List[Path]] = None):
        self.cases: List[Dict[str, Any]] = []
        self._load(dirs or CASE_DIRS)
        if len(self.cases) < self.MAX_CASES:
            self._load_celebrities()
        # 메모리 상한
        if len(self.cases) > self.MAX_CASES:
            # 생애기록 있는 사례 우선 유지
            life = [c for c in self.cases if c.get("life")]
            rest = [c for c in self.cases if not c.get("life")]
            self.cases = (life + rest)[: self.MAX_CASES]

    def _load(self, dirs: List[Path]):
        files: List[Path] = []
        for d in dirs:
            if d.is_dir():
                files.extend(sorted(d.glob("*.json")))
        seen = set()
        for fp in files:
            if fp.name == "celebrity50_zh.json":
                continue
            if fp.resolve() in seen:
                continue
            seen.add(fp.resolve())
            try:
                data = json.loads(fp.read_text(encoding="utf-8"))
            except Exception:
                continue
            charts = data.get("charts") if isinstance(data, dict) else None
            if not isinstance(charts, dict):
                continue
            contest = data.get("contest_id", fp.stem)
            for case_id, node in charts.items():
                chart = (node or {}).get("chart") or {}
                pillars = chart.get("pillars") or {}
                if not pillars:
                    continue
                if any(c["id"] == case_id for c in self.cases):
                    continue
                vec = _case_vector(pillars)
                gzs = []
                for k in ("year", "month", "day", "hour"):
                    gzs.append(((pillars.get(k) or {}).get("ganzhi") or "??"))
                dayun = chart.get("dayun") or []
                self.cases.append({
                    "id": case_id,
                    "kind": "contest",
                    "name": case_id,
                    "contest": contest,
                    "case_no": (node or {}).get("case_no"),
                    "gender": (node or {}).get("gender"),
                    "datetime": chart.get("datetime") or ((node.get("time") or {}).get("stated") or {}).get("datetime"),
                    "pillars_text": " ".join(gzs),
                    "day_master": chart.get("day_master") or vec.get("day_master"),
                    "dayun": dayun[:6],
                    "vector": vec,
                    "source_file": fp.name,
                    "life": {},  # 대회 데이터에는 생애 결과 없음
                    "life_line": "",
                })

    def _load_celebrities(self):
        path = None
        for p in CELEB_PATHS:
            if p.is_file():
                path = p
                break
        if not path:
            return
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return
        if not isinstance(data, list):
            return
        for person in data[:80]:  # 저메모리: 최대 80명
            if len(self.cases) >= self.MAX_CASES:
                break
            pid = person.get("person_id") or person.get("name") or ""
            if any(c["id"] == pid for c in self.cases):
                continue
            profile = person.get("profile") or {}
            life = _summarize_life(person.get("categories") or {})
            calc = _calc_pillars_from_birth(profile)
            if not calc:
                continue
            row = {k: calc[k] for k in (
                "year_stem", "year_branch", "month_stem", "month_branch",
                "day_stem", "day_branch", "hour_stem", "hour_branch",
            )}
            vec = _row_vector(row)
            gender = calc.get("gender") or profile.get("gender")
            self.cases.append({
                "id": pid,
                "kind": "celebrity",
                "name": person.get("name") or pid,
                "contest": "celebrity50",
                "case_no": None,
                "gender": gender,
                "datetime": (profile.get("birth") or {}).get("raw") or "",
                "pillars_text": calc.get("pillars_text") or "",
                "day_master": calc.get("day_stem"),
                "dayun": (calc.get("dayun") or [])[:6],
                "vector": vec,
                "source_file": path.name,
                "life": life,
                "life_line": _life_one_liner(life),
                "birth_place": (profile.get("birth") or {}).get("place") or "",
            })

    def search(self, feats: dict, row: Optional[dict] = None, top_k: int = 5,
               prefer_life: bool = True) -> List[Dict[str, Any]]:
        if not self.cases:
            return []
        qv = _feat_vector(feats, row)
        ranked = []
        for c in self.cases:
            sim = similarity(qv, c["vector"])
            ranked.append((sim, c))
        ranked.sort(key=lambda x: -x[0])

        def pack(sim, c):
            return {
                "id": c["id"],
                "kind": c.get("kind"),
                "name": c.get("name"),
                "contest": c["contest"],
                "gender": c["gender"],
                "datetime": c["datetime"],
                "pillars_text": c["pillars_text"],
                "day_master": c["day_master"],
                "dayun": c["dayun"],
                "similarity": round(sim, 3),
                "source_file": c["source_file"],
                "life": c.get("life") or {},
                "life_line": c.get("life_line") or "",
                "birth_place": c.get("birth_place") or "",
            }

        # 1) 생애기록 있는 유사 사례 우선 확보
        out = []
        if prefer_life:
            for sim, c in ranked:
                if sim < 0.18:
                    break
                if c.get("life"):
                    out.append(pack(sim, c))
                if len(out) >= min(3, top_k):
                    break
        # 2) 나머지 명식 유사 (대회 포함)
        for sim, c in ranked:
            if sim < 0.22:
                break
            if any(x["id"] == c["id"] for x in out):
                continue
            out.append(pack(sim, c))
            if len(out) >= top_k:
                break
        return out

    def summary(self) -> str:
        n_life = sum(1 for c in self.cases if c.get("life"))
        return f"사례 {len(self.cases)}건 로드 (생애기록 {n_life}건)"


_store: Optional[CaseStore] = None


def get_case_store() -> CaseStore:
    global _store
    if _store is None:
        _store = CaseStore()
    return _store
