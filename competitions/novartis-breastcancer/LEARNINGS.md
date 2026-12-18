# Learnings

Capture durable information learned while working on this competition. This is for insights that should guide future modeling and prevent repeated mistakes.

## Data

- Train is **registry only** (STUDYTYPE=2); the hidden test is ~38% interventional trial patients. Trial-only alias columns (`THERAPY5` + ~59 others) are all zero in train; `QRSINTERV`/`PRINTERV` are always missing for trial patients.
- The downloadable `test.csv` has only 6 synthetic patients. Anything fitted/tuned on it is meaningless; code must work for any row count and for patients with no rows in some tables.
- SOC/HLG/ATC count columns are blank (not 0) when the parent count is 0 -> treat blank-with-zero-parent as 0 if modelling counts.

## Target And Metric

- Score = mean of per-STUDYTYPE Harrell C. Only within-study ordering matters; a constant or study-shifted score is irrelevant. Ties cost 0.5/pair - emit continuous (rank-averaged) scores.
- Sign convention: higher prediction = higher risk. `lifelines.concordance_index(T, -pred, E)`.

## Validation

- Local CV can only cover STUDYTYPE=2. Repeat stratified K-fold with several seeds; fold-to-fold noise (~0.003 per repeat, larger across folds) is as large as most gains with 1.1k patients. Public LB (35% of ~920) will be noisy.
- Treat the "trial half" through reasoning/stress tests (mask study-specific features at predict time) rather than a number.

## Leakage And Rules

- Longitudinal rows with day > 99 must not be used; the provided tables are already cut at 99. Features from `PROGRESSDAY` or follow-up length are not available at test.
- No private code/data sharing outside teams; public forum sharing OK.

## Features

- Aggregating the 8 tables (first/last/mean/min/max/delta/baseline + counts) lifts registry C from ~0.57 (clinical-only) to ~0.62.
- Dropping the QoL, ECG or vitals table groups wholesale did not change XGB-Cox CV by more than seed noise (local registry data).

## Models

- Coxnet > RSF ~ XGBoost-Cox in first runs (0.625 vs 0.609 vs 0.616). Differences between models are small; blending gives ~+0.002 over best single.

## Ensembling And Submission Behavior

- Rank-average predictions across models/seeds before writing (scale-free). Validate with `scripts/validate_submission.py`.

## Leaderboard Notes

- Not yet submitted. 3 submissions/day, 2 finals.

## Tooling (this container / repo)

- `uvx kaggle` fails with `ModuleNotFoundError: No module named 'six'` -> use `uvx --index-url https://pypi.org/simple --with six kaggle ...`.
- `kaggle competitions pages` CLI parsing is broken for the positional competition arg in this version; use the Python client: `KaggleApi().competition_list_pages('novartis-breastcancer')`. `scripts/init_competition_workspace.py` therefore cannot fetch description/evaluation/rules pages (it warns) - copy them manually into `references/`.
- Auth: `KAGGLE_API_TOKEN` env var is present in this container and the CLI reports `auth_method: ACCESS_TOKEN` as user `dalloliogm`.
- Local ML env (not in repo): `uv venv` + `uv pip install --index-url https://pypi.org/simple pandas numpy scikit-learn lifelines scikit-survival lightgbm xgboost`.
