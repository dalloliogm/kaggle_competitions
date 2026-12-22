"""Does per-study quantile alignment (scripts/normalize.py) help under simulated level/scale shift, and does it cost anything without shift?

Pseudo-trial = random half of a 40% held-out registry slice. 'shifted' applies, to a random 30% of the continuous features, x -> a*x + b with
a in [0.7, 1.4] and b = +-0.5 sd (monotone, patient-independent: the kind of study effect quantile alignment can undo). 'clean' applies nothing.
python scripts/norm_sim.py [--reps 8]
"""
from __future__ import annotations

import argparse
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from ensemble_cv import harrell_c, rk  # noqa: E402
from features import build_features, hedge_columns, prune_sparse_families, robust_columns, split_xy  # noqa: E402
from models_safe import MODELS  # noqa: E402
from normalize import quantile_align  # noqa: E402

warnings.filterwarnings("ignore")


def affine_shift(X: pd.DataFrame, rng, frac=0.3) -> pd.DataFrame:
    X = X.copy()
    cont = [c for c in X.columns if X[c].nunique() >= 8]
    for c in rng.choice(cont, int(frac * len(cont)), replace=False):
        sd = X[c].std() or 1.0
        X[c] = X[c] * rng.uniform(0.7, 1.4) + rng.choice([-1, 1]) * 0.5 * sd
    return X


def score(models, Xtr, ttr, etr, Xv, ev, tv):
    return harrell_c(tv, ev, np.mean([rk(MODELS[m](Xtr, ttr, etr, Xv, seed=0)) for m in models], axis=0))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--reps", type=int, default=8); ap.add_argument("--hedge", action="store_true", help="use the hedge feature set"); args = ap.parse_args()
    X, e, t = split_xy(build_features("train"))
    cols = prune_sparse_families(robust_columns([c for c in X.columns if X[c].nunique(dropna=True) > 1 and c != "STUDYTYPE"]))
    X = X[hedge_columns(cols) if args.hedge else cols]
    use = ["cox_ridge", "cox_xgb", "et_mart"]
    arms = ["clean/raw", "clean/norm", "shift/raw", "shift/norm"]; res = {a: [] for a in arms}
    for rep in range(args.reps):
        rng = np.random.default_rng(rep); p = rng.permutation(len(X)); n_te = int(0.4 * len(X)); te, tr = p[:n_te], p[n_te:]
        reg, tri = te[: len(te) // 2], te[len(te) // 2:]
        Xtr, ttr, etr = X.iloc[tr], t[tr], e[tr]
        Xshift = affine_shift(X.iloc[tri], rng)
        for tag, Xt in (("clean", X.iloc[tri]), ("shift", Xshift)):
            Xte = pd.concat([X.iloc[reg], Xt]); st = np.r_[np.full(len(reg), 2), np.full(len(tri), 1)]
            Xn = quantile_align(Xtr, Xte, st)
            for name, XX in (("raw", Xte), ("norm", Xn)):
                res[f"{tag}/{name}"].append(score(use, Xtr, ttr, etr, XX.iloc[len(reg):], e[tri], t[tri]))   # C within the pseudo-trial stratum
    base = np.array(res["clean/raw"])
    for a in arms:
        v = np.array(res[a]); d = v - base
        print(f"{a:11s} C={v.mean():.4f}  vs clean/raw {d.mean():+.4f} +- {d.std(ddof=1) / np.sqrt(len(d)):.4f}")
    d = np.array(res["shift/norm"]) - np.array(res["shift/raw"]); print(f"shift: norm - raw = {d.mean():+.4f} +- {d.std(ddof=1) / np.sqrt(len(d)):.4f}")
    d = np.array(res["clean/norm"]) - np.array(res["clean/raw"]); print(f"clean: norm - raw = {d.mean():+.4f} +- {d.std(ddof=1) / np.sqrt(len(d)):.4f}")


if __name__ == "__main__":
    main()
