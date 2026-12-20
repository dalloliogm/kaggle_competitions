# PyHealth 2.2.0 reuse notes (Novartis breast-cancer PFS, 2026-12-19)

Context: tabular right-censored survival, 1,146 patients x ~190 features, metric = Harrell C within STUDYTYPE, **Kaggle notebook with no internet**
(no `pip install pyhealth`; torch is available, scikit-survival is not). PyHealth is MIT licensed, so code can be adapted with attribution.
Inspected from the PyPI wheel (source read; models were **not** instantiated through PyHealth, only the pure functions were executed).

## What was reused / adapted

| PyHealth piece | Reuse | Where | Verified |
| --- | --- | --- | --- |
| `models/deepcoxph.py::cox_partial_llk_loss` (logcumsumexp + Breslow tie groups) | copied with minor edits | `scripts/models_torch.py` | trains; CV below |
| `DeepCoxPH` architecture (MLP, no final bias, Cox loss) | reimplemented in plain torch | `models_torch.deep_cox` | CV 0.607 |
| `models/deephit.py` joint softmax over bins + event-free tail, censored = remaining mass, exp ranking penalty | reimplemented single-risk, plain MLP | `models_torch.deephit_sr` | CV 0.604 |
| `metrics/survival.py::concordance_index` (chunked numpy, pure numpy module) | usable as is | not wired in (we have `harrell_c`) | identical to lifelines and to our `harrell_c` on 200 tie-heavy random cases (max abs diff 0); ~same speed at n=1,146 |

## Result: neural survival nets did not help here
Repeated 4x5-fold registry CV, pruned robust feature set (188 cols), tuned lightly:

| Model | C |
| --- | --- |
| ExtraTrees on Cox martingale residuals | 0.6285 |
| XGBoost Cox / XGBoost AFT / ridge Cox | 0.62 / 0.619 / 0.619 |
| `deep_cox` (16 hidden, dropout .5, wd .1, 40 epochs, 5-seed mean) | 0.607 |
| `deephit_sr` (16 hidden, sigma .5, alpha .8, 30 epochs, 5-seed mean) | 0.604 |
| current 4-model blend | 0.6298 |
| blend + deep_cox / + deephit_sr / + both (paired) | -0.0019 / -0.0022 / -0.0041 |

With ~900 training patients per fold the nets overfit quickly (default-ish settings 100-250 epochs gave 0.58-0.59; 20-40 epochs with heavy
dropout/weight decay gave ~0.605). They are weaker than trees/linear Cox and *hurt* an equal-weight rank blend. Not shipped to Kaggle.

## Friction points (possible upstream improvements)
- Importing `pyhealth.models.*` pulls the whole package (torch>=2.10, polars, rdkit, transformers, ...), which is impractical offline on Kaggle.
  The Cox loss and `concordance_index` are pure functions and would be easier to reuse from a light module (e.g. `pyhealth.metrics.survival` already is).
- No sklearn-style tabular wrapper (`fit(X, time, event)` / `predict_risk(X)`) for DeepCoxPH/DeepHit; per docstring `DeepCoxPH(None, input_dim=...)`
  accepts raw tensors but expects finite inputs (no NaN handling), while the DeepHit/NeuralFineGray `missing_mask` embedding idea is not available for Cox.
- (Corrected 2026-12-20) The model API itself has no early stopping, but the PyHealth `Trainer` does: `train(..., monitor="loss", monitor_criterion="min", patience=N)`. The native-pipeline notebook below uses it; it matched the best fixed epoch count (0.593 vs 0.592 at 80 epochs, 3 folds).
- DeepHit is built around the competing-risks grid and `CompetingRisksPreprocessor` units; a single-risk, quantile-binned convenience path would be handy.

## Native PyHealth pipeline (2026-12-20): `notebooks/novartis-pyhealth-exploration.ipynb`
Unlike the plain-torch ports above, this notebook installs PyHealth 2.2.0 (Internet on) and uses it end to end: a YAML `BaseDataset`
(static `clinical` table + timestamped `vs/ecog/ecg/qs1/qs2` event tables, day offsets mapped to `2000-01-01 + d`), a `BaseTask` using
`patient.get_events(table, start=, end=)` for the 99-day window, `set_task(split=SubjectSplit(...))` (processors fit on training patients),
`Trainer` with validation early stopping, and `pyhealth.metrics.survival` (`concordance_index`, `cumulative_dynamic_auc`).
Registry CV (2 x 5 folds, 206 simple features, ~900 train patients/fold; this is NOT our tuned feature set):

| Model | C |
| --- | --- |
| XGBoost `survival:cox` (reference) | 0.6119 |
| PyHealth DeepCoxPH / DeepHit / SurvivalMDN | 0.5788 / 0.5784 / 0.5769 |
| blend of the 3 PyHealth nets | 0.5863 |
| blend of 3 PyHealth nets + XGBoost | 0.6000 |

Paired vs XGBoost: nets -0.033 to -0.035 (se 0.004-0.010); adding them to XGBoost -0.012 (se 0.005). Same conclusion as the ported nets: not competitive.
Gotchas found: after a shuffled DataLoader has been iterated, every new pass over a `SampleDataset` is a new permutation (read all fields in ONE pass or features/labels
decouple); each model reads different label keys/units (`time` vs `duration`); Trainer is very verbose and, in a notebook, every tqdm bar becomes a widget (first Kaggle run saved a 72 MB notebook; fixed by forcing `disable=True` on the tqdm classes, `TQDM_DISABLE=1` is not enough). Write the working CSV copies outside `/kaggle/working`, or the kernel output republishes competition data.
Not tested: installing PyHealth offline inside a code-competition rerun (torch pin >= 2.10 may not match the Kaggle image).
