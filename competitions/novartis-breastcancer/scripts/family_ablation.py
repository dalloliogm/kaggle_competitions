"""Paired family ablation on the shipped (v5) feature set: drop one longitudinal family at a time (4-model rank blend, repeated registry CV).

python scripts/family_ablation.py [--repeats 6]
"""
from __future__ import annotations

import argparse
import sys
import warnings
from pathlib import Path

import numpy as np
from sklearn.model_selection import StratifiedKFold

sys.path.insert(0, str(Path(__file__).parent))
from ensemble_cv import harrell_c, rk  # noqa: E402
from features import build_features, hedge_columns, prune_sparse_families, robust_columns, split_xy  # noqa: E402
from models_safe import MODELS  # noqa: E402

warnings.filterwarnings("ignore")
USE = ["cox_ridge", "cox_xgb", "aft_xgb", "et_mart"]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--repeats", type=int, default=6); args = ap.parse_args()
    X, e, t = split_xy(build_features("train"))
    v5 = prune_sparse_families(robust_columns([c for c in X.columns if X[c].nunique(dropna=True) > 1 and c != "STUDYTYPE"]))
    core = hedge_columns(v5)
    drop = lambda cols, *pre: [c for c in cols if not c.startswith(pre)]  # noqa: E731
    sets = {"v5": v5, "v5 -ECG": drop(v5, "ECG_"), "v5 -QS": drop(v5, "QS1_", "QS2_"), "v5 -ECG-QS": drop(v5, "ECG_", "QS1_", "QS2_"),
            "core -ECG-QS": drop(core, "ECG_", "QS1_", "QS2_"), "core -ECG-QS-VS": drop(core, "ECG_", "QS1_", "QS2_", "VS_"),
            "core -ECG-QS-VS-ECOG": drop(core, "ECG_", "QS1_", "QS2_", "VS_", "ECOG_")}
    res = {}
    for fs, cols in sets.items():
        sc = []
        for r in range(args.repeats):
            oof = {m: np.zeros(len(X)) for m in USE}
            for tr, va in StratifiedKFold(5, shuffle=True, random_state=100 + r).split(X, e):   # fresh seeds: not the ones used to pick the sets
                for m in USE:
                    oof[m][va] = MODELS[m](X.iloc[tr][cols], t[tr], e[tr], X.iloc[va][cols], seed=r)
            sc.append(harrell_c(t, e, np.mean([rk(oof[m]) for m in USE], axis=0)))
        res[fs] = np.array(sc)
        d = res[fs] - res["v5"]
        print(f"{fs:24s} ({len(cols):3d} cols) C={res[fs].mean():.4f}  paired vs v5 {d.mean():+.4f} +- {d.std(ddof=1) / np.sqrt(len(d)) if len(d) > 1 else 0:.4f}", flush=True)


if __name__ == "__main__":
    main()
