"""Label-free train->test shift detection for the registry-only training set.

At rerun time test.csv holds ~574 registry (STUDYTYPE=2) and ~346 trial (STUDYTYPE=1) patients. Registry test patients are drawn from the
same population as train, so they give a *noise baseline* for per-feature drift; trial patients show the real shift. A feature is dropped
only when its drift for trial patients is severe AND the registry baseline is small, i.e. the difference is about the study, not sampling noise.
Moderate location shifts (a genuinely healthier trial population) are kept, because dropping real prognostic signal costs more than it buys.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp


def feature_drift(A: pd.DataFrame, B: pd.DataFrame) -> pd.DataFrame:
    """Per-column drift of B relative to A: missing-rate difference and KS distance on the observed values (0 = identical, 1 = disjoint)."""
    rows = {}
    for c in A.columns:
        a, b = A[c].dropna().values, B[c].dropna().values
        miss = abs(A[c].isna().mean() - B[c].isna().mean())
        ks = ks_2samp(a, b).statistic if len(a) >= 10 and len(b) >= 10 else 0.0   # too few observed values -> only missingness speaks
        rows[c] = (miss, ks)
    d = pd.DataFrame(rows, index=["miss_diff", "ks"]).T
    d["drift"] = d.max(axis=1)
    return d


def shift_filter(Xtr: pd.DataFrame, Xte: pd.DataFrame, study: np.ndarray, min_n: int = 60,
                 severe: float = 0.5, baseline_max: float = 0.25, max_drop_frac: float = 0.25):
    """Return (columns_to_drop, report). Does nothing (empty drop list) unless both studies have >= min_n test patients.

    severe        trial-vs-train drift needed to flag a feature (max of missing-rate diff and KS distance)
    baseline_max  registry-test-vs-train drift must stay below this, otherwise it is just noisy / the test registry differs too
    max_drop_frac never drop more than this share of the columns (keeps the model usable if something unexpected happens)
    """
    study = np.asarray(study)
    trial, reg = Xte[study == 1], Xte[study == 2]
    if len(trial) < min_n or len(reg) < min_n:
        return [], pd.DataFrame()
    cols = list(Xtr.columns)
    d_trial, d_reg = feature_drift(Xtr[cols], trial[cols]), feature_drift(Xtr[cols], reg[cols])
    rep = pd.DataFrame({"drift_trial": d_trial.drift, "miss_trial": d_trial.miss_diff, "ks_trial": d_trial.ks, "drift_reg": d_reg.drift})
    rep["excess"] = rep.drift_trial - rep.drift_reg
    rep["flag"] = (rep.drift_trial >= severe) & (rep.drift_reg <= baseline_max)
    drop = rep[rep.flag].sort_values("excess", ascending=False).index.tolist()[: int(max_drop_frac * len(cols))]
    return drop, rep.sort_values("excess", ascending=False)
