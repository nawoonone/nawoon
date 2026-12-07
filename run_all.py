# -*- coding: utf-8 -*-
"""
Saju ML - 원클릭 실행 (패키지 깨져도 동작)
  python run_all.py
  python run_all.py --force
"""
from __future__ import annotations

import sys
import os
import traceback
import json
import argparse
import importlib.util
from pathlib import Path
from datetime import datetime

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

BASE = Path(__file__).resolve().parent
os.chdir(BASE)
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

PKG = BASE / "saju_ml"
LOG_DIR = BASE / "logs"
RULES_DIR = BASE / "rules"
LOG_DIR.mkdir(exist_ok=True)
RULES_DIR.mkdir(exist_ok=True)
PKG.mkdir(parents=True, exist_ok=True)
init_py = PKG / "__init__.py"
if not init_py.exists():
    init_py.write_text("# saju_ml\n", encoding="utf-8")


def log(msg: str) -> None:
    print(msg, flush=True)


def load_module(name: str, file_path: Path):
    """파일 경로로 모듈 강제 로드"""
    spec = importlib.util.spec_from_file_location(name, str(file_path))
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {file_path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def ensure_package_importable() -> None:
    """saju_ml 패키지 import 가능하게 준비"""
    required = [
        "feature_engineer.py",
        "occupation_mapper.py",
        "pattern_miner.py",
        "rule_extractor.py",
        "rule_store.py",
        "validator.py",
        "run_pipeline.py",
    ]
    missing = [f for f in required if not (PKG / f).exists()]
    if missing:
        raise FileNotFoundError(
            "saju_ml 폴더에 파일이 없습니다: " + ", ".join(missing) +
            f"\n경로: {PKG}"
        )
    if str(BASE) not in sys.path:
        sys.path.insert(0, str(BASE))
    # 하위 모듈을 미리 파일로 등록 (namespace 깨짐 방지)
    load_module("saju_ml", PKG / "__init__.py")
    for fname in required:
        modname = "saju_ml." + fname.replace(".py", "")
        if modname not in sys.modules:
            load_module(modname, PKG / fname)


def rules_done() -> bool:
    return (RULES_DIR / "pipeline_summary.json").exists() and (
        RULES_DIR / "chi_square.json"
    ).exists()


def check_env() -> bool:
    log("=" * 60)
    log("STEP 0. Environment")
    log("=" * 60)
    log(f"Python: {sys.version.split()[0]}")
    log(f"BASE: {BASE}")
    log(f"PKG:  {PKG}")
    ok = True
    for pkg, pipn in [
        ("pandas", "pandas"),
        ("pyarrow", "pyarrow"),
        ("sklearn", "scikit-learn"),
        ("mlxtend", "mlxtend"),
        ("scipy", "scipy"),
    ]:
        try:
            __import__(pkg)
            log(f"  OK {pkg}")
        except ImportError:
            log(f"  MISSING {pkg}  -> pip install {pipn}")
            ok = False
    return ok


def run_pipeline_safe() -> None:
    ensure_package_importable()
    # 직접 파일 로드로 main 실행
    mod = load_module("saju_ml.run_pipeline", PKG / "run_pipeline.py")
    mod.main()


def summarize() -> None:
    log("\n" + "=" * 60)
    log("SUMMARY")
    log("=" * 60)
    for name in [
        "association_rules.json",
        "decision_tree_rules.json",
        "feature_importance.json",
        "chi_square.json",
        "pipeline_summary.json",
    ]:
        p = RULES_DIR / name
        log(f"  {'OK' if p.exists() else '--'} {name}" + (f" ({p.stat().st_size}b)" if p.exists() else ""))
    sp = RULES_DIR / "pipeline_summary.json"
    if sp.exists():
        s = json.loads(sp.read_text(encoding="utf-8"))
        log(f"\n  rows: {s.get('total_rows', 0)}")
        log(f"  rules: {s.get('association_rules_count', 0)}")
        log(f"  tree CV: {s.get('tree_cv_accuracy')}")
        log(f"  rf CV: {s.get('rf_cv_accuracy')}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    args, _ = parser.parse_known_args()

    log("\n*** Saju ML ***\n")
    if not check_env():
        log("\npip install -r requirements.txt 후 다시 실행")
        return

    if rules_done() and not args.force:
        log("\n이미 학습 결과가 있습니다 (rules/). 재학습 생략.")
        log("  앱:     streamlit run app.py")
        log("  재학습: python run_all.py --force")
        summarize()
        log("\nDONE (cached)")
        return

    data = BASE / "data" / "raw" / "hf_public_figures" / "train.parquet"
    if not data.exists():
        log(f"[ERROR] 데이터 없음: {data}")
        return
    log(f"Data OK: {data}")

    log("\n" + "=" * 60)
    log("STEP 1. ML pipeline")
    log("=" * 60)
    try:
        run_pipeline_safe()
        summarize()
        log("\nDONE")
        log("Next: streamlit run app.py")
    except Exception as e:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        err = LOG_DIR / f"error_{ts}.log"
        err.write_text(traceback.format_exc(), encoding="utf-8")
        log(f"[ERROR] {e}")
        log(f"log: {err}")


if __name__ == "__main__":
    main()
