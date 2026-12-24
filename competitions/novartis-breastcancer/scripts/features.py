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


def _slope_auc(g: pd.DataFrame, day: str, col: str) -> pd.Series:
    d = g[[day, col]].dropna()
    if len(d) < 2 or d[day].nunique() < 2:
        return pd.Series({"slope30": np.nan, "auc": np.nan})
    x, y = d[day].values.astype(float), d[col].values.astype(float)
    slope = np.polyfit(x, y, 1)[0] * 30.0                      # change per 30 days
    xs = np.r_[x, 99.0]; ys = np.r_[y, y[-1]]                  # carry last value to day 99
    order = np.argsort(xs, kind="stable"); xs, ys = xs[order], ys[order]
    auc = np.trapezoid(ys, xs) / max(xs[-1] - xs[0], 1.0)      # time-weighted mean level over the observed window
    return pd.Series({"slope30": slope, "auc": auc})


def build_extra(split: str, d: Path, index: pd.Index, base: pd.DataFrame) -> pd.DataFrame:
    """Clinically motivated extras: trajectory shape (slope / time-weighted level), prior-therapy timing (treatment-free interval),
    disease-history flags and a few composites. Only rows with day <= 99 are used."""
    out = pd.DataFrame(index=index)
    # ---- longitudinal trajectory shape
    for t, (day, cols) in TABLES.items():
        f = d / split / f"{t}.csv"
        if not f.exists():
            continue
        df = pd.read_csv(f); df = df[df[day] <= 99].sort_values(["USUBJID", day])
        for c in cols:
            if c not in df or df[c].notna().sum() < 10 or c in ("HEIGHT", "QTINTERCAT"):
                continue
            r = df.groupby("USUBJID").apply(lambda g, c=c, day=day: _slope_auc(g, day, c), include_groups=False)
            out[f"{t}_{c}_slope30"] = r["slope30"]; out[f"{t}_{c}_auc"] = r["auc"]
        if t == "ECOG":
            g = df.groupby("USUBJID")["ECOG"]
            out["ECOG_ge1_frac"] = g.apply(lambda v: (v >= 1).mean()); out["ECOG_worsened"] = (g.max() > g.first()).astype(float)
        if t == "VS":
            vs = df.groupby("USUBJID")
            out["VS_pulsepress_mean"] = (vs["SYSBP"].mean() - vs["DIABP"].mean())
            w0, w1 = vs["WEIGHT"].first(), vs["WEIGHT"].last()
            out["VS_weight_pctchange"] = (w1 - w0) / w0 * 100.0
    # QoL composite (global health, functioning, 100 - symptom burden)
    q = [f"QS1_SCORE1_auc", f"QS1_SCORE2_auc"]
    if all(c in out for c in q) and "QS1_SCORE3_auc" in out:
        out["QOL_composite_auc"] = (out["QS1_SCORE1_auc"] + out["QS1_SCORE2_auc"] + (100 - out["QS1_SCORE3_auc"])) / 3
    # ---- prior therapy timing (days are relative to baseline; negative = before treatment start)
    ev = []   # (USUBJID, start, end)
    for name, sc, ec in [("MED", "PTMEDSTARTDAY", "PTMEDENDDAY"), ("RAD", "RADIOSTARTDAY", "RADIOENDDAY"), ("SUR", "SURGERYDAY", None)]:
        df = pd.read_csv(d / split / f"Prior{name}.csv")
        e_ = df[ec] if ec else df[sc]
        ev.append(pd.DataFrame({"USUBJID": df.USUBJID, "start": df[sc], "end": e_.fillna(df[sc]), "mod": name}))
        g = df.groupby("USUBJID")
        out[f"{name}_present"] = g.size().reindex(index).notna().astype(float)
        if ec:
            out[f"{name}_last_end"] = g[ec].max()
            out[f"{name}_dur_mean"] = (df[ec] - df[sc]).groupby(df.USUBJID).mean()
    ev = pd.concat(ev); g = ev.groupby("USUBJID")
    out["PRIOR_n_modalities"] = ev.groupby("USUBJID")["mod"].nunique()
    out["PRIOR_last_event_day"] = g["end"].max(); out["PRIOR_first_event_day"] = g["start"].min()
    out["PRIOR_tfi"] = -out["PRIOR_last_event_day"]                      # treatment-free interval before baseline
    out["PRIOR_span"] = out["PRIOR_last_event_day"] - out["PRIOR_first_event_day"]
    med = pd.read_csv(d / split / "PriorMED.csv").sort_values(["USUBJID", "PTMEDSTARTDAY"])
    out["MED_last_class"] = med.groupby("USUBJID")["PTMEDNAM"].last()
    out["MED_last_set"] = med.groupby("USUBJID")["PTMEDSET"].last()
    out["MED_last_resp"] = med.groupby("USUBJID")["PTMEDBRESP"].last()
    out["SUR_residual_any"] = (pd.read_csv(d / split / "PriorSUR.csv").assign(r=lambda x: (x.SURGERYRESIDIS == 1)).groupby("USUBJID").r.max())
    out = out.reindex(index).astype(float)
    for c in [c for c in out.columns if c.endswith("_present")]:
        out[c] = out[c].fillna(0)
    out["PRIOR_n_modalities"] = out["PRIOR_n_modalities"].fillna(0)
    # ---- disease history from the base table
    if "STAGEINITDAY" in base:
        out["DX_years_since_dx"] = -base["STAGEINITDAY"] / 365.25
        out["DX_denovo_like"] = ((base.get("STAGEINIT") == 8) | (out["PRIOR_n_modalities"] == 0)).astype(float)
    if {"STAGEBSL", "STAGEINIT"} <= set(base):
        out["DX_stage_progression"] = base["STAGEBSL"] - base["STAGEINIT"]
    metaloc = [c for c in base.columns if c.startswith("METALOC")]
    if metaloc:
        out["DX_n_metasites"] = base[metaloc].sum(axis=1, min_count=1)
    for fam in ("SAESOC", "CTCSOC", "MHSOC"):
        cols = [c for c in base.columns if c.startswith(fam + "_")]
        if cols:
            out[f"{fam}_n_distinct"] = (base[cols].fillna(0) > 0).sum(axis=1)
    return out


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


def build_features(split: str, data_dir: Path | None = None, extras: bool = False) -> pd.DataFrame:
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
    if extras:
        X = pd.concat([X, build_extra(split, d, X.index, base)], axis=1)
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


def prune_sparse_families(cols):
    """Drop the masked MedDRA HLG/SOC count columns (~1-2% non-zero, |C-0.5| < 0.035 each). Paired 10x5-fold CV: +0.002 blend C, 191 fewer columns."""
    return [c for c in cols if "HLG" not in c and not ("SOC_" in c and "n_distinct" not in c)]


def hedge_columns(cols, drop_ecg_qs=True):
    """Hedge feature set (95 of the 188 shipped columns): baseline disease/demographics, prior-treatment history, vitals and ECOG only.

    Dropped: (1) families whose values depend on *how a study records/reports* rather than on the patient - concomitant-medication
    ATC flags (CMATC_*), medication/history/adverse-event counts (CMCOUNT, MHCOUNT, SAECOUNT, CTCCOUNT, SAE_per_CTC), the ribociclib
    adverse-event action flag (AEACNRIB) and the treatment-arm flags (THERAPY*); (2) the ECG and questionnaire (QS1/QS2) aggregates,
    which are noise for registry PFS: dropping them gains +0.0102 +- 0.0009 blend C (paired, 6 fresh-seed 5-fold repeats,
    scripts/family_ablation.py) and removes the features most exposed to trial/registry measurement differences.
    """
    exact = {"CMCOUNT", "MHCOUNT", "SAECOUNT", "CTCCOUNT", "SAE_per_CTC", "AEACNRIB"}
    bad = ("CMATC_", "THERAPY") + (("ECG_", "QS1_", "QS2_") if drop_ecg_qs else ())    # drop_ecg_qs=False: probe that puts ECG/QS back (165 cols)
    return [c for c in cols if c not in exact and not c.startswith(bad)]


TARGETS = ["PROGRESS", "PROGRESSDAY"]


def split_xy(X: pd.DataFrame):
    y_event = X["PROGRESS"].astype(int).values
    y_time = X["PROGRESSDAY"].astype(float).values
    return X.drop(columns=TARGETS), y_event, y_time
