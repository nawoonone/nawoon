"""
mlxtend Apriori로 사주 특성 <-> 직업 카테고리 연관규칙 발견.
"""
import json
from pathlib import Path
from typing import List

import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules
from mlxtend.preprocessing import TransactionEncoder

SHISHEN_LIST = ["비견", "겁재", "식신", "상관", "편재", "정재", "편관", "정관", "편인", "정인"]
ELEMENTS = ["목", "화", "토", "금", "수"]


def row_to_items(row: dict, include_occupation: bool = True) -> List[str]:
    items = [
        f"일간={row['일간']}",
        f"일간오행={row['일간_오행']}",
        f"강약={row['강약']}",
        f"계절={row['계절']}",
        f"월지={row['월지']}",
    ]
    for e in ELEMENTS:
        v = row[e]
        if v == 0:
            items.append(f"{e}_없음")
        elif v == 1:
            items.append(f"{e}_1")
        elif v >= 3:
            items.append(f"{e}_3+")
        else:
            items.append(f"{e}_2")
    for s in SHISHEN_LIST:
        if row[s] >= 1:
            items.append(f"{s}_있음")
        if row[s] >= 2:
            items.append(f"{s}_2+")
    for k in ["충", "합", "형"]:
        if row[k] >= 1:
            items.append(f"{k}_있음")
    if include_occupation:
        items.append(f"직업={row['직업_카테고리']}")
    return items


def mine_rules(
    df: pd.DataFrame,
    min_support: float = 0.003,
    min_confidence: float = 0.3,
    min_lift: float = 1.1,
    max_len: int = 3,
) -> pd.DataFrame:
    empty = pd.DataFrame()
    transactions = [row_to_items(row) for _, row in df.iterrows()]
    te = TransactionEncoder()
    te_ary = te.fit(transactions).transform(transactions)
    df_te = pd.DataFrame(te_ary, columns=te.columns_)

    frequent = apriori(
        df_te, min_support=min_support, use_colnames=True,
        max_len=max_len, low_memory=False,
    )
    if frequent is None or frequent.empty:
        print("   [WARN] no frequent itemsets")
        return empty

    try:
        rules = association_rules(frequent, metric="lift", min_threshold=min_lift)
    except Exception as e:
        print(f"   [WARN] association_rules failed: {e}")
        return empty

    if rules is None or len(rules) == 0:
        print("   [WARN] no rules at lift threshold; retry confidence")
        try:
            rules = association_rules(frequent, metric="confidence", min_threshold=min_confidence)
        except Exception as e2:
            print(f"   [WARN] retry failed: {e2}")
            return empty
        if rules is None or len(rules) == 0:
            return empty

    col_map = {}
    for c in list(rules.columns):
        c2 = str(c).replace(" ", "_").lower()
        if c2 != c:
            col_map[c] = c2
    if col_map:
        rules = rules.rename(columns=col_map)

    need = ["antecedents", "consequents", "support", "confidence", "lift"]
    for col in need:
        if col not in rules.columns:
            print(f"   [WARN] missing column: {col} cols={list(rules.columns)}")
            return empty

    rules = rules[rules["confidence"] >= min_confidence].copy()
    if len(rules) == 0:
        print("   [WARN] no rules after confidence filter")
        return empty

    def _has_job(x):
        try:
            return any("직업=" in str(item) for item in x)
        except Exception:
            return False

    def _no_job(x):
        try:
            return not any("직업=" in str(item) for item in x)
        except Exception:
            return False

    rules = rules[rules["consequents"].apply(_has_job)].copy()
    if len(rules) == 0:
        print("   [WARN] no occupation-related rules")
        return empty

    rules = rules[rules["antecedents"].apply(_no_job)].copy()
    if len(rules) == 0:
        print("   [WARN] no valid rules")
        return empty

    return rules.sort_values(["lift", "confidence"], ascending=False).reset_index(drop=True)


def rules_to_json(rules: pd.DataFrame, out_path: Path, top_n: int = 500) -> List[dict]:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if rules is None or len(rules) == 0:
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump([], f, ensure_ascii=False, indent=2)
        return []
    n_total = 39494
    records = []
    for _, r in rules.head(top_n).iterrows():
        ant_sup = float(r.get("antecedent_support", r.get("antecedent support", 0)) or 0)
        con_sup = float(r.get("consequent_support", r.get("consequent support", 0)) or 0)
        conv = r.get("conviction", 0) or 0
        try:
            conv_f = 9999.0 if conv == float("inf") else float(conv)
        except Exception:
            conv_f = 0.0
        records.append({
            "antecedents": sorted([str(x) for x in r["antecedents"]]),
            "consequents": sorted([str(x) for x in r["consequents"]]),
            "support": round(float(r["support"]), 4),
            "confidence": round(float(r["confidence"]), 4),
            "lift": round(float(r["lift"]), 4),
            "leverage": round(float(r.get("leverage", 0) or 0), 4),
            "conviction": round(conv_f, 4),
            "count_antecedent": int(round(ant_sup * n_total)),
            "count_consequent": int(round(con_sup * n_total)),
        })
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)
    return records
