"""Simulate the registry->trial shift on held-out registry patients and test the shift filter.

Pseudo-trial = a random half of a 30% held-out registry slice, distorted the way the competition documents the trial data differs
(QRS/PR never recorded) plus assumed protocol effects (more, regularly spaced visits) and a *moderate* population shift (heavier patients).
These distortions are our assumption, not trial data: the simulation checks that the filter (a) catches severe injected shifts,
(b) leaves moderate shifts and clean features alone, and (c) is not worse than no filter.

python scripts/shift_sim.py [--reps 6]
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
from features import build_features, robust_columns, split_xy  # noqa: E402
from models_safe import MODELS  # noqa: E402
from shift import shift_filter  # noqa: E402

warnings.filterwarnings("ignore")
LONG = ("VS", "ECOG", "ECG", "QS1", "QS2")


def distort(X: pd.DataFrame, rng) -> pd.DataFrame:
    """Trial-like distortion. Returns a modified copy."""
    X = X.copy()
    for c in X.columns:
        if c.startswith(("ECG_QRSINTERV", "ECG_PRINTERV")):
            X[c] = np.nan                                            # documented: always missing for trial
    for t in LONG:                                                   # assumed: scheduled protocol visits
        if f"{t}_n" in X:
            X[f"{t}_n"] = X[f"{t}_n"] + 4
            X[f"{t}_firstday"] = rng.integers(0, 3, len(X)).astype(float)
            X[f"{t}_lastday"] = 85 + rng.integers(0, 14, len(X)).astype(float)
    for c in ("VS_WEIGHT_first", "VS_WEIGHT_last", "VS_WEIGHT_mean", "VS_WEIGHT_min", "VS_WEIGHT_max", "VS_WEIGHT_bsl"):
        if c in X:
            X[c] = X[c] + 4.0                                        # assumed: moderate population shift
    return X


def make_c(models, X, e, t, Xtr, ttr, etr):
    pr = np.mean([rk(MODELS[m](Xtr, ttr, etr, X, seed=0)) for m in models], axis=0)
    return harrell_c(t, e, pr)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--reps", type=int, default=6); args = ap.parse_args()
    X, e, t = split_xy(build_features("train"))
    allc = [c for c in X.columns if X[c].nunique(dropna=True) > 1 and c != "STUDYTYPE"]
    X = X[allc]
    use = ["cox_xgb", "et_mart"]
    res = {k: [] for k in ("clean/all", "trial/all", "trial/filter", "trial/robust", "clean/filter")}
    dropped, caught = [], []
    for rep in range(args.reps):
        rng = np.random.default_rng(rep)
        perm = rng.permutation(len(X)); n_te = int(0.4 * len(X)); te, tr = perm[:n_te], perm[n_te:]
        half = len(te) // 2; reg_i, tri_i = te[:half], te[half:]            # pseudo-registry test, pseudo-trial test
        Xtr, ttr, etr = X.iloc[tr], t[tr], e[tr]
        Xtrial = distort(X.iloc[tri_i], rng)
        Xte = pd.concat([X.iloc[reg_i], Xtrial]); study = np.r_[np.full(len(reg_i), 2), np.full(len(tri_i), 1)]
        drop, rep_df = shift_filter(Xtr, Xte, study, min_n=60)
        keep = [c for c in allc if c not in set(drop)]
        injected = {c for c in allc if c.startswith(("ECG_QRSINTERV", "ECG_PRINTERV")) or any(c in (f"{t_}_n", f"{t_}_firstday", f"{t_}_lastday") for t_ in LONG)}
        dropped.append(len(drop)); caught.append(len(injected & set(drop)) / max(1, len(injected)))
        wt = {c for c in allc if c.startswith("VS_WEIGHT")}
        if rep == 0:
            print(f"rep0: dropped {len(drop)} cols; injected-severe caught {len(injected & set(drop))}/{len(injected)}; "
                  f"moderate WEIGHT cols dropped {len(wt & set(drop))}/{len(wt)}; non-injected dropped: {sorted(set(drop) - injected)[:12]}")
            print(rep_df.head(8).round(2).to_string())
        ytr, ee, tt = Xtrial, e[tri_i], t[tri_i]
        res["clean/all"].append(make_c(use, X.iloc[tri_i], ee, tt, Xtr, ttr, etr))
        res["trial/all"].append(make_c(use, ytr, ee, tt, Xtr, ttr, etr))
        res["trial/filter"].append(make_c(use, ytr[keep], ee, tt, Xtr[keep], ttr, etr))
        rob = robust_columns(allc)
        res["trial/robust"].append(make_c(use, ytr[rob], ee, tt, Xtr[rob], ttr, etr))
        res["clean/filter"].append(make_c(use, X.iloc[tri_i][keep], ee, tt, Xtr[keep], ttr, etr))
    print(f"\nover {args.reps} random splits: filter dropped {np.mean(dropped):.1f} cols on average, caught {np.mean(caught):.0%} of injected severe-shift cols")
    base = np.array(res["clean/all"])
    for k, v in res.items():
        v = np.array(v); print(f"{k:14s} C={v.mean():.4f}  (vs clean/all {np.mean(v - base):+.4f}, sd of diff {np.std(v - base):.4f})")


if __name__ == "__main__":
    main()
