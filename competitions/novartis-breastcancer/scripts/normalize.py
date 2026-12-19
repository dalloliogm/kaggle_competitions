"""Per-study quantile alignment of test features onto the (registry-only) training distribution.

The competition score is a C-index computed *within* each STUDYTYPE, so only within-study ordering matters. Level/scale differences between
studies (different scanners, visit schedules, populations) are therefore pure nuisance for the model inputs. For every continuous feature and
every study group with enough test patients, map x -> Q_train(F_group(x)): the rank of x inside its own group, read off the train quantiles.
Within-group order of each single feature is preserved; the group's marginal distribution is made to look like train's. Missing values stay missing,
low-cardinality (binary/ordinal) columns are left alone, and groups smaller than min_n are left untouched.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import rankdata


def quantile_align(Xtr: pd.DataFrame, Xte: pd.DataFrame, study, min_n: int = 60, min_unique: int = 8) -> pd.DataFrame:
    study = np.asarray(study)
    out = Xte.astype(float)
    for g in np.unique(study):
        m = study == g
        if m.sum() < min_n:
            continue
        for c in Xte.columns:
            if c not in Xtr.columns:
                continue
            tr = Xtr[c].dropna().values
            if len(tr) < 30 or len(np.unique(tr)) < min_unique:
                continue
            v = Xte.loc[m, c]
            ok = v.notna().values
            if ok.sum() < min_n // 2:
                continue
            u = (rankdata(v.values[ok], method="average") - 0.5) / ok.sum()   # within-group rank in (0, 1)
            new = v.values.astype(float).copy()
            new[ok] = np.quantile(tr, u)
            out.loc[m, c] = new
    return out
