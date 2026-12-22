"""Pairwise-ranking survival models: optimise a smooth surrogate of Harrell's C directly (numpy/scipy/xgboost only, Kaggle-safe).

A pair (i, j) is *comparable* when i had the event and j was still event-free later (t_j > t_i, or t_j == t_i and j censored). The loss is the
logistic surrogate  sum_{comparable (i,j)} log(1 + exp(-(s_i - s_j)))  (i should score higher than j), optionally with Uno-style IPCW pair weights
1 / G(t_i)^2 (G = Kaplan-Meier censoring survival) so that heavy censoring does not bias the pairs.

Same signature as models_safe.MODELS: f(Xtr, t, e, Xva, seed=0) -> risk score (higher = progresses sooner).
"""
from __future__ import annotations

import numpy as np
import xgboost as xgb
from scipy.optimize import minimize

from models_safe import _prep


def _censoring_survival(t, e):
    """Kaplan-Meier survival of the censoring distribution, evaluated just before each t_i (left limit), floored."""
    order = np.argsort(t, kind="stable"); ts, cs = t[order], 1 - e[order]
    n = len(t); at_risk = n - np.arange(n)
    surv = np.cumprod(1 - cs / at_risk)
    out = np.empty(n); out[order] = np.r_[1.0, surv[:-1]]
    return np.maximum(out, 0.05)


def pair_weights(t, e, ipcw=False):
    """M[i, j] = weight of the comparable pair 'i (event) should outrank j'. Rows with e_i = 0 are all zero."""
    later = (t[None, :] > t[:, None]) | ((t[None, :] == t[:, None]) & (e[None, :] == 0))
    M = (later & (e[:, None] == 1)).astype(float)
    if ipcw:
        M *= (1.0 / _censoring_survival(t, e) ** 2)[:, None]
    return M / M.sum()                      # normalised: loss is a weighted mean over pairs


def _pair_grad_hess(s, M):
    D = s[:, None] - s[None, :]
    P = 1.0 / (1.0 + np.exp(np.clip(D, -30, 30)))           # sigmoid(-D): probability mass of the pair being mis-ordered
    W = M * P
    loss = np.sum(M * np.logaddexp(0.0, -D))
    grad = -W.sum(1) + W.sum(0)
    H = M * P * (1 - P)
    return loss, grad, H.sum(1) + H.sum(0)


def rank_linear(Xtr, t, e, Xva, seed=0, l2=0.02, ipcw=False):
    """Linear scorer s = Z b trained on the pairwise logistic loss + (l2/2)|b|^2 (L-BFGS)."""
    Z, Zv = _prep(Xtr, Xva); M = pair_weights(t, e, ipcw)

    def fg(b):
        loss, g, _ = _pair_grad_hess(Z @ b, M)
        return loss + 0.5 * l2 * b @ b, Z.T @ g + l2 * b

    res = minimize(fg, np.zeros(Z.shape[1]), jac=True, method="L-BFGS-B", options={"maxiter": 300})
    return Zv @ res.x


def rank_xgb(Xtr, t, e, Xva, seed=0, n_estimators=300, max_depth=2, learning_rate=0.05, ipcw=False, min_child_weight=1.0):
    """XGBoost with a custom pairwise-logistic objective (the n x n pair matrix is cheap at ~1000 patients)."""
    M = pair_weights(t, e, ipcw); n = len(t)
    scale = float(n)                                         # gradients/hessians are per-pair means -> rescale to O(1) per patient

    def obj(preds, dtrain):
        _, g, h = _pair_grad_hess(preds, M)
        return g * scale, np.maximum(h * scale, 1e-6)

    p = dict(max_depth=max_depth, learning_rate=learning_rate, subsample=0.8, colsample_bytree=0.5, min_child_weight=min_child_weight,
             reg_lambda=5.0, seed=seed, nthread=-1, base_score=0.0, tree_method="hist")
    b = xgb.train(p, xgb.DMatrix(Xtr), num_boost_round=n_estimators, obj=obj)
    return b.predict(xgb.DMatrix(Xva))


RANK_MODELS = {"rank_linear": rank_linear, "rank_xgb": rank_xgb}
