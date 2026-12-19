"""Compare feature-set variants with the Kaggle-safe model zoo under repeated stratified CV (registry only).

python scripts/feature_cv.py [--repeats 4] [--models cox_ridge,cox_xgb,aft_xgb,et_mart]
"""
from __future__ import annotations

import argparse
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold

sys.path.insert(0, str(Path(__file__).parent))
from ensemble_cv import harrell_c, rk  # noqa: E402
from features import build_features, robust_columns, split_xy  # noqa: E402
from models_safe import MODELS  # noqa: E402

warnings.filterwarnings("ignore")


def variants(X: pd.DataFrame, base_cols: list[str]) -> dict[str, list[str]]:
    allc = robust_columns([c for c in X.columns if X[c].nunique(dropna=True) > 1 and c != "STUDYTYPE"])
    is_extra = lambda c: c not in base_cols  # noqa: E731
    hlg = lambda c: "HLG" in c  # noqa: E731
    soc = lambda c: "SOC_" in c and "n_distinct" not in c  # noqa: E731
    base = [c for c in allc if not is_extra(c)]
    extra = [c for c in allc if is_extra(c)]
    return {
        "V0 base": base,
        "V1 base-HLG": [c for c in base if not hlg(c)],
        "V2 base-HLG-SOC": [c for c in base if not hlg(c) and not soc(c)],
        "V3 V2+extras": [c for c in base if not hlg(c) and not soc(c)] + extra,
        "V4 base+extras": base + extra,
        "V5 V1+extras": [c for c in base if not hlg(c)] + extra,
        "V6 extras only": extra + [c for c in base if c in ("AGEGROUP", "STAGEBSL", "STAGEINIT", "META", "LOC", "HISTGRAD", "ETHNIC", "MENOSTAT")],
    }


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--repeats", type=int, default=4); ap.add_argument("--models", default="cox_ridge,cox_xgb,aft_xgb,et_mart")
    ap.add_argument("--only", default="")
    args = ap.parse_args(); names = args.models.split(",")
    Xb = build_features("train"); base_cols = list(Xb.columns)
    X, e, t = split_xy(build_features("train", extras=True))
    var = variants(X, base_cols)
    if args.only:
        var = {k: v for k, v in var.items() if k.split()[0] in args.only.split(",")}
    print({k: len(v) for k, v in var.items()})
    out = {}
    for vn, cols in var.items():
        oof = {m: np.zeros((args.repeats, len(X))) for m in names}
        for r in range(args.repeats):
            for tr, va in StratifiedKFold(5, shuffle=True, random_state=r).split(X, e):
                for m in names:
                    oof[m][r, va] = MODELS[m](X.iloc[tr][cols], t[tr], e[tr], X.iloc[va][cols], seed=r)
        per = {m: np.mean([harrell_c(t, e, oof[m][r]) for r in range(args.repeats)]) for m in names}
        bl = [harrell_c(t, e, np.mean([rk(oof[m][r]) for m in names], axis=0)) for r in range(args.repeats)]
        out[vn] = (per, np.array(bl))
        if len(out) > 1:
            ref = next(iter(out.values()))[1]; dd = np.array(bl) - ref
            print(f"    paired BLEND diff vs {next(iter(out))}: {dd.mean():+.4f} +- {dd.std(ddof=1) / np.sqrt(len(dd)):.4f} (se over {len(dd)} repeats)")
        print(f"{vn:18s} n={len(cols):3d} " + " ".join(f"{m}={v:.4f}" for m, v in per.items()) + f" | BLEND {np.mean(bl):.4f} +- {np.std(bl):.4f}", flush=True)


if __name__ == "__main__":
    main()
