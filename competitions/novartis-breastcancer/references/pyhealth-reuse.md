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
- No validation-based early stopping in the model API; for small tabular cohorts the epoch count dominates generalisation (see above).
- DeepHit is built around the competing-risks grid and `CompetingRisksPreprocessor` units; a single-risk, quantile-binned convenience path would be handy.
