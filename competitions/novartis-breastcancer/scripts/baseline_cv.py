"""Repeated grouped-free CV baseline: Coxnet, RSF and a LightGBM-on-Cox-ish proxy.

Run:  python scripts/baseline_cv.py [--write-submission]
Metric: Harrell's C (lifelines convention) on the observational registry only, since
train has no STUDYTYPE=1 labels. The competition score also averages in a trial
stratum that cannot be validated locally -> see LEARNINGS.md.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from lifelines.utils import concordance_index
from sklearn.impute import SimpleImputer
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sksurv.ensemble import RandomSurvivalForest
from sksurv.linear_model import CoxnetSurvivalAnalysis
from sksurv.util import Surv

sys.path.insert(0, str(Path(__file__).parent))
from features import align_columns, build_features, split_xy  # noqa: E402


def models():
    return {
        "coxnet": make_pipeline(
            SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler(),
            CoxnetSurvivalAnalysis(l1_ratio=0.3, alpha_min_ratio=0.05, fit_baseline_model=False, max_iter=2000)),
        "rsf": make_pipeline(
            SimpleImputer(strategy="median", keep_empty_features=True),
            RandomSurvivalForest(n_estimators=300, min_samples_leaf=15, max_features="sqrt", n_jobs=-1, random_state=0)),
    }


def predict(model, X):
    last = model[-1] if hasattr(model, "steps") else model
    Z = model[:-1].transform(X) if hasattr(model, "steps") else X
    if isinstance(last, CoxnetSurvivalAnalysis):
        return last.predict(Z, alpha=last.alphas_[len(last.alphas_) // 2])  # mid-path penalty
    return last.predict(Z)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-submission", action="store_true")
    ap.add_argument("--repeats", type=int, default=3)
    args = ap.parse_args()

    Xtr_full = build_features("train")
    X, e, t = split_xy(Xtr_full)
    keep = [c for c in X.columns if X[c].nunique(dropna=True) > 1 and c != "STUDYTYPE"]  # drop train-constant cols
    X = X[keep]
    y = Surv.from_arrays(e.astype(bool), t)
    print(f"train {X.shape}, event rate {e.mean():.3f}")

    oof = {k: np.zeros((args.repeats, len(X))) for k in models()}
    for r in range(args.repeats):
        for tr, va in StratifiedKFold(5, shuffle=True, random_state=r).split(X, e):
            for k, m in models().items():
                m.fit(X.iloc[tr], y[tr])
                oof[k][r, va] = predict(m, X.iloc[va])
    for k, v in oof.items():
        cs = [concordance_index(t, -v[r], e) for r in range(args.repeats)]
        print(f"{k:8s} OOF C-index {np.mean(cs):.4f} +- {np.std(cs):.4f}")
    rank = lambda a: pd.Series(a).rank().values / len(a)  # noqa: E731
    blend = np.mean([[rank(v[r]) for r in range(args.repeats)] for v in oof.values()], axis=0)
    print("blend    OOF C-index %.4f" % np.mean([concordance_index(t, -blend[r], e) for r in range(args.repeats)]))

    if args.write_submission:
        Xte = align_columns(build_features("test"), keep)
        preds = []
        for m in models().values():
            m.fit(X, y)
            p = predict(m, Xte)
            preds.append(pd.Series(p).rank(pct=True).values)
        sub = pd.DataFrame({"USUBJID": Xte.index, "prediction": np.mean(preds, axis=0)})
        Path("submissions").mkdir(exist_ok=True)
        sub.to_csv("submissions/submission_baseline.csv", index=False)
        print("wrote submissions/submission_baseline.csv", sub.shape)


if __name__ == "__main__":
    main()
