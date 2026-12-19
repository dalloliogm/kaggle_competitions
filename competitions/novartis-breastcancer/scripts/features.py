"""Feature builder for the Novartis breast-cancer PFS competition.

Works locally (data/) and on Kaggle (/kaggle/input/novartis-breastcancer/).
Everything is computed per patient from rows with day <= 99, so train and test are
treated identically. Test tables are read dynamically (hidden test has ~920 patients,
the public download only 6 synthetic ones).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

TABLES = {  # table -> (day column, numeric value columns)
    "VS": ("VSTESTDAY", ["HRTRATE", "DIABP", "SYSBP", "WEIGHT", "HEIGHT"]),
    "ECOG": ("ECOGDAY", ["ECOG"]),
    "ECG": ("ECGDAY", ["QTCFTIME", "QTINTERV", "QTINTERCAT", "QRSINTERV", "PRINTERV", "RRINTERV", "EGHEARTRAT"]),
    "QS1": ("QSDAY", ["SCORE1", "SCORE2", "SCORE3"]),
    "QS2": ("QSDAY", ["SCORE4", "SCORE5"]),
}


def find_data_dir() -> Path:
    cands = [Path("/kaggle/input/novartis-breastcancer"), Path("data"), Path("competitions/novartis-breastcancer/data"), Path("../data")]
    if "__file__" in globals():  # not defined when embedded in a notebook cell
        cands.append(Path(__file__).resolve().parents[1] / "data")
    k = Path("/kaggle/input")
    if k.exists():  # mount point differs between Kaggle runtimes -> search for it
        cands += sorted(f.parent for f in k.rglob("train.csv") if (f.parent / "train").is_dir())
    for p in cands:
        if (p / "train.csv").exists():
            return p
    raise FileNotFoundError("novartis-breastcancer data not found")


def _agg_longitudinal(df: pd.DataFrame, name: str, day: str, cols: list[str]) -> pd.DataFrame:
    """Per-patient first / last / mean / min / max / slope / n of each value column."""
    df = df[df[day] <= 99].sort_values(["USUBJID", day])
    g = df.groupby("USUBJID")
    out = pd.DataFrame(index=g.size().index)
    out[f"{name}_n"] = g.size()
    out[f"{name}_lastday"] = g[day].max()
    out[f"{name}_firstday"] = g[day].min()
    for c in cols:
        if c not in df or df[c].notna().sum() == 0:
            continue
        out[f"{name}_{c}_first"] = g[c].first()
        out[f"{name}_{c}_last"] = g[c].last()
        out[f"{name}_{c}_mean"] = g[c].mean()
        out[f"{name}_{c}_min"] = g[c].min()
        out[f"{name}_{c}_max"] = g[c].max()
        out[f"{name}_{c}_delta"] = out[f"{name}_{c}_last"] - out[f"{name}_{c}_first"]
        # baseline-ish value: last observation at/before day 7
        early = df[df[day] <= 7].groupby("USUBJID")[c].last()
        out[f"{name}_{c}_bsl"] = early
    return out


def _agg_prior(df: pd.DataFrame, name: str, start: str | None, cat_cols: list[str]) -> pd.DataFrame:
    g = df.groupby("USUBJID")
    out = pd.DataFrame(index=g.size().index)
    out[f"{name}_n"] = g.size()
    if start and start in df:
        out[f"{name}_earliest_start"] = g[start].min()
        out[f"{name}_latest_start"] = g[start].max()
    for c in cat_cols:
        if c in df:
            for v, sub in df.dropna(subset=[c]).groupby(c):
                out[f"{name}_{c}_{int(v)}"] = sub.groupby("USUBJID").size()
    return out.fillna({k: 0 for k in out.columns if k.endswith(tuple("0123456789")) or k.endswith("_n")})


def is_count_col(c: str) -> bool:
    """Per-category prior-therapy counts (MED_PTMEDNAM_3, RAD_RADIOLOC_2, ...): no matching row means 0, not unknown."""
    return c.startswith(("MED_", "RAD_", "SUR_")) and c.rsplit("_", 1)[-1].isdigit()


def align_columns(X: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Reindex to the training columns. A category column absent from this split is all-zero, not all-NaN."""
    out = X.reindex(columns=cols)
    for c in cols:
        if c not in X.columns and (is_count_col(c) or c.endswith("_n")):
            out[c] = 0.0
    return out


def build_features(split: str, data_dir: Path | None = None) -> pd.DataFrame:
    """Return one row per USUBJID (index) with numeric features for split in {train, test}."""
    d = Path(data_dir) if data_dir else find_data_dir()
    base = pd.read_csv(d / f"{split}.csv").set_index("USUBJID")
    parts = [base]
    for t, (day, cols) in TABLES.items():
        f = d / split / f"{t}.csv"
        parts.append(_agg_longitudinal(pd.read_csv(f), t, day, cols) if f.exists() else pd.DataFrame(index=base.index))
    parts.append(_agg_prior(pd.read_csv(d / split / "PriorMED.csv"), "MED", "PTMEDSTARTDAY", ["PTMEDNAM", "PTMEDSET", "PTMEDBRESP", "PTMEDREAS"]))
    parts.append(_agg_prior(pd.read_csv(d / split / "PriorRAD.csv"), "RAD", "RADIOSTARTDAY", ["RADIOSET", "RADIOLOC"]))
    parts.append(_agg_prior(pd.read_csv(d / split / "PriorSUR.csv"), "SUR", "SURGERYDAY", ["SURGERYRESIDIS"]))
    X = pd.concat(parts, axis=1).reindex(base.index).copy()
    # count-style columns: patients with no rows get 0 rather than NaN
    for c in [c for c in X.columns if c.endswith("_n") or is_count_col(c)]:
        X[c] = X[c].fillna(0)
    # simple derived features
    if {"VS_WEIGHT_last", "VS_HEIGHT_last"} <= set(X):
        X["BMI"] = X["VS_WEIGHT_last"] / (X["VS_HEIGHT_last"] / 100) ** 2
    X["SAE_per_CTC"] = X["SAECOUNT"] / (X["CTCCOUNT"] + 1)
    return X



def robust_columns(cols):
    """Drop QRS/PR ECG aggregates (always missing for trial patients) and visit-count/visit-day features (can encode the protocol schedule)."""
    bad = ("ECG_QRSINTERV", "ECG_PRINTERV")
    sched = ("_n", "_firstday", "_lastday")
    return [c for c in cols if not c.startswith(bad) and not (c.endswith(sched) and c.split("_")[0] in {"VS", "ECOG", "ECG", "QS1", "QS2"})]


TARGETS = ["PROGRESS", "PROGRESSDAY"]


def split_xy(X: pd.DataFrame):
    y_event = X["PROGRESS"].astype(int).values
    y_time = X["PROGRESSDAY"].astype(float).values
    return X.drop(columns=TARGETS), y_event, y_time
