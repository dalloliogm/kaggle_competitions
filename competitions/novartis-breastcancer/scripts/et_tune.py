"""Staged tuning of the ExtraTrees-on-residuals survival model (paired repeated CV, registry cohort, pruned robust features).

Stage 1: residual target x min_samples_leaf   Stage 2: max_features   Stage 3: forest options (trees, bootstrap, depth, missing indicators)
Stage 4: validate the winner against the current default on FRESH CV seeds, alone and inside the 4-model blend.
python scripts/et_tune.py [--repeats 6] [--fresh 12]
"""
from __future__ import annotations

import argparse
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.model_selection import StratifiedKFold

sys.path.insert(0, str(Path(__file__).parent))
from ensemble_cv import harrell_c, rk  # noqa: E402
from features import build_features, prune_sparse_families, robust_columns, split_xy  # noqa: E402
from models_safe import MODELS, _martingale  # noqa: E402

warnings.filterwarnings("ignore")


def deviance_resid(t, e):
    m = _martingale(t, e)
    inner = -2 * (m + np.where(e == 1, e * np.log(np.clip(e - m, 1e-8, None)), 0.0))
    return np.sign(m) * np.sqrt(np.clip(inner, 0, None))


TARGETS = {"martingale": _martingale, "deviance": deviance_resid,
           "mart_clip": lambda t, e: np.clip(_martingale(t, e), -2, 1)}


def et_model(target="martingale", leaf=40, mf=0.3, n=400, bootstrap=False, depth=None, miss_ind=False, rf=False, max_samples=None):
    def f(Xtr, t, e, Xva, seed=0):
        imp = SimpleImputer(strategy="median", keep_empty_features=True).fit(Xtr)
        A, B = imp.transform(Xtr), imp.transform(Xva)
        if miss_ind:
            mc = [i for i, c in enumerate(Xtr.columns) if 0.05 <= Xtr[c].isna().mean() < 1.0]
            A, B = np.hstack([A, Xtr.iloc[:, mc].isna().values]), np.hstack([B, Xva.iloc[:, mc].isna().values])
        cls = RandomForestRegressor if rf else ExtraTreesRegressor
        m = cls(n_estimators=n, min_samples_leaf=leaf, max_features=mf, bootstrap=bootstrap or rf, max_depth=depth,
                max_samples=max_samples if (bootstrap or rf) else None, n_jobs=-1, random_state=seed)
        m.fit(A, TARGETS[target](t, e)); return m.predict(B)
    return f


def run(f, X, e, t, seeds):
    out = []
    for r in seeds:
        o = np.zeros(len(X))
        for tr, va in StratifiedKFold(5, shuffle=True, random_state=r).split(X, e):
            o[va] = f(X.iloc[tr], t[tr], e[tr], X.iloc[va], seed=r)
        out.append(harrell_c(t, e, o))
    return np.array(out)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--repeats", type=int, default=6); ap.add_argument("--fresh", type=int, default=12)
    a = ap.parse_args()
    X, e, t = split_xy(build_features("train"))
    X = X[prune_sparse_families(robust_columns([c for c in X.columns if X[c].nunique(dropna=True) > 1 and c != "STUDYTYPE"]))]
    seeds = list(range(a.repeats)); base_cfg = dict(); base = run(et_model(**base_cfg), X, e, t, seeds)
    print(f"baseline default (leaf 40, mf .3, martingale): {base.mean():.4f} +- {base.std():.4f}", flush=True)
    best = dict(base_cfg); best_s = base.mean()

    def stage(name, cfgs):
        nonlocal best, best_s
        print(f"--- {name}", flush=True)
        for c in cfgs:
            cfg = {**best, **c}; s = run(et_model(**cfg), X, e, t, seeds); d = s - base
            print(f"  {c}  C={s.mean():.4f}  paired vs default {d.mean():+.4f} +- {d.std(ddof=1) / np.sqrt(len(d)):.4f}", flush=True)
            if s.mean() > best_s: best_s, best_c = s.mean(), cfg; best = best_c
        print(f"  => best so far {best} C={best_s:.4f}", flush=True)

    stage("1: target x leaf", [dict(target=tg, leaf=l) for tg in TARGETS for l in (25, 40, 60, 90)])
    stage("2: max_features", [dict(mf=m) for m in (0.1, 0.2, 0.5, 0.8)])
    stage("3: forest options", [dict(n=1000), dict(bootstrap=True, max_samples=0.7), dict(depth=6), dict(miss_ind=True), dict(rf=True)])
    # 4: validation on fresh seeds
    fresh = list(range(1000, 1000 + a.fresh))
    s0, s1 = run(et_model(), X, e, t, fresh), run(et_model(**best), X, e, t, fresh)
    d = s1 - s0
    print(f"\nFRESH seeds ({a.fresh} repeats): default {s0.mean():.4f} | tuned {s1.mean():.4f} | paired {d.mean():+.4f} +- {d.std(ddof=1) / np.sqrt(len(d)):.4f}  best={best}", flush=True)
    # blend effect: swap tuned ET for default ET inside the 4-model blend (same fresh folds)
    names = ["cox_ridge", "cox_xgb", "aft_xgb"]; res = {0: [], 1: []}
    for r in fresh[:6]:
        oo = {m: np.zeros(len(X)) for m in names + ["et0", "et1"]}
        for tr, va in StratifiedKFold(5, shuffle=True, random_state=r).split(X, e):
            for m in names: oo[m][va] = MODELS[m](X.iloc[tr], t[tr], e[tr], X.iloc[va], seed=r)
            oo["et0"][va] = et_model()(X.iloc[tr], t[tr], e[tr], X.iloc[va], seed=r); oo["et1"][va] = et_model(**best)(X.iloc[tr], t[tr], e[tr], X.iloc[va], seed=r)
        for k, et in ((0, "et0"), (1, "et1")):
            res[k].append(harrell_c(t, e, np.mean([rk(oo[m]) for m in names + [et]], axis=0)))
    d = np.array(res[1]) - np.array(res[0])
    print(f"4-model blend (6 fresh repeats): default-ET {np.mean(res[0]):.4f} | tuned-ET {np.mean(res[1]):.4f} | paired {d.mean():+.4f} +- {d.std(ddof=1) / np.sqrt(len(d)):.4f}")
    print("BEST_CFG", best)


if __name__ == "__main__":
    main()
