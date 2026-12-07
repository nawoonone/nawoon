"""
학습된 규칙을 로드하고, 사용자 질문에 맞는 규칙을 반환.
"""
import json
from pathlib import Path
from typing import List, Optional

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RULES_DIR = PROJECT_ROOT / "rules"


class RuleStore:
    def __init__(self, rules_dir: Optional[Path] = None):
        self.dir = Path(rules_dir) if rules_dir else DEFAULT_RULES_DIR
        raw = self._load("association_rules.json") or []
        # 4GB: 연관규칙 상한 (전체 스캔 비용 제한)
        self.association = raw[:500] if isinstance(raw, list) else []
        self.tree_rules = self._load("decision_tree_rules.json") or []
        self.importance = self._load("feature_importance.json") or {}
        self.chi_square = self._load("chi_square.json") or {}

    def _load(self, name: str):
        p = self.dir / name
        if not p.exists():
            return None
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)

    def query_by_saju(self, saju_features: dict, top_k: int = 5) -> List[dict]:
        items = self._saju_to_items(saju_features)
        scored = []
        for rule in self.association:
            ants = set(rule.get("antecedents", []))
            matches = ants & items
            if not matches:
                continue
            match_ratio = len(matches) / max(len(ants), 1)
            score = match_ratio * float(rule.get("lift", 1)) * float(rule.get("confidence", 0))
            scored.append((score, match_ratio, rule))
        scored.sort(key=lambda x: -x[0])
        results = []
        for score, ratio, rule in scored[:top_k]:
            results.append({
                **rule,
                "match_score": round(score, 3),
                "match_ratio": round(ratio, 3),
            })
        return results

    def _saju_to_items(self, f: dict) -> set:
        items = {
            f"일간={f.get('일간')}",
            f"일간오행={f.get('일간_오행')}",
            f"강약={f.get('강약')}",
            f"계절={f.get('계절')}",
            f"월지={f.get('월지')}",
        }
        for e in ["목", "화", "토", "금", "수"]:
            v = f.get(e, 0)
            if v == 0:
                items.add(f"{e}_없음")
            elif v == 1:
                items.add(f"{e}_1")
            elif v >= 3:
                items.add(f"{e}_3+")
            else:
                items.add(f"{e}_2")
        for s in ["비견", "겁재", "식신", "상관", "편재", "정재", "편관", "정관", "편인", "정인"]:
            v = f.get(s, 0)
            if v >= 1:
                items.add(f"{s}_있음")
            if v >= 2:
                items.add(f"{s}_2+")
        for k in ["충", "합", "형"]:
            if f.get(k, 0) >= 1:
                items.add(f"{k}_있음")
        return items

    def format_for_llm(self, saju_features: dict, question: str = "") -> str:
        matched = self.query_by_saju(saju_features, top_k=5)
        if not matched:
            return "(일치하는 학습 규칙 없음 — 데이터 경향이 약하거나 규칙 파일이 비어 있습니다.)"
        lines = ["[데이터에서 학습된 연관규칙 — 공공인물 분석]"]
        for r in matched:
            ants = " + ".join(r.get("antecedents", []))
            cons = " + ".join(r.get("consequents", []))
            lines.append(
                f"• {ants} → {cons} "
                f"(신뢰도 {float(r.get('confidence', 0))*100:.0f}%, "
                f"리프트 {float(r.get('lift', 0)):.2f}, "
                f"매칭 {float(r.get('match_ratio', 0))*100:.0f}%)"
            )
        return "\n".join(lines)
