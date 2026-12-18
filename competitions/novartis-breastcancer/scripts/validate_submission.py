#!/usr/bin/env python3
"""Validate a Novartis submission.csv against test.csv.

Usage: python scripts/validate_submission.py submissions/submission_x.csv [path/to/test.csv]
Checks: exact columns, one row per test USUBJID, no duplicates, finite numeric predictions,
and warns on constant / tied predictions (ties score 0.5 per pair).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def main() -> int:
    sub_path = Path(sys.argv[1])
    test_path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parents[1] / "data" / "test.csv"
    sub, test = pd.read_csv(sub_path), pd.read_csv(test_path, usecols=["USUBJID", "STUDYTYPE"])
    errs = []
    if list(sub.columns) != ["USUBJID", "prediction"]:
        errs.append(f"columns must be ['USUBJID','prediction'], got {list(sub.columns)}")
    else:
        if sub.USUBJID.duplicated().any():
            errs.append("duplicate USUBJID")
        if set(sub.USUBJID) != set(test.USUBJID):
            errs.append(f"USUBJID mismatch: missing={len(set(test.USUBJID) - set(sub.USUBJID))} extra={len(set(sub.USUBJID) - set(test.USUBJID))}")
        if not pd.api.types.is_numeric_dtype(sub.prediction) or not np.isfinite(sub.prediction.astype(float)).all():
            errs.append("prediction must be finite numeric (no NaN/Inf/strings/bools)")
        elif sub.prediction.nunique() < len(sub) * 0.9:
            print(f"WARN: only {sub.prediction.nunique()} unique predictions for {len(sub)} rows (ties hurt C-index)")
        m = sub.merge(test, on="USUBJID")
        for st, g in m.groupby("STUDYTYPE"):
            print(f"STUDYTYPE={st}: n={len(g)}, prediction range [{g.prediction.min():.3f}, {g.prediction.max():.3f}]")
    for e in errs:
        print("ERROR:", e)
    print("OK" if not errs else "FAILED", f"({len(sub)} rows)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
