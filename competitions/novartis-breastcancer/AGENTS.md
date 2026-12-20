# AGENTS.md

Competition-specific instructions for `competitions/novartis-breastcancer`.

## Context

- Competition: Novartis - Breast Cancer Progression Prediction (code competition, notebooks only)
- Competition URL: https://www.kaggle.com/competitions/novartis-breastcancer
- Metric: domain-stratified Harrell C-index = mean of C(STUDYTYPE=1) and C(STUDYTYPE=2); higher prediction = higher progression risk
- Kaggle CLI slug: `novartis-breastcancer`

## Working Rules

- Preserve Kaggle compatibility: code that runs on Kaggle should use `/kaggle/input/...` and `/kaggle/working`.
- Prefer small, auditable notebook/script edits over broad refactors.
- Keep root-level Kaggle UI autosaved notebooks in place unless explicitly asked to copy or move one.
- Put active competition notes in this folder: `COMPETITION.md`, `TASKS.md`, `NOTES.md`, `APPROACHES.md`, and `LEARNINGS.md`.
- Before suggesting a new modeling direction, review `APPROACHES.md` and `LEARNINGS.md` to avoid repeating failed experiments.
- Put local submissions or downloaded outputs under `submissions/`; do not commit generated submission files unless explicitly requested.
- When running on Kaggle from this repository, prefer `../../scripts/kaggle_push_notebook.sh`, `../../scripts/kaggle_status.sh`, and `../../scripts/kaggle_output.sh`.

## Git Workflow (set by the user, 2026-12-20)

- Work and commit directly on `main`; no long-lived branches.
- Commit **as the user** (author `Giovanni Dall'Olio <dalloliogm@gmail.com>`; set repo-local `user.name`/`user.email`, never edit global config) and keep the `Co-Authored-By: Claude ...` trailer.
- If a PR is ever used, merge it with a **merge commit or rebase, never squash** (squash replaces the commit authors and collapses history).
- Do not rewrite already-pushed history (earlier commits authored by `Claude <noreply@anthropic.com>` stay as they are).

## Competition Constraints

- External data: allowed if public/reasonable; pretrained models allowed. Max 3 submissions/day, 2 finals, team <= 5.
- Internet off in submission notebooks; CPU or GPU <= 9 h; output must be `submission.csv` with `USUBJID,prediction`.
- Known leakage risks: only rows with day <= 99 are valid features; never use PROGRESSDAY-derived info. Train is STUDYTYPE=2 only: no trial labels exist, so do not claim trial performance from local CV.
- Hidden test (~920 pts) replaces test.csv/test/ at rerun: read dynamically, handle patients with missing tables, never hard-code IDs/row counts.
- Study-shift hazards: all-zero-in-train alias columns (`THERAPY5` ...), `QRSINTERV`/`PRINTERV` missing for trial patients, visit-pattern features that may encode the study.
- Kaggle CLI in this repo: run via `uvx --index-url https://pypi.org/simple --with six kaggle ...`; competition pages must be fetched with the Python client (see LEARNINGS.md Tooling).
- Shared code: `scripts/features.py` (feature builder, also embedded in the tutorial notebook), `scripts/baseline_cv.py`, `scripts/validate_submission.py`.
