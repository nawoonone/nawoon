# -*- coding: utf-8 -*-
"""전체 학습 파이프라인"""
from __future__ import annotations

import sys
import json
import importlib.util
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PKG_DIR = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _get_mods():
    try:
        from saju_ml.feature_engineer import extract_features
        from saju_ml.occupation_mapper import categorize_dataframe
        from saju_ml.pattern_miner import mine_rules, rules_to_json
        from saju_ml.rule_extractor import extract_tree_rules
        from saju_ml.validator import chi_square_tests
        return extract_features, categorize_dataframe, mine_rules, rules_to_json, extract_tree_rules, chi_square_tests
    except Exception:
        fe = _load("saju_ml.feature_engineer", PKG_DIR / "feature_engineer.py")
        om = _load("saju_ml.occupation_mapper", PKG_DIR / "occupation_mapper.py")
        pm = _load("saju_ml.pattern_miner", PKG_DIR / "pattern_miner.py")
        re = _load("saju_ml.rule_extractor", PKG_DIR / "rule_extractor.py")
        va = _load("saju_ml.validator", PKG_DIR / "validator.py")
        return (
            fe.extract_features,
            om.categorize_dataframe,
            pm.mine_rules,
            pm.rules_to_json,
            re.extract_tree_rules,
            va.chi_square_tests,
        )


DATA_PATH = PROJECT_ROOT / "data" / "raw" / "hf_public_figures" / "train.parquet"
RULES_DIR = PROJECT_ROOT / "rules"


def main():
    extract_features, categorize_dataframe, mine_rules, rules_to_json, extract_tree_rules, chi_square_tests = _get_mods()

    print("=" * 60)
    print("Saju ML Pipeline")
    print("=" * 60)

    if not DATA_PATH.exists():
        print(f"[ERROR] data not found: {DATA_PATH}")
        return

    df_raw = pd.read_parquet(DATA_PATH)
    print(f"[OK] raw rows: {len(df_raw):,}")

    df = categorize_dataframe(df_raw)
    print(f"[OK] after occupation filter: {len(df):,}")
    print(df["직업_카테고리"].value_counts().to_string())

    print("\n[ ] feature extraction...")
    features = []
    for _, row in df.iterrows():
        try:
            f = extract_features(row.to_dict(), include_hour=False)
            f["직업_카테고리"] = row["직업_카테고리"]
            features.append(f)
        except Exception:
            continue
    df_feat = pd.DataFrame(features)
    print(f"[OK] features: {len(df_feat):,} x {len(df_feat.columns)}")

    print("\n[ ] association rules (Apriori)...")
    rules = mine_rules(df_feat, min_support=0.003, min_confidence=0.3, min_lift=1.1, max_len=3)
    n_rules = 0 if rules is None else len(rules)
    print(f"[OK] rules found: {n_rules}")
    rules_to_json(rules if rules is not None else pd.DataFrame(), RULES_DIR / "association_rules.json", top_n=500)
    if n_rules:
        print("   top 5:")
        for _, r in rules.head(5).iterrows():
            ants = " + ".join(sorted(str(x) for x in r["antecedents"]))
            cons = " + ".join(sorted(str(x) for x in r["consequents"]))
            print(f"   - {ants} -> {cons}  (lift={r['lift']:.2f}, conf={r['confidence']:.2f})")

    print("\n[ ] decision tree...")
    tree_result = extract_tree_rules(df_feat, max_depth=5, min_samples_leaf=100, out_dir=RULES_DIR)
    print(f"[OK] tree CV: {tree_result['tree_cv_mean']:.3f}  rf CV: {tree_result['rf_cv_mean']:.3f}")
    print(f"   rules: {tree_result['rules_count']}")
    for name, imp in tree_result["top_features"][:5]:
        print(f"   - {name}: {imp:.4f}")

    print("\n[ ] chi-square...")
    chi_results = chi_square_tests(df_feat, RULES_DIR / "chi_square.json")
    for col, res in chi_results.items():
        sig = "p<0.01" if res["significant_p01"] else ("p<0.05" if res["significant_p05"] else "ns")
        print(f"   - {col}: chi2={res['chi2']}, V={res['cramers_v']} ({sig})")

    summary = {
        "total_rows": len(df),
        "features": len(df_feat.columns),
        "occupation_categories": df["직업_카테고리"].value_counts().to_dict(),
        "association_rules_count": n_rules,
        "tree_cv_accuracy": round(tree_result["tree_cv_mean"], 4),
        "rf_cv_accuracy": round(tree_result["rf_cv_mean"], 4),
        "chi_square": chi_results,
    }
    RULES_DIR.mkdir(parents=True, exist_ok=True)
    with open(RULES_DIR / "pipeline_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 60)
    print(f"[DONE] results in {RULES_DIR}/")
    print("=" * 60)


if __name__ == "__main__":
    main()
