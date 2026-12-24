"""Does importance weighting toward an unlabeled target help under simulated covariate shift (and cost anything without shift)?

Pseudo-trial = half of a 40% held-out registry slice, chosen with probability sigmoid(beta * z(u)) where u is a random direction in the top-5 principal
components of the features (label-free selection, so P(y|x) is unchanged; beta = 0 means no shift). Models: the 4-model rank blend, fitted
on the remaining 60% either unweighted ('base') or with importance weights toward the pseudo-trial ('iw'); C is measured inside the pseudo-trial.

python scripts/adapt_sim.py [--reps 12] [--features hedge|v5]
"""
from __future__ import annotations

import argparse
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).parent))
from adapt import importance_weights  # noqa: E402
from ensemble_cv import harrell_c, rk  # noqa: E402
from features import build_features, hedge_columns, prune_sparse_families, robust_columns, split_xy  # noqa: E402
from models_safe import MODELS  # noqa: E402

warnings.filterwarnings("ignore")
USE = ["cox_ridge", "cox_xgb", "aft_xgb", "et_mart"]


def blend(Xtr, ttr, etr, Xv, w=None, seed=0):
    return np.mean([rk(MODELS[m](Xtr, ttr, etr, Xv, seed=seed, w=w)) for m in USE], axis=0)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--reps", type=int, default=12); ap.add_argument("--features", default="hedge")
    ap.add_argument("--alpha", type=float, default=1.0); ap.add_argument("--betas", type=float, nargs="*", default=[0.0, 1.5, 3.0]); args = ap.parse_args()
    X, e, t = split_xy(build_features("train"))
    cols = prune_sparse_families(robust_columns([c for c in X.columns if X[c].nunique(dropna=True) > 1 and c != "STUDYTYPE"]))
    X = X[hedge_columns(cols) if args.features == "hedge" else cols]
    P = PCA(5, random_state=0).fit_transform(StandardScaler().fit_transform(SimpleImputer(strategy="median", keep_empty_features=True).fit_transform(X)))
    P = P / P.std(0)
    res = {}
    for rep in range(args.reps):
        rng = np.random.default_rng(rep); perm = rng.permutation(len(X)); n_te = int(0.4 * len(X)); te, tr = perm[:n_te], perm[n_te:]
        u = P @ rng.normal(size=5); u = (u - u.mean()) / u.std()
        for beta in args.betas:
            pr = 1 / (1 + np.exp(-beta * u[te])); pr /= pr.sum()
            tri = rng.choice(te, size=len(te) // 2, replace=False, p=pr)
            Xtr, ttr, etr = X.iloc[tr], t[tr], e[tr]
            w, d = importance_weights(Xtr, X.iloc[tri], seed=rep, alpha=args.alpha)
            cb = harrell_c(t[tri], e[tri], blend(Xtr, ttr, etr, X.iloc[tri], seed=rep))
            ci = harrell_c(t[tri], e[tri], blend(Xtr, ttr, etr, X.iloc[tri], w=w, seed=rep))
            res.setdefault(beta, []).append((cb, ci, d["auc"], d["ess_frac"], d["active"]))
        print(f"rep {rep} done", flush=True)
    print(f"\nfeatures={args.features}  reps={args.reps}  alpha={args.alpha}")
    for beta, r in res.items():
        r = np.array(r, float); d = r[:, 1] - r[:, 0]
        print(f"beta={beta:3.1f}  base C={r[:, 0].mean():.4f}  iw C={r[:, 1].mean():.4f}  iw-base {d.mean():+.4f} +- {d.std(ddof=1) / np.sqrt(len(d)):.4f}"
              f"  | domain AUC {np.nanmean(r[:, 2]):.2f}  ESS {r[:, 3].mean():.2f}  active {r[:, 4].mean():.0%}")


if __name__ == "__main__":
    main()
