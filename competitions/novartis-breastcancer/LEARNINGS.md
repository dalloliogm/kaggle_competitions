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

- **Column-alignment bug (fixed 2026-12-19):** per-category prior-therapy counts (`MED_PTMEDNAM_4`, `RAD_RADIOLOC_3`, ...) exist only if the category occurs in that split, and patients with no row in a prior table got NaN instead of 0. `reindex(columns=keep)` would have turned a missing category into all-NaN on the hidden test. Use `align_columns()`; counts now fill with 0. CV unchanged (4-model blend 0.6277). The Kaggle kernel `novartis-survival-ensemble` v1 predates this fix; v2 should be pushed before the final selection.
- Placeholder trial patients (3): only `QRSINTERV`/`PRINTERV` aggregates are fully missing where train is mostly observed; `THERAPY5`, `CMATC_2`, `CMATC_3` are non-zero where train is constant; essentially no other out-of-range values (placeholder set is too small to say more).

- Aggregating the 8 tables (first/last/mean/min/max/delta/baseline + counts) lifts registry C from ~0.57 (clinical-only) to ~0.62.
- Dropping the QoL, ECG or vitals table groups wholesale did not change XGB-Cox CV by more than seed noise (local registry data).

- **Where the signal is (univariate C, registry):** prior-therapy timing (`MED_latest_start` 0.613, `MED_earliest_start` 0.603, `RAD_*_start` 0.585), metastatic site `METALOC4` 0.567, number of prior regimens `MED_n` 0.556, age group, systolic BP, QoL functioning/global (0.54-0.46), ECOG max/last 0.54. Higher (more recent) prior-therapy start day means higher risk (short treatment-free interval).
- **Where it is not:** the 133 `*HLG_*` and 58 `*SOC_*` MedDRA count columns are ~1-2% non-zero with |C-0.5| <= 0.033 each; 219 of 379 columns have |C-0.5| < 0.01. Count totals (`SAECOUNT`, `CTCCOUNT`, `MHCOUNT`, `CMCOUNT`) are ~0.50-0.52. Dropping the MedDRA family columns is a small paired gain (+0.002), mostly for the linear model (ridge 0.612 -> 0.618).
- Trajectory slope/AUC, treatment-free interval, time-since-diagnosis, ECOG worsening flags etc. were added (`build_extra`) and did not move CV: registry CV seems saturated near 0.63 with these model classes and ~1.1k patients (paired noise se ~0.0005, run-to-run sd ~0.003).

## Models

- Coxnet > RSF ~ XGBoost-Cox in first runs (0.625 vs 0.609 vs 0.616). Differences between models are small; blending gives ~+0.002 over best single.
- Kaggle-safe zoo (robust cols): ExtraTrees on Cox **martingale residuals** (min_samples_leaf 40) 0.625 > XGB-Cox depth 2 0.621 ~ XGB-AFT 0.620 > ridge Cox 0.612 > LightGBM-on-martingale 0.605. Strong regularisation (shallow trees, big leaves, ridge) wins with 1.1k patients / ~400 noisy columns.
- Neural survival nets (Cox MLP, DeepHit) are clearly weaker than trees/ridge here (0.604-0.607 vs 0.619-0.629) and overfit fast: 100-250 epochs gave 0.58-0.59, 20-40 epochs with dropout .5 / wd .1 gave ~0.605. Adding them to the rank blend lowers it (-0.002 to -0.004). Fewer, more regularised members beat more members.
- ExtraTrees-on-residuals: deviance residual beats martingale (+0.002 at equal leaf), and strong leaf regularisation matters (leaf 25: -0.003, 40: base, 90: +0.004, 130: +0.001, 180: collapse because ~900 training rows). Bootstrap/RandomForest hurt (-0.013 to -0.018): ET with all rows and random thresholds is the right smoother here.
- XGBoost `survival:aft` needs `base_score=log(median time)`; with the default it scored 0.56 instead of 0.62.
- Blends of 2-4 of these models land at 0.628-0.629; subset differences are noise. Don't pick the "best subset" from the same OOF.

## Ensembling And Submission Behavior

- Rank-average predictions across models/seeds before writing (scale-free). Validate with `scripts/validate_submission.py`.

## Shift Robustness

- Rerun logs are not visible, so shift handling must be automatic and fail-safe: `shift_filter` is a no-op below 60 test patients per study (so with the 6-patient placeholder it does nothing) and never drops more than 25% of columns.
- Registry test patients act as a free noise baseline for drift (same population as train); only features that drift for trial but not for registry are dropped.
- In `scripts/shift_sim.py` (injected QRS/PR missingness, protocol-like visit counts, a moderate +4 kg weight shift) the models barely care: C on pseudo-trial is unchanged with or without the filter, and the manual robust set costs ~0.001. This says the pipeline is not fragile to those particular distortions, not that trial performance is good. The distortions are assumptions.
- Within-stratum C is robust to mild monotone study effects: a 0.5 sd shift on 30% of features barely moves predictions (Spearman 0.97-1.0). Only a harsh shift (all features, +-1 sd, scale 0.5-2) hurts, and then mainly ridge-Cox and XGB-Cox (-0.007); ExtraTrees-on-martingale is insensitive. Quantile alignment within each study recovers the loss and costs nothing when there is no shift.
- A fake hidden-size test built from held-out train patients (446 patients, half labelled STUDYTYPE=1) is the only way to exercise the engaged rerun path locally (filter + alignment + submission asserts): copy the notebook next to a fake `data/` dir (see APPROACHES). Result C 0.622 per fake study.
- PyHealth 2.2.0 (reviewed 2026-12-19): has DeepCoxPH/DeepHit/survival-MDN etc. but needs torch>=2.10, polars, rdkit, transformers and its own SampleDataset pipeline; its code mapping is useless with masked MedDRA/ATC indices. Not worth installing offline; reimplement the Cox-MLP in plain torch if wanted.
- PyHealth native pipeline (2026-12-20, `notebooks/novartis-pyhealth-exploration.ipynb`, installs PyHealth with Internet on): the event-table/`get_events(start,end)`/`set_task(split=SubjectSplit)` workflow fits this data well, but its nets score 0.577-0.579 registry-CV vs 0.612 for XGBoost Cox on the same 206 simple features. Beware: iterating a `SampleDataset` after a shuffled DataLoader gives a new permutation each pass - read features and labels in a single pass.

## Leaderboard Notes

- 2026-12-19: ensemble v2 (alignment fix + shift filter engaged on the hidden test) also **0.70**; the filter did not break anything and did not visibly help.
- 2026-12-18: ensemble (registry CV 0.629) scored **0.70** public; XGB-Cox baseline (CV 0.616) scored 0.69. LB shows 2 decimals, so differences < 0.01 are invisible.
- (earlier) XGB-Cox baseline (registry CV 0.616) scored **0.69** public. Top ~0.71 on day 2. Public score above local registry CV is plausible because the trial stratum and the 35% public subset differ; do not over-read it.
- 3 submissions/day, 2 finals.

## Tooling (this container / repo)

- **Kaggle runtime**: data mounts at `/kaggle/input/competitions/novartis-breastcancer/` (not `/kaggle/input/novartis-breastcancer/`); `find_data_dir()` now searches `/kaggle/input` recursively. Kaggle's image has **no scikit-survival** (and lifelines is not guaranteed) -> keep Kaggle notebooks to numpy/pandas/sklearn/xgboost, guard sksurv imports. Internet is off, so no pip install.
- Submit a completed kernel version with `KaggleApi().competition_submit_code(file_name='submission.csv', competition='novartis-breastcancer', kernel='dalloliogm/novartis-baseline-submission', kernel_version=N, message=...)`; scoring takes ~1-2 min here. Push with `scripts/kaggle_push_notebook.sh <nb> <owner/slug>` (uses the sidecar `*.kernel-metadata.json`, which lists `competition_sources`).
- `uvx kaggle` fails with `ModuleNotFoundError: No module named 'six'` -> use `uvx --index-url https://pypi.org/simple --with six kaggle ...`.
- `kaggle competitions pages` CLI parsing is broken for the positional competition arg in this version; use the Python client: `KaggleApi().competition_list_pages('novartis-breastcancer')`. `scripts/init_competition_workspace.py` therefore cannot fetch description/evaluation/rules pages (it warns) - copy them manually into `references/`.
- Auth: `KAGGLE_API_TOKEN` env var is present in this container and the CLI reports `auth_method: ACCESS_TOKEN` as user `dalloliogm`.
- Local ML env (not in repo): `uv venv` + `uv pip install --index-url https://pypi.org/simple pandas numpy scikit-learn lifelines scikit-survival lightgbm xgboost`.
- ECG and questionnaire (QS1/QS2) aggregates hurt registry PFS prediction: dropping both = +0.0102 +- 0.0009 blend C (paired, 6 fresh-seed repeats; 0.6302 -> 0.6403). ECOG is the opposite (dropping it -0.009). Check feature *families* with paired ablations; per-feature screening missed this (each column looked mildly informative).
- Pairwise-ranking objectives (logistic surrogate of Harrell's C, linear and XGBoost-custom) reproduce their Cox counterparts (0.6275 vs 0.6272, 0.6307 vs 0.6311) and add nothing to the blend: with ~1.1k patients the Cox partial likelihood already extracts the ranking information. Strong L2 matters for the linear version (best l2=0.4; 0.005 gives 0.613).
- Registry CV gains do not necessarily transfer to the public LB: the hedge (95 cols, registry CV +0.010 over v5) scored 0.69 vs v5's 0.70. The public score mixes registry and trial patients and shows 2 decimals, so it cannot separate small differences, but it is a warning that the dropped families (ECG/QS/CMATC/THERAPY/counts) may carry trial signal or that the CV gain is registry-specific. Do not replace v5 with the hedge on registry CV alone.
- Importance weighting toward unlabeled target patients hurts or does nothing in simulation (selection on label-free PC directions): -0.009 at domain AUC 0.63, never positive, even tempered; the cross-fitted AUC<0.6 safety valve correctly stays off without shift. Reweighting only helps when the model is misspecified in the target region - not observed here.
- Public LB ordering (probe 165 cols 0.71 > v5 188 cols 0.70 > hedge 95 cols 0.69) is the reverse of registry CV for the ECG/QS question (dropping them +0.010 CV). The public set contains trial patients, so ECG/QS aggregates may be informative there even though they are noise for registry PFS. Treat registry CV as necessary but not sufficient; prefer the feature set that also holds up on the public LB, and keep in mind the 0.01 resolution.
