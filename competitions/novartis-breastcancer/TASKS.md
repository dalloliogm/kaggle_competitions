# Tasks

## Current Goal

Get a first valid notebook submission in, then build a **study-robust** survival ensemble. Half of the score is the trial stratum, which has
no training labels, so shift-robustness decisions matter more than squeezing the registry CV.

## Next Experiments

1. ~~Baseline anchor (0.69)~~ and ~~Kaggle-safe ensemble (0.70)~~ done. Next: improve the strongest single model (ExtraTrees on martingale residuals) and add genuinely different learners (e.g. survival trees via sklearn on pseudo-observations, MLP Cox, pairwise-ranking objective).
2. Study-robust feature set: drop `QRSINTERV`/`PRINTERV` aggregates, visit-count/day features that may encode the study, and train-constant alias columns; compare registry CV and masked-feature stress test.
3. Model zoo with rank-averaging: Coxnet, RSF, GBM-Cox (xgboost/lightgbm), AFT (Weibull), ExtraSurvivalTrees, simple NN (DeepSurv-like).
4. Longitudinal features beyond first/last: AUC over days 0-99, early-vs-late slope, ECOG>=1 flag, QoL change from baseline, weight loss %, dose-action (`AEACNRIB`), time-since-prior-therapy (`STAGEINITDAY`, prior start days).
5. Domain adaptation using the unlabeled test cohort at rerun time (adversarial validation train-vs-test, importance weighting, pseudo-labels) - only lever that touches STUDYTYPE=1.
6. Check external knowledge: published PFS prognostic factors for HR+/HER2- mBC on ribociclib (MONALEESA, CompLEEment-1 / registry data) for feature priors and sanity checks.
7. Per `docs/kaggle-competition-lessons.md`: consider hard-negative / uncertain-case review only if labels turn out noisy; here labels are clean survival outcomes, so prioritise grouped OOF + shift tests over manual annotation.

## Done

- 2026-12-18: workspace initialised on `main`; official pages saved to `references/`; data downloaded to `data/` (gitignored).
- 2026-12-18: `scripts/features.py` (table -> patient features), `scripts/baseline_cv.py` (Coxnet + RSF repeated CV), `scripts/validate_submission.py`.
- 2026-12-18: tutorial notebook `notebooks/novartis-breastcancer-competition-tutorial.ipynb` (executed on synthetic fallback and on real data; not uploaded).

- 2026-12-18: kernel `dalloliogm/novartis-baseline-submission` v2 pushed, run COMPLETE, submitted: public LB 0.69 (ref 60055983).
- 2026-12-18: Kaggle-safe ensemble built (`scripts/models_safe.py`, `scripts/ensemble_cv.py`), kernel `dalloliogm/novartis-survival-ensemble` v1 submitted: public LB 0.70 (ref 60056535).
- 2026-12-19: fixed train/test column alignment (`align_columns`); added `scripts/shift.py` (label-free test-time shift filter) and `scripts/shift_sim.py` (simulation); kernel `dalloliogm/novartis-survival-ensemble` v2 submitted (0.70, ref 60118550). PyHealth 2.2.0 reviewed: not usable here (see LEARNINGS).
- 2026-12-19: registry feature study (`scripts/feature_cv.py`, `build_extra`): pruning sparse HLG/SOC columns +0.002; new clinical extras no gain. Kernel v3 (188 cols) submitted, public 0.70 (ref 60121844).
- 2026-12-19: per-study quantile alignment (`scripts/normalize.py`, `scripts/norm_sim.py`) added; full pipeline verified end to end on a 446-patient fake hidden test; kernel v4 submitted, public 0.70 (ref 60122972).
- 2026-12-19: tried PyHealth-derived torch nets (Cox MLP, DeepHit single-risk): 0.604-0.607 alone, hurt the blend; see `references/pyhealth-reuse.md`. Not shipped.
- 2026-12-19: ExtraTrees tuned (deviance residual target, leaf 90): +0.004 alone / +0.002 in blend on fresh CV seeds. Kernel v5 pushed and verified on Kaggle (blend CV 0.6312, output valid) but submitted 2026-12-20: public 0.70 (ref 60137710), same as v1-v4 at the 2-decimal display.

## Questions

- How is the hidden trial cohort's follow-up/censoring structure different (trial = scheduled visits, tighter progression assessment)? Affects whether visit-pattern features transfer.
- Do public notebooks/discussion reveal anything about the trial stratum (e.g. which features shift)? Check Discussion/Code tabs.
- Are Kaggle images shipping `scikit-survival`/`lifelines`? Verify on first notebook run, else vendor or avoid.
- 2026-12-20: built `notebooks/novartis-pyhealth-exploration.ipynb` (native PyHealth 2.2.0 dataset/task/Trainer/metrics + DeepCoxPH/DeepHit/SurvivalMDN vs XGBoost Cox); pushed as private kernel `dalloliogm/novartis-pyhealth-exploration` (Internet on) for the user to publish.
- 2026-12-22: family ablation found ECG/QS aggregates are noise (+0.010 C when dropped); built the hedge ensemble (95 cols via `features.hedge_columns`, shift filter on, quantile alignment off): `notebooks/novartis-hedge-ensemble.ipynb`, kernel `dalloliogm/novartis-hedge-ensemble`.
- 2026-12-22: pairwise-ranking models (rank_linear, rank_xgb) match Cox singles and add nothing to the blend; not shipped (see APPROACHES.md Tried).
- 2026-12-22: hedge submission 60272365 scored 0.69 public (v5: 0.70); registry CV did not transfer. Keep v5 as the primary candidate.
- 2026-12-24: shift adaptation via importance weighting (`scripts/adapt.py`, `scripts/adapt_sim.py`) tested in simulation: no gain (-0.002 to -0.009 under covariate shift); not shipped. `models_safe` models gained an optional `w=` weight argument (default behaviour unchanged).
- 2026-12-24: probe submission 60407493 (`dalloliogm/novartis-hedge-probe-ecgqs`, hedge + ECG/QS restored, 165 cols) submitted; read its public score to see which dropped family mattered. `features.hedge_columns` gained `drop_ecg_qs=True` (default unchanged).
- 2026-12-24: probe 60407493 (hedge + ECG/QS restored, 165 cols) = 0.71 public, best so far (v5 0.70, hedge 0.69). Candidate final pair: probe + one of v5/hedge; user settles the final picks.
- 2026-12-26: submitted 3 single-change probe variants around the 0.71 probe: A = + quantile alignment (60494751), B = + reporting families back, 188 cols (60494756), C = ECG only, QS dropped, 130 cols (60494763). Notebooks `notebooks/novartis-probe-{align,reporting,ecgonly}.ipynb`; read scores, then user settles final picks.
