"""
DecisionTree + RandomForest로 해석 가능한 규칙 추출.
연관규칙이 못 잡는 다중 특성 상호작용을 포착.
"""
import json
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.tree import DecisionTreeClassifier, export_text
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import cross_val_score, StratifiedKFold

SHISHEN_LIST = ["비견","겁재","식신","상관","편재","정재","편관","정관","편인","정인"]
ELEMENTS = ["목","화","토","금","수"]
FEATURE_COLS = (
    ["목","화","토","금","수"] + SHISHEN_LIST +
    ["양간수","충","합","형"]
)
CATEGORICAL_COLS = ["일간", "일간_오행", "강약", "계절", "월지"]


def build_feature_matrix(df: pd.DataFrame):
    """범주형 원-핫 + 수치형 결합"""
    X_num = df[FEATURE_COLS].astype(float).reset_index(drop=True)
    X_cat = pd.get_dummies(df[CATEGORICAL_COLS].reset_index(drop=True), prefix_sep="=")
    X = pd.concat([X_num, X_cat], axis=1)
    y_raw = df["직업_카테고리"].reset_index(drop=True)
    le = LabelEncoder()
    y = le.fit_transform(y_raw)
    return X, y, le


def extract_tree_rules(
    df: pd.DataFrame,
    max_depth: int = 5,
    min_samples_leaf: int = 100,
    out_dir: Path = Path("rules"),
) -> dict:
    """
    학습된 결정트리에서 IF-THEN 규칙을 추출하고 성능 지표 기록.
    """
    X, y, le = build_feature_matrix(df)

    # 1) 교차검증 성능
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    tree_cv = cross_val_score(
        DecisionTreeClassifier(max_depth=max_depth, min_samples_leaf=min_samples_leaf, random_state=42),
        X, y, cv=skf, scoring="balanced_accuracy"
    )
    rf_cv = cross_val_score(
        RandomForestClassifier(n_estimators=200, max_depth=8, min_samples_leaf=30, random_state=42, n_jobs=-1),
        X, y, cv=skf, scoring="balanced_accuracy"
    )

    # 2) 최종 모델 학습
    tree = DecisionTreeClassifier(max_depth=max_depth, min_samples_leaf=min_samples_leaf, random_state=42)
    tree.fit(X, y)

    rf = RandomForestClassifier(n_estimators=200, max_depth=8, min_samples_leaf=30, random_state=42, n_jobs=-1)
    rf.fit(X, y)

    # 3) 트리 규칙 (사람이 읽는 텍스트)
    tree_text = export_text(tree, feature_names=list(X.columns), max_depth=max_depth)

    # 4) 규칙 → 구조화된 JSON
    structured_rules = _traverse_tree(tree, X.columns.tolist(), le, X)

    # 5) 피처 중요도 (RandomForest)
    importance = dict(sorted(
        zip(X.columns, rf.feature_importances_),
        key=lambda kv: kv[1], reverse=True
    )[:30])

    out_dir.mkdir(parents=True, exist_ok=True)

    with open(out_dir / "decision_tree_rules.txt", "w", encoding="utf-8") as f:
        f.write(f"# Decision Tree (depth={max_depth}, leaf≥{min_samples_leaf})\n")
        f.write(f"# CV balanced accuracy: tree={tree_cv.mean():.3f}±{tree_cv.std():.3f}, "
                f"rf={rf_cv.mean():.3f}±{rf_cv.std():.3f}\n")
        f.write(f"# Classes: {list(le.classes_)}\n\n")
        f.write(tree_text)

    with open(out_dir / "decision_tree_rules.json", "w", encoding="utf-8") as f:
        json.dump(structured_rules, f, ensure_ascii=False, indent=2)

    with open(out_dir / "feature_importance.json", "w", encoding="utf-8") as f:
        json.dump({
            "cv_tree_mean": round(tree_cv.mean(), 4),
            "cv_tree_std": round(tree_cv.std(), 4),
            "cv_rf_mean": round(rf_cv.mean(), 4),
            "cv_rf_std": round(rf_cv.std(), 4),
            "importance_top30": {k: round(float(v), 5) for k, v in importance.items()},
        }, f, ensure_ascii=False, indent=2)

    return {
        "tree_cv_mean": tree_cv.mean(),
        "rf_cv_mean": rf_cv.mean(),
        "rules_count": len(structured_rules),
        "top_features": list(importance.items())[:10],
    }


def _traverse_tree(tree, feature_names, le, X) -> list:
    """결정트리 노드를 순회하며 IF-THEN 규칙 생성"""
    rules = []
    tree_ = tree.tree_
    n_samples_root = tree_.n_node_samples[0]

    def recurse(node_id, conditions):
        if tree_.feature[node_id] == -2:  # leaf
            value = tree_.value[node_id][0]
            class_idx = int(np.argmax(value))
            samples = int(tree_.n_node_samples[node_id])
            prob = float(value[class_idx] / samples) if samples > 0 else 0.0
            rules.append({
                "conditions": conditions.copy(),
                "conclusion": le.classes_[class_idx],
                "confidence": round(prob, 4),
                "samples": samples,
                "coverage": round(samples / n_samples_root, 4),
            })
            return

        feat_name = feature_names[tree_.feature[node_id]]
        threshold = tree_.threshold[node_id]
        left, right = tree_.children_left[node_id], tree_.children_right[node_id]

        # 이진 특성 (dummy=0/1) 은 <= 해석을 명확히
        if threshold < 1.0 and feat_name.split("=")[-1] in ["목","화","토","금","수", *SHISHEN_LIST]:
            cond_left = f"{feat_name} 없음"
            cond_right = f"{feat_name} 있음"
        else:
            cond_left = f"{feat_name} ≤ {threshold:.1f}"
            cond_right = f"{feat_name} > {threshold:.1f}"

        recurse(left, conditions + [cond_left])
        recurse(right, conditions + [cond_right])

    recurse(0, [])
    # 신뢰도 0.3 이상, 커버리지 0.5% 이상만 남김
    rules = [r for r in rules if r["confidence"] >= 0.3 and r["coverage"] >= 0.005]
    rules.sort(key=lambda r: (r["confidence"], r["coverage"]), reverse=True)
    return rules[:100]
