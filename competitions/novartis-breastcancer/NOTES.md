# Notes

## EDA Observations

- train: 1,146 patients x 295 cols, only STUDYTYPE=2; 52.9% progression events; PROGRESSDAY min 100, median 772, max 2515; median event time 553 d vs censoring 1424 d.
- 58 columns are constant in train (STUDYTYPE, many `CMATC_*`, `THERAPY5`, ...); 99 columns are >50% missing. Many SOC/HLG count columns are blank (not 0) when the parent count is 0.
- Longitudinal coverage in train (patients with >=1 row of 1,146): VS 1,120; ECOG 1,041; ECG 930; QS1 889; QS2 887; PriorMED 622; PriorRAD 600; PriorSUR 725. Missing tables are common -> `_n = 0` and NaNs must be handled.
- Public `test.csv` is only 6 synthetic patients (3 per study); useful for schema checks, useless for scoring.

## Feature Ideas

- Baseline-window values (day <= 7), last value, change, slope and AUC for ECOG, QoL (SCORE1-5), weight/BMI, BP, HR, QTcF.
- Disease burden: `META`, `METALOC1-6` count, `STAGEBSL - STAGEINIT`, time from initial staging (`STAGEINITDAY`) to baseline.
- Prior-therapy intensity: number of prior regimens by class/setting, best response, progression-induced discontinuation, time since last prior therapy.
- Early toxicity/dose: `SAECOUNT`, `CTCCOUNT`, `AEACNRIB` (dose action = ribociclib reduction/interruption), SOC-level aggregates instead of 100+ sparse HLG columns.
- Study-invariant transformations: within-patient z-scores / change from baseline instead of absolute values.

## Model Ideas

- Coxnet / ridge Cox, RSF, ExtraSurvivalTrees, GBM-Cox, Weibull AFT, DeepSurv-like MLP; rank-average (scale-free, since only ordering inside each STUDYTYPE counts).
- Pairwise-ranking objectives optimising C-index directly (xgboost `rank:pairwise` over risk sets, LightGBM lambdarank with time-bucket relevance).
- Domain adaptation: adversarial validation train-vs-test at rerun, importance weights, test-time feature masking of study-coded columns.

## Useful References

- Competition: https://www.kaggle.com/competitions/novartis-breastcancer
- Local official-page copies: `references/*.md`
- Repo guides: `docs/kaggle-competition-lessons.md`; workspace skill `.codex/skills/kaggle-competition-workspace/`
- Kaggle CLI gotchas for this container: see `LEARNINGS.md` (Tooling).
