"""Repeated-CV comparison + rank-blend of the Kaggle-safe models, on two feature sets.

python scripts/ensemble_cv.py [--repeats 3] [--write-oof oof.npz]
Feature sets: 'all' (every train-varying column) and 'robust' (drops features that may encode the study / are missing for trial patients).
"""
from __future__ import annotations

import argparse
import itertools
import sys
import time as _time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold

sys.path.insert(0, str(Path(__file__).parent))
from features import build_features, robust_columns, split_xy  # noqa: E402
from models_safe import MODELS  # noqa: E402

warnings.filterwarnings("ignore")


def harrell_c(time, event, risk):
    num = den = 0.0
    for i in np.where(event == 1)[0]:
        later = (time > time[i]) | ((time == time[i]) & (event == 0))
        den += later.sum(); num += (risk[i] > risk[later]).sum() + 0.5 * (risk[i] == risk[later]).sum()
    return num / den


rk = lambda a: pd.Series(a).rank(pct=True).values  # noqa: E731


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--repeats", type=int, default=3); ap.add_argument("--write-oof")
    args = ap.parse_args()
    X, e, t = split_xy(build_features("train"))
    keep = [c for c in X.columns if X[c].nunique(dropna=True) > 1 and c != "STUDYTYPE"]
    sets = {"all": keep, "robust": robust_columns(keep)}
    print({k: len(v) for k, v in sets.items()})
    oof = {}
    for fs, cols in sets.items():
        for name, f in MODELS.items():
            t0 = _time.time(); arr = np.zeros((args.repeats, len(X)))
            for r in range(args.repeats):
                for tr, va in StratifiedKFold(5, shuffle=True, random_state=r).split(X, e):
                    arr[r, va] = f(X.iloc[tr][cols], t[tr], e[tr], X.iloc[va][cols], seed=r)
            oof[(fs, name)] = arr
            cs = [harrell_c(t, e, arr[r]) for r in range(args.repeats)]
            print(f"{fs:6s} {name:10s} C={np.mean(cs):.4f} +- {np.std(cs):.4f}  ({_time.time() - t0:.0f}s)", flush=True)
    score = lambda keys: np.mean([harrell_c(t, e, np.mean([rk(oof[k][r]) for k in keys], axis=0)) for r in range(args.repeats)])  # noqa: E731
    print("\n-- blends (rank-average) --")
    for fs in sets:
        print(f"{fs:6s} all 5 models      C={score([(fs, m) for m in MODELS]):.4f}")
    print(f"both sets, all models     C={score(list(oof)):.4f}")
    best = sorted(((score([(fs, m) for m in c]), fs, c) for fs in sets for n in (2, 3, 4) for c in itertools.combinations(MODELS, n)), reverse=True)[:5]
    for s, fs, c in best:
        print(f"best subset {fs:6s} {c}  C={s:.4f}")
    if args.write_oof:
        np.savez(args.write_oof, t=t, e=e, **{f"{a}|{b}": v for (a, b), v in oof.items()})


if __name__ == "__main__":
    main()
