# Novartis - Breast Cancer Progression Prediction

## Links

- Competition: https://www.kaggle.com/competitions/novartis-breastcancer
- Kaggle workspace slug: `novartis-breastcancer`
- Kaggle CLI slug: `novartis-breastcancer`
- Official pages saved verbatim in `references/` (description, evaluation, data, rules, timeline, prizes, code-requirements).

## Objective

Predict **progression-free survival (PFS) risk** for patients with advanced breast cancer treated on Ribociclib-based regimens,
using only the patient's history plus the first 99 days of treatment. All patients are in the Day-99 landmark risk set
(`PROGRESSDAY > 99`; all feature `*DAY` values <= 99). Secondary goal: learn which early predictors matter.

Featured competition, $50,000 prize pool (1st $12k ... 7 prizes). Winner license: non-exclusive.

## Evaluation

- Metric: **Domain-stratified Harrell's C-index** = 0.5 * C(STUDYTYPE=1) + 0.5 * C(STUDYTYPE=2).
  Per stratum identical to `lifelines.utils.concordance_index(PROGRESSDAY, -prediction, PROGRESS)`. Higher `prediction` = higher risk = earlier progression.
  Ties = 0.5 per pair; equal-time event/event pairs excluded. Only within-stratum ordering matters (cross-study calibration is irrelevant).
- Validation approach: repeated stratified K-fold on the registry cohort (see `LEARNINGS.md`); trial stratum **cannot** be validated locally (no labels).
- Public/private LB: public = 35% of test patients, private = 65%, both stratified across STUDYTYPE.

## Data

- Kaggle input path: `/kaggle/input/novartis-breastcancer/`
- Local data path: `data/` (gitignored; `kaggle competitions download novartis-breastcancer -p data && unzip`)
- Key files:
  - `train.csv` - 1,146 patients, 295 cols, **STUDYTYPE=2 only** (observational registry), targets `PROGRESS`, `PROGRESSDAY`. 52.9% events, median follow-up 772 d.
  - `test.csv` - 293 feature cols. **Public download = 6 synthetic placeholder patients**; at rerun it is replaced by ~920 real patients (~574 STUDYTYPE=2, ~346 STUDYTYPE=1). Read dynamically, never hard-code counts/IDs.
  - `train/` and `test/` tables (keyed by `USUBJID`, 0..n rows per patient): `VS`, `ECOG`, `ECG`, `QS1` (QLQ-C30), `QS2` (QLQ-BR23), `PriorMED`, `PriorRAD`, `PriorSUR`.
  - `sample_submission.csv` - `USUBJID, prediction` filled with 0.0.
- Train/test study shift (official): 59+ study-specific alias columns incl. `THERAPY5` are all-zero in train but active for trial patients; `QRSINTERV`/`PRINTERV` always missing for trial patients.
- Masked column families: `SAESOC_*`, `SAEHLG_*`, `CTCSOC_*`, `CTCHLG_*`, `MHSOC_*`, `MHHLG_*`, `CMATC_*`, `METALOC1-6`, `RECSTATUS1-3` (anonymised indices, consistent semantics across splits).

## Submission

- Expected file: `submission.csv` (must be named exactly that, written by a Kaggle Notebook)
- Required columns: `USUBJID`, `prediction` (finite numeric, one row per `test.csv` patient, no duplicates)
- **Code competition**: submit through a notebook run. CPU/GPU <= 9 h, internet off, public external data/pretrained models allowed. See AGENTS.md at repo root for the `competition_submit_code` pattern if the CLI returns a bare 400.
- Generated outputs: `submissions/` (gitignored `submission*`)
- Validator: `python scripts/validate_submission.py submissions/<file>.csv [data/test.csv]`

## Rules And Constraints

- External data: allowed if public and equally accessible (Reasonableness Standard applies to cost/geo restrictions). Pretrained models allowed.
- Internet: disabled in submission notebooks.
- GPU/TPU: allowed, <= 9 h.
- Team/merge rules: team max 5; merge only if combined submission count <= (3/day x days elapsed).
- Limits: **3 submissions/day**, **2 final submissions**.
- No private code/data sharing outside teams (public forum sharing is fine).
- Dates: start 2026-12-17; entry + team-merger deadline 2027-03-11; final submission 2027-03-18 (11:59 PM UTC).
- Account status: `dalloliogm` has already joined (`userHasEntered=True`), 727 teams as of 2026-12-18.

## Current Baseline

- Local CV (registry OOF): Kaggle-safe 4-model ensemble 0.6297 on the pruned 188-col set (0.6286 before pruning) (`scripts/ensemble_cv.py`); local-only Coxnet+RSF blend 0.627 (`scripts/baseline_cv.py`, needs scikit-survival); XGBoost-Cox 0.616.
- Public LB: **0.70** (ensemble v1 ref 60056535 and v2 ref 60118550; baseline 0.69; top of board ~0.71)
- Notebook/kernel: `dalloliogm/novartis-survival-ensemble` v5 (private; v4 is the submitted one, v5 pending submission), source `notebooks/novartis-survival-ensemble.ipynb` + `.kernel-metadata.json` (embeds `scripts/features.py` + `scripts/shift.py` + `scripts/normalize.py` + `scripts/models_safe.py`; regenerate the notebook if those change). Tutorial notebook `notebooks/novartis-breastcancer-competition-tutorial.ipynb` is local only.
