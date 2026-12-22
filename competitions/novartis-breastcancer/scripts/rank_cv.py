"""Pairwise-ranking models vs the shipped 4-model blend (registry repeated CV, paired, fresh seeds).

python scripts/rank_cv.py [--repeats 4] [--features hedge|v5]
"""
from __future__ import annotations

import argparse
import sys
import time as _time
import warnings
from pathlib import Path

import numpy as np
from sklearn.model_selection import StratifiedKFold

sys.path.insert(0, str(Path(__file__).parent))
from ensemble_cv import harrell_c, rk  # noqa: E402
from features import build_features, hedge_columns, prune_sparse_families, robust_columns, split_xy  # noqa: E402
from models_rank import rank_linear, rank_xgb  # noqa: E402
from models_safe import MODELS  # noqa: E402

warnings.filterwarnings("ignore")
BASE = ["cox_ridge", "cox_xgb", "aft_xgb", "et_mart"]
CAND = {"rank_linear l2=.005": lambda *a, **k: rank_linear(*a, l2=0.005, **k),
        "rank_linear l2=.02": lambda *a, **k: rank_linear(*a, l2=0.02, **k),
        "rank_linear l2=.1": lambda *a, **k: rank_linear(*a, l2=0.1, **k),
        "rank_linear l2=.4": lambda *a, **k: rank_linear(*a, l2=0.4, **k),
        "rank_linear l2=1.5": lambda *a, **k: rank_linear(*a, l2=1.5, **k),
        "rank_linear l2=6": lambda *a, **k: rank_linear(*a, l2=6.0, **k),
        "rank_linear ipcw l2=.02": lambda *a, **k: rank_linear(*a, l2=0.02, ipcw=True, **k),
        "rank_xgb": rank_xgb,
        "rank_xgb ipcw": lambda *a, **k: rank_xgb(*a, ipcw=True, **k)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--repeats", type=int, default=4); ap.add_argument("--features", default="hedge")
    ap.add_argument("--only", nargs="*"); args = ap.parse_args()
    X, e, t = split_xy(build_features("train"))
    cols = prune_sparse_families(robust_columns([c for c in X.columns if X[c].nunique(dropna=True) > 1 and c != "STUDYTYPE"]))
    cols = hedge_columns(cols) if args.features == "hedge" else cols
    X = X[cols]; print(f"{args.features}: {len(cols)} cols", flush=True)
    fns = {**{m: MODELS[m] for m in BASE}, **{k: v for k, v in CAND.items() if not args.only or k in args.only}}
    oof = {k: np.zeros((args.repeats, len(X))) for k in fns}
    for k, f in fns.items():
        t0 = _time.time()
        for r in range(args.repeats):
            for tr, va in StratifiedKFold(5, shuffle=True, random_state=200 + r).split(X, e):
                oof[k][r, va] = f(X.iloc[tr], t[tr], e[tr], X.iloc[va], seed=r)
        cs = [harrell_c(t, e, oof[k][r]) for r in range(args.repeats)]
        print(f"{k:26s} C={np.mean(cs):.4f} +- {np.std(cs):.4f} ({_time.time() - t0:.0f}s)", flush=True)
    sc = lambda keys: np.array([harrell_c(t, e, np.mean([rk(oof[k][r]) for k in keys], axis=0)) for r in range(args.repeats)])  # noqa: E731
    base = sc(BASE); print(f"\n4-model blend              C={base.mean():.4f}")
    for k in fns:
        if k in BASE:
            continue
        d = sc(BASE + [k]) - base
        print(f"4 + {k:22s} C={sc(BASE + [k]).mean():.4f}  paired {d.mean():+.4f} +- {d.std(ddof=1) / np.sqrt(len(d)):.4f}")


if __name__ == "__main__":
    main()
