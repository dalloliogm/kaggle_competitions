"""Label-free covariate-shift adaptation: importance weights for the registry training patients toward the (unlabeled) trial test patients.

A domain classifier (train registry vs target patients) gives p(target | x); training patient i gets weight  w_i = p_i / (1 - p_i) * n_train / n_target,
clipped and renormalised. Predictions for the target stratum then come from models fitted with these weights, so training patients that look like the
target count more. Safety valves: weights are cross-fitted (a patient's own row never trains its classifier), clipped to [w_min, w_max], and if the
domain classifier cannot detect a shift (AUC < min_auc) or the weights collapse (effective sample size < min_ess of n) all weights are 1.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import StandardScaler


def _design(X: pd.DataFrame, ref: pd.DataFrame, clip: float = 5.0):
    keep = [c for c in ref.columns if ref[c].notna().mean() >= 0.05 and ref[c].nunique(dropna=True) > 1]
    imp = SimpleImputer(strategy="median", keep_empty_features=True).fit(ref[keep])
    sc = StandardScaler().fit(imp.transform(ref[keep]))
    return lambda A: np.clip(sc.transform(imp.transform(A[keep])), -clip, clip)


def importance_weights(Xtr: pd.DataFrame, Xtarget: pd.DataFrame, C: float = 0.02, w_min: float = 0.2, w_max: float = 5.0,
                       min_auc: float = 0.6, min_ess: float = 0.5, folds: int = 5, seed: int = 0, alpha: float = 1.0):
    """Return (weights for Xtr rows with mean 1, diagnostics dict). Needs >= 60 target rows, otherwise returns ones."""
    n, m = len(Xtr), len(Xtarget)
    diag = dict(n_train=n, n_target=m, auc=np.nan, ess_frac=1.0, active=False)
    if m < 60:
        return np.ones(n), diag
    tf = _design(pd.concat([Xtr, Xtarget]), pd.concat([Xtr, Xtarget]))
    A, B = tf(Xtr), tf(Xtarget)
    y = np.r_[np.zeros(n), np.ones(m)]; Z = np.vstack([A, B])
    p = np.zeros(n + m)
    for tr, te in StratifiedKFold(folds, shuffle=True, random_state=seed).split(Z, y):
        clf = LogisticRegression(C=C, max_iter=500, class_weight="balanced").fit(Z[tr], y[tr])
        p[te] = clf.predict_proba(Z[te])[:, 1]
    diag["auc"] = float(roc_auc_score(y, p))
    if diag["auc"] < min_auc:
        return np.ones(n), diag
    pt = np.clip(p[:n], 1e-3, 1 - 1e-3)
    w = np.clip(pt / (1 - pt), w_min, w_max) ** alpha   # class_weight="balanced" -> odds on the p(target)/p(train) scale; alpha < 1 tempers
    w = w / w.mean()
    diag["ess_frac"] = float(w.sum() ** 2 / (w ** 2).sum() / n)
    if diag["ess_frac"] < min_ess:
        return np.ones(n), diag
    diag["active"] = True
    return w, diag
