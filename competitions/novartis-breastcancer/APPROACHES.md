# Approaches

Track modeling approaches, experiments, submissions, and outcomes here. Prefer short entries with enough detail that a future chat can understand what was tried and whether it is worth revisiting.

## Current Best

| Date | Approach | Local CV | Public LB | Private LB | Notebook/commit | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-18 | Rank-avg ensemble of ridge-Cox (own L-BFGS), XGB-Cox, XGB-AFT, ExtraTrees on Cox martingale residuals; 3 seeds each; **robust feature set** (379 cols) | 0.6286 registry OOF (3x5-fold) | **0.70** (sub 60056535) | - | kernel `dalloliogm/novartis-survival-ensemble` v1, `notebooks/novartis-survival-ensemble.ipynb`, `scripts/models_safe.py` | Kaggle-safe (no scikit-survival). Top of LB ~0.71 on day 2 |

## Tried

| Date | Approach | Changes | Local CV | Public LB | Outcome | Follow-up |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-18 | Coxnet (l1_ratio 0.3, mid-path alpha) | median impute + standardise | 0.6252 +- 0.0033 | - | Best single model so far | Tune alpha path via nested CV |
| 2026-12-18 | RandomSurvivalForest (300 trees, min_leaf 15) | median impute | 0.6089 +- 0.0002 | - | Weaker than Coxnet | Try ExtraSurvivalTrees, more regularisation |
| 2026-12-18 | XGBoost `survival:cox` (150 trees, depth 3) | tutorial notebook | 0.6156 +- 0.0022 | - | Comparable to RSF | Tune; compare to LightGBM |
| 2026-12-18 | Clinical-only logistic proxy (17 columns) | tutorial notebook | 0.5689 | - | Engineered features add ~+0.05 | Keep as anchor |
| 2026-12-18 | XGBoost `survival:cox` x3 seeds, all 408 cols | baseline kernel | 0.6156 | 0.69 (sub 60055983) | Superseded by ensemble | - |
| 2026-12-18 | Model zoo, 4x5-fold, robust cols (`scripts/ensemble_cv.py`): cox_ridge / cox_xgb / aft_xgb / lgbm_mart / et_mart | tuned: ridge l2 1000, xgb depth 2, ET leaf 40, AFT base_score=log median t | 0.612 / 0.621 / 0.620 / 0.605 / 0.625 | - | ET-on-martingale best single; LightGBM-on-martingale weakest (dropped); untuned AFT only 0.56 (base_score was the issue) | Tune ET (max_features, more trees), try RSF-like deeper variants |
| 2026-12-18 | Blends (rank-avg): all 5 models 0.624; best 2-4 model subsets 0.628-0.629 (differences within noise) | ensemble_cv | 0.6244-0.6287 | - | Shipped 4-model blend without LightGBM | Diversity gain only ~+0.003-0.008 over best single |
| 2026-12-18 | Robust vs all features (drop QRS/PR + visit-count/day features) | ensemble_cv | no CV loss (0.6244 vs 0.6239 blend) | - | Adopted robust set: free insurance for trial patients | Test on LB trial stratum is impossible; keep |
| 2026-12-18 | Ablations on XGB-Cox (3 repeats): drop QoL / ECG / VS tables | tutorial notebook | +0.0035 / +0.0042 / -0.0007 vs full | - | Within ~1-2 seed sd: table groups barely matter | Revisit with better aggregates |
| 2026-12-22 | Pairwise-ranking models (`scripts/models_rank.py`, `scripts/rank_cv.py`): logistic surrogate of C over comparable pairs; `rank_linear` (L-BFGS, optional IPCW pair weights) and `rank_xgb` (XGBoost custom pairwise objective) | 95-col hedge set, 4 fresh-seed 5-fold repeats: rank_linear best at l2=0.4 -> 0.6275 (= cox_ridge 0.6272; l2 .005/.02/.1/1.5/6 -> .613/.619/.624/.624/.618); rank_xgb 0.6307 (= cox_xgb 0.6311, ~60x slower: 150 s vs 2 s); IPCW weights +0.002 for linear at l2=.02, none for XGB. Blend with the 4 models (0.6380): rank_linear -0.0005 +- 0.0003, rank_xgb +0.0000 +- 0.0008 | Same information as Cox partial likelihood; adds no diversity | Not shipped; do not revisit unless the loss changes materially (e.g. time-dependent AUC at a horizon) |

## Submissions

| Date | Ref | Kernel/version | Description | Public LB | Status |
| --- | --- | --- | --- | --- | --- |
| 2026-12-18 | 60055983 | `dalloliogm/novartis-baseline-submission` v2 | XGB-Cox x3 seeds, rank-avg | 0.69 | COMPLETE |
| 2026-12-18 | 60056535 | `dalloliogm/novartis-survival-ensemble` v1 | 4-model rank-avg ensemble, robust features | 0.70 | COMPLETE |
| 2026-12-26 | 60494751 | `dalloliogm/novartis-probe-align` v1 | Probe variant A: probe (165 cols) + per-study quantile alignment; registry CV 0.631 | pending | Isolates alignment (vs probe 0.71) (3 of 3 slots on 12-26) |
| 2026-12-26 | 60494756 | `dalloliogm/novartis-probe-reporting` v1 | Probe variant B: probe + reporting families back (188 cols), no alignment; registry CV 0.631 | pending | Isolates the reporting-dependent families (vs probe 0.71) |
| 2026-12-26 | 60494763 | `dalloliogm/novartis-probe-ecgonly` v1 | Probe variant C: probe without QS (hedge + ECG, 130 cols), no alignment; registry CV 0.635 | pending | Isolates the questionnaires (vs probe 0.71) |
| 2026-12-24 | 60407493 | `dalloliogm/novartis-hedge-probe-ecgqs` v1 | Probe: hedge + ECG/QS restored (165 cols; no CMATC/THERAPY/count families), shift filter on, no alignment; registry CV 0.631 | **0.71** (best so far) | COMPLETE (1 of 3 slots on 12-24). Ordering on public LB: probe 0.71 > v5 0.70 > hedge 0.69, opposite to registry CV (0.640 hedge > 0.631 probe = 0.630 v5). Suggests ECG/QS aggregates carry signal on the public (trial-containing) set while the reporting-dependent families (CMATC/THERAPY/counts) are not needed; 2-decimal rounding and 35% of the test set limit the certainty (each step is 0.005-0.01 at most) |
| 2026-12-22 | 60272365 | `dalloliogm/novartis-hedge-ensemble` v1 | Hedge: 95 cols (no ECG/QS/CMATC/THERAPY/count families), shift filter on, no quantile alignment; registry CV 0.640 | **0.69** | COMPLETE (1 of 3 slots on 12-22). Public LB is 0.01 *below* v5 (0.70) despite +0.010 registry CV: the public set includes trial patients, and 2-decimal rounding means the true gap is 0.000-0.010 |
| 2026-12-20 | 60137710 | `dalloliogm/novartis-survival-ensemble` v5 | v4 + tuned ExtraTrees (deviance residual, leaf 90) | 0.70 | COMPLETE (1 of 3 slots on 12-20) |
| 2026-12-19 | 60122972 | `dalloliogm/novartis-survival-ensemble` v4 | v3 + per-study quantile alignment of test features | 0.70 | COMPLETE, ran on hidden test (3 of 3 slots used on 12-19) |
| 2026-12-19 | 60121844 | `dalloliogm/novartis-survival-ensemble` v3 | v2 + pruned HLG/SOC families (188 cols) | 0.70 | COMPLETE (2 of 3 slots used on 12-19) |
| 2026-12-19 | 60118550 | `dalloliogm/novartis-survival-ensemble` v2 | v1 + `align_columns` fix + test-time shift filter (engages on hidden test) | 0.70 | COMPLETE, ran without error on hidden test (1 of 3 slots used on 12-19) |

## Registry feature experiments (2026-12-19, `scripts/feature_cv.py`, blend of ridge-Cox/XGB-Cox/XGB-AFT/ET-martingale, robust cols)

| Variant | Cols | Blend C (4x5-fold) | Paired 10x5-fold vs V0 |
| --- | --- | --- | --- |
| V0 current base | 379 | 0.6277 | - |
| V1 minus HLG (133 sparse MedDRA HLG counts) | 246 | 0.6280 | not run |
| **V2 minus HLG and SOC (191 sparse MedDRA cols)** | **188** | **0.6298** | **+0.0019 +- 0.0007** |
| V3 V2 + 56 new "extras" (trajectory slope/AUC, treatment-free interval, prior-therapy timing, dx history, QoL composite) | 244 | 0.6296 | +0.0015 +- 0.0003 (same as V2) |
| V4 base + extras | 435 | 0.6280 | not run |
| V6 extras + 8 core clinical cols only | 64 | 0.6136 | much worse alone |

Outcome: shipped V2 (kernel v3). The clinically motivated extras (`build_features(..., extras=True)`) gave no measurable gain on top of what the base aggregates already carry; kept in the repo, off by default.

## Shift robustness

| Date | Mechanism | Evidence | Verdict |
| --- | --- | --- | --- |
| 2026-12-19 | Manual robust feature set (`robust_columns`: drop QRS/PR + visit count/day features) | No registry CV loss (0.6244 vs 0.6239) | Keep |
| 2026-12-19 | Label-free test-time filter `scripts/shift.py::shift_filter`: drop features whose trial-vs-train drift >= 0.5 while registry-test-vs-train drift <= 0.25 (needs >= 60 test patients per study, drops <= 25% of cols) | `scripts/shift_sim.py` (8 random splits, injected shifts): caught 83% (24 of 29) of injected severe columns, 0 false drops, moderate WEIGHT shift untouched; C: trial/all 0.6220, trial/filter 0.6222, trial/robust 0.6209, i.e. neutral | Cheap insurance; payoff on real trial patients unknown. LB v2 0.70 = v1 (2-decimal resolution) |
| 2026-12-19 | Per-study quantile alignment `scripts/normalize.py::quantile_align` (map each continuous test feature, within its STUDYTYPE group, onto train quantiles; groups < 60, NaN, low-cardinality cols untouched) | `scripts/norm_sim.py`: no shift: +0.0006 +- 0.0009 (free). Strong affine shift (all feats +-1 sd, scale 0.5-2): ridge-Cox 0.6136 -> 0.6211 (clean 0.6205), XGB-Cox 0.6134 -> 0.6192 (clean 0.6204), ET unaffected; mild shift (30% feats, 0.5 sd): no effect (pred Spearman 0.97-1.0). End-to-end fake hidden test (446 pts): C 0.622 | Adopted in kernel v4 (cheap insurance for monotone study effects); cannot repair non-monotone/interaction differences |
| 2026-12-19 | Neural survival nets in plain torch (`scripts/models_torch.py`, adapted from PyHealth 2.2.0, MIT): `deep_cox` (Cox-loss MLP) and `deephit_sr` (single-risk DeepHit) | 4x5-fold CV: deep_cox 0.607, deephit_sr 0.604 (untuned/long-training 0.58-0.59). Blend with current 4: -0.0019 / -0.0022 / -0.0041 (paired, se ~0.0005) | Hurt the equal-weight blend; not shipped. Revisit only with a much better regularised/ensembled net (see references/pyhealth-reuse.md) |
| 2026-12-19 | ExtraTrees tuning (`scripts/et_tune.py`, staged, 6 paired repeats then 12 fresh CV seeds): target martingale -> **deviance residual**, min_samples_leaf 40 -> **90**; max_features 0.3 stays | Fresh seeds: ET alone 0.6260 -> 0.6300 (+0.0041 +- 0.0007); inside the 4-model blend 0.6310 -> 0.6330 (+0.0020 +- 0.0002); notebook blend CV 0.6297 -> 0.6312 | Adopted in kernel v5 (pushed, not yet submitted: daily slots used). Leaf 130 worse, 180 collapses (0.600); bootstrap -0.018, RandomForest -0.013, missing-indicators -0.003, 1000 trees ~+0 |
| 2026-12-22 | **Family ablation** (`scripts/family_ablation.py`, 6 fresh-seed 5-fold repeats, 4-model blend, paired vs shipped 188-col set): drop ECG_* -> +0.0055 +- 0.0007; drop QS1/QS2 -> +0.0039 +- 0.0012; **drop both -> +0.0102 +- 0.0009 (0.6403)**; also dropping CMATC/THERAPY/count families (`hedge_columns`, 95 cols) -> +0.0102 +- 0.0014; additionally dropping VS -> +0.0111 +- 0.0011 (VS gain not significant vs 95-col set, kept); additionally dropping ECOG -> +0.0019 (ECOG matters, -0.009) | Verdict: ECG/QS aggregates are noise for registry PFS; the 95-col hedge set is better on CV *and* has less exposure to trial/registry recording differences |
| 2026-12-24 | Importance weighting toward the unlabeled target (`scripts/adapt.py` cross-fitted logistic domain classifier, weights clipped [0.2, 5], safety valves AUC<0.6 / ESS<0.5; weighted fits via the new optional `w=` argument of cox_ridge/cox_xgb/aft_xgb/et_mart, w=1 reproduces the unweighted fit exactly). Sim (`scripts/adapt_sim.py`, 4-model blend, pseudo-trial selected on a random direction of the top-5 PCs, label-free, P(y\|x) unchanged): beta=0 (no shift) 0.0000 (valve inactive); beta=1.5 -0.0028 +- 0.0028 (valve active in 8%); beta=3 (domain AUC 0.63) -0.0093 +- 0.0042 (hedge feature set; v5 set -0.0032 +- 0.0017); tempering w^0.5 -0.0040 +- 0.0015, w^0.25 -0.0019 +- 0.0009 | Weights add variance (ESS 0.57-0.96) and the models are not misspecified enough for reweighting to pay | **Do not ship.** Covariate shift with unchanged P(y\|x) is not a problem the training distribution needs fixing for; the remaining risks are feature-semantics shifts (handled by filter/alignment) and P(y\|x) shift (unobservable without trial labels) |

## Backlog

| Idea | Rationale | Expected impact | Cost | Priority |
| --- | --- | --- | --- | --- |
| ~~Study-robust feature set~~ (done) and ~~label-free shift filter~~ (done 12-19) | Half the score is the trial stratum | Neutral in simulation | Low | Done |
| ~~Importance weighting~~ (done 12-24: hurts under simulated covariate shift; see Shift robustness) / pseudo-labelling with the unlabeled test cohort | Only lever that touches trial patients | Negative (IW); pseudo-labelling untested, no theoretical reason to help when P(y\|x) is unchanged | Medium | Low |
| SOC-level aggregation instead of HLG sparse columns | Reduce noise (~170 sparse columns) | Small-medium | Low | Medium |
| Ensemble of diverse survival models, rank-averaged | Reliable C-index gain | +0.005-0.015 | Low | High |
| ~~Pairwise ranking objective~~ (done 12-22, no gain; see Tried) | Optimises C directly | None measured | Medium | Done |
| Sequence/set encoder for VS/ECOG/QS tables | Use full time series | Uncertain with 1.1k patients | High | Low |

## Abandoned

| Approach | Why dropped | Evidence | Revisit if |
| --- | --- | --- | --- |
| (none yet) | | | |
