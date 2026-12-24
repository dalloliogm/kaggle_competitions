"""Survival models that need only numpy/scipy/sklearn/xgboost/lightgbm (Kaggle image has no scikit-survival).

Every model has the signature  f(Xtr, t, e, Xva, seed=0) -> risk score (higher = progresses sooner).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler


def _prep(Xtr, Xva, clip=5.0):
    """Median-impute + standardise (fit on train), add missing-indicators for columns with >=5% NaN, clip outliers."""
    miss = [c for c in Xtr.columns if 0.05 <= Xtr[c].isna().mean() < 1.0]
    imp = SimpleImputer(strategy="median", keep_empty_features=True).fit(Xtr)
    sc = StandardScaler().fit(imp.transform(Xtr))
    def tf(X):
        Z = np.clip(sc.transform(imp.transform(X)), -clip, clip)
        return np.hstack([Z, X[miss].isna().values.astype(float)])
    return tf(Xtr), tf(Xva)


def cox_ridge(Xtr, t, e, Xva, seed=0, l2=1000.0, w=None):
    """Cox partial likelihood (Breslow) with L2 penalty, solved by L-BFGS. l2 is on the summed (not mean) log-likelihood.
    Optional per-patient weights w (e.g. importance weights): weighted partial likelihood, identical to the unweighted fit when w is None."""
    Z, Zv = _prep(Xtr, Xva)
    w = np.ones(len(t)) if w is None else np.asarray(w, float)
    order = np.argsort(-t, kind="stable")          # descending time -> cumulative sums give risk sets
    Zo, eo, to, wo = Z[order], e[order].astype(float), t[order], w[order]
    # Breslow ties: risk set of i = all j with t_j >= t_i -> use last index of each tie group
    last = np.searchsorted(-to, -to, side="right") - 1

    def fg(b):
        eta = Zo @ b
        r = wo * np.exp(eta - eta.max())
        cw = np.cumsum(r)[last]
        cwz = np.cumsum(r[:, None] * Zo, axis=0)[last]
        we = wo * eo
        ll = np.sum(we * (eta - eta.max() - np.log(cw)))
        g = Zo.T @ we - (we[:, None] * cwz / cw[:, None]).sum(0)
        return -ll + 0.5 * l2 * b @ b, -g + l2 * b

    res = minimize(fg, np.zeros(Z.shape[1]), jac=True, method="L-BFGS-B", options={"maxiter": 300})
    return Zv @ res.x


def cox_xgb(Xtr, t, e, Xva, seed=0, n_estimators=200, max_depth=2, w=None):
    import xgboost as xgb
    m = xgb.XGBRegressor(objective="survival:cox", n_estimators=n_estimators, learning_rate=0.03, max_depth=max_depth, subsample=0.8,
                         colsample_bytree=0.5, min_child_weight=10, reg_lambda=5.0, random_state=seed, n_jobs=-1)
    m.fit(Xtr, np.where(e == 1, t, -t), sample_weight=w)
    return np.log(m.predict(Xva) + 1e-12)


def aft_xgb(Xtr, t, e, Xva, seed=0, n_estimators=300, sigma=1.0, w=None):
    """XGBoost Weibull-style AFT (extreme-value noise) with interval-censored labels; returns -predicted log time."""
    import xgboost as xgb
    dtr = xgb.DMatrix(Xtr, weight=w)
    dtr.set_float_info("label_lower_bound", t.astype(float))
    dtr.set_float_info("label_upper_bound", np.where(e == 1, t, np.inf).astype(float))
    p = dict(objective="survival:aft", eval_metric="aft-nloglik", aft_loss_distribution="extreme", aft_loss_distribution_scale=sigma,
             learning_rate=0.05, max_depth=2, subsample=0.8, colsample_bytree=0.5, min_child_weight=10, reg_lambda=5.0, seed=seed, nthread=-1,
             base_score=float(np.log(np.median(t))))  # start near the log-time scale, else AFT is badly undertrained
    b = xgb.train(p, dtr, num_boost_round=n_estimators)
    return -b.predict(xgb.DMatrix(Xva))


def _martingale(t, e):
    """Null-model Cox martingale residual e_i - H0(t_i) (Nelson-Aalen); high = progressed earlier than 'expected'."""
    ut = np.unique(t[e == 1])
    d = np.array([((t == u) & (e == 1)).sum() for u in ut]); n = np.array([(t >= u).sum() for u in ut])
    H = np.cumsum(d / n)
    H0 = np.where(np.searchsorted(ut, t, side="right") > 0, H[np.clip(np.searchsorted(ut, t, side="right") - 1, 0, None)], 0.0)
    return e - H0


def _deviance_resid(t, e):
    """Cox deviance residual of the null model: a symmetrised, variance-stabilised version of the martingale residual."""
    m = _martingale(t, e)
    inner = -2 * (m + np.where(e == 1, e * np.log(np.clip(e - m, 1e-8, None)), 0.0))
    return np.sign(m) * np.sqrt(np.clip(inner, 0, None))


def lgbm_martingale(Xtr, t, e, Xva, seed=0, n_estimators=200):
    import lightgbm as lgb
    m = lgb.LGBMRegressor(n_estimators=n_estimators, learning_rate=0.03, num_leaves=8, min_child_samples=30, subsample=0.8, subsample_freq=1,
                          colsample_bytree=0.5, reg_lambda=10.0, random_state=seed, n_jobs=-1, verbose=-1)
    m.fit(Xtr, _martingale(t, e))
    return m.predict(Xva)


def et_martingale(Xtr, t, e, Xva, seed=0, n_estimators=400, min_samples_leaf=90, w=None):
    """ExtraTrees regression on the null-model Cox *deviance* residual. Tuned on registry CV (scripts/et_tune.py): deviance target and
    leaf 90 beat martingale/leaf 40 by +0.004 paired (fresh seeds), +0.002 inside the blend; leaf 130 is worse and 180 collapses."""
    imp = SimpleImputer(strategy="median", keep_empty_features=True).fit(Xtr)
    m = ExtraTreesRegressor(n_estimators=n_estimators, min_samples_leaf=min_samples_leaf, max_features=0.3, n_jobs=-1, random_state=seed)
    m.fit(imp.transform(Xtr), _deviance_resid(t, e), sample_weight=w)
    return m.predict(imp.transform(Xva))


MODELS = {"cox_ridge": cox_ridge, "cox_xgb": cox_xgb, "aft_xgb": aft_xgb, "lgbm_mart": lgbm_martingale, "et_mart": et_martingale}
