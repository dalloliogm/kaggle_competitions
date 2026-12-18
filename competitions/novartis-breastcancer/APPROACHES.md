# Approaches

Track modeling approaches, experiments, submissions, and outcomes here. Prefer short entries with enough detail that a future chat can understand what was tried and whether it is worth revisiting.

## Current Best

| Date | Approach | Local CV | Public LB | Private LB | Notebook/commit | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-18 | Rank-blend Coxnet + RSF on engineered table aggregates (408 cols after dropping train-constant) | 0.6266 registry OOF (3x5-fold) | not submitted | - | `scripts/baseline_cv.py` | Registry-only CV; trial stratum unvalidated |

## Tried

| Date | Approach | Changes | Local CV | Public LB | Outcome | Follow-up |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-18 | Coxnet (l1_ratio 0.3, mid-path alpha) | median impute + standardise | 0.6252 +- 0.0033 | - | Best single model so far | Tune alpha path via nested CV |
| 2026-12-18 | RandomSurvivalForest (300 trees, min_leaf 15) | median impute | 0.6089 +- 0.0002 | - | Weaker than Coxnet | Try ExtraSurvivalTrees, more regularisation |
| 2026-12-18 | XGBoost `survival:cox` (150 trees, depth 3) | tutorial notebook | 0.6156 +- 0.0022 | - | Comparable to RSF | Tune; compare to LightGBM |
| 2026-12-18 | Clinical-only logistic proxy (17 columns) | tutorial notebook | 0.5689 | - | Engineered features add ~+0.05 | Keep as anchor |
| 2026-12-18 | Ablations on XGB-Cox (3 repeats): drop QoL / ECG / VS tables | tutorial notebook | +0.0035 / +0.0042 / -0.0007 vs full | - | Within ~1-2 seed sd: table groups barely matter | Revisit with better aggregates |

## Backlog

| Idea | Rationale | Expected impact | Cost | Priority |
| --- | --- | --- | --- | --- |
| Study-robust feature set (no QRS/PR, no visit-count features) | Half the score is the trial stratum | Unknown / potentially large on trial half | Low | High |
| Adversarial validation train vs test (at rerun) + importance weighting | Only way to see study shift | Medium | Medium | High |
| SOC-level aggregation instead of HLG sparse columns | Reduce noise (~170 sparse columns) | Small-medium | Low | Medium |
| Ensemble of diverse survival models, rank-averaged | Reliable C-index gain | +0.005-0.015 | Low | High |
| Pairwise ranking objective | Optimises C directly | Unknown | Medium | Medium |
| Sequence/set encoder for VS/ECOG/QS tables | Use full time series | Uncertain with 1.1k patients | High | Low |

## Abandoned

| Approach | Why dropped | Evidence | Revisit if |
| --- | --- | --- | --- |
| (none yet) | | | |
