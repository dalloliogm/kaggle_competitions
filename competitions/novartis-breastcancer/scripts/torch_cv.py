"""Repeated-CV of the torch survival nets, alone and blended with the Kaggle-safe zoo (pruned robust feature set).
python scripts/torch_cv.py [--repeats 4] [--models deep_cox,deephit_sr] [--sweep]
"""
from __future__ import annotations

import argparse
import functools
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold

sys.path.insert(0, str(Path(__file__).parent))
from ensemble_cv import harrell_c, rk  # noqa: E402
from features import build_features, prune_sparse_families, robust_columns, split_xy  # noqa: E402
from models_safe import MODELS  # noqa: E402
from models_torch import MODELS_TORCH  # noqa: E402

warnings.filterwarnings("ignore")


def load():
    X, e, t = split_xy(build_features("train"))
    return X[prune_sparse_families(robust_columns([c for c in X.columns if X[c].nunique(dropna=True) > 1 and c != "STUDYTYPE"]))], e, t


def oof_of(f, X, e, t, repeats):
    arr = np.zeros((repeats, len(X)))
    for r in range(repeats):
        for tr, va in StratifiedKFold(5, shuffle=True, random_state=r).split(X, e):
            arr[r, va] = f(X.iloc[tr], t[tr], e[tr], X.iloc[va], seed=r)
    return arr


def cscore(arr, e, t):
    cs = [harrell_c(t, e, a) for a in arr]; return np.mean(cs), np.std(cs)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--repeats", type=int, default=4); ap.add_argument("--sweep", action="store_true")
    ap.add_argument("--save", default="")
    args = ap.parse_args(); X, e, t = load(); print("features", X.shape)
    if args.sweep:
        grid = {"deep_cox": [dict(hidden=(32,), dropout=0.3, wd=1e-2, epochs=100), dict(hidden=(32,), dropout=0.5, wd=1e-1, epochs=100),
                             dict(hidden=(64, 32), dropout=0.5, wd=1e-1, epochs=100), dict(hidden=(16,), dropout=0.3, wd=1e-2, epochs=60),
                             dict(hidden=(32,), dropout=0.5, wd=1e-1, epochs=250, lr=1e-3)],
                "deephit_sr": [dict(), dict(alpha=0.6), dict(n_bins=8, alpha=0.3), dict(hidden=(32,), dropout=0.5, wd=1e-1, epochs=100),
                               dict(sigma=0.3, alpha=0.5, dropout=0.5, wd=1e-1, epochs=100)]}
        for m, cfgs in grid.items():
            for cfg in cfgs:
                a = oof_of(functools.partial(MODELS_TORCH[m], **cfg), X, e, t, 2); mu, sd = cscore(a, e, t)
                print(f"{m:11s} {cfg}  C={mu:.4f} +- {sd:.4f}", flush=True)
        return
    allm = {**MODELS, **MODELS_TORCH}; oof = {}
    for m, f in allm.items():
        oof[m] = oof_of(f, X, e, t, args.repeats); mu, sd = cscore(oof[m], e, t); print(f"{m:11s} C={mu:.4f} +- {sd:.4f}", flush=True)
    blend = lambda ks: np.array([np.mean([rk(oof[k][r]) for k in ks], axis=0) for r in range(args.repeats)])  # noqa: E731
    base = ["cox_ridge", "cox_xgb", "aft_xgb", "et_mart"]
    for name, ks in {"current 4": base, "+deep_cox": base + ["deep_cox"], "+deephit_sr": base + ["deephit_sr"], "+both": base + ["deep_cox", "deephit_sr"],
                     "nets only": ["deep_cox", "deephit_sr"]}.items():
        b = blend(ks); mu, sd = cscore(b, e, t)
        d = np.array([harrell_c(t, e, b[r]) - harrell_c(t, e, blend(base)[r]) for r in range(args.repeats)])
        print(f"blend {name:12s} C={mu:.4f} +- {sd:.4f}   paired vs current 4: {d.mean():+.4f} +- {d.std(ddof=1) / np.sqrt(len(d)):.4f}")
    if args.save:
        np.savez(args.save, t=t, e=e, **oof)


if __name__ == "__main__":
    main()
