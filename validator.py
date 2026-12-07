"""
발견된 패턴의 통계적 유의성 검증.
카이제곱 검정으로 우연이 아님을 확인.
"""
import json
from pathlib import Path
import pandas as pd
from scipy.stats import chi2_contingency


def chi_square_tests(df: pd.DataFrame, out_path: Path) -> dict:
    """
    각 사주 특성 × 직업 카테고리 카이제곱 검정.
    p < 0.05 이면 통계적으로 유의미한 연관.
    """
    results = {}
    categorical_cols = ["일간", "일간_오행", "강약", "계절", "월지"]

    for col in categorical_cols:
        ct = pd.crosstab(df[col], df["직업_카테고리"])
        if ct.shape[0] < 2 or ct.shape[1] < 2:
            continue
        chi2, p, dof, expected = chi2_contingency(ct)
        n = ct.values.sum()
        # Cramér's V (연관 강도)
        v = (chi2 / (n * (min(ct.shape) - 1))) ** 0.5 if min(ct.shape) > 1 else 0
        results[col] = {
            "chi2": round(float(chi2), 3),
            "p_value": round(float(p), 6),
            "dof": int(dof),
            "cramers_v": round(float(v), 4),
            "significant_p05": bool(p < 0.05),
            "significant_p01": bool(p < 0.01),
            "n": int(n),
        }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    return results
