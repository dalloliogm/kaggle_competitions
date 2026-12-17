# AGENTS.md

Competition-specific instructions for `competitions/santa-2026`.

## Context

- Competition: Santa 2026
- Competition URL: https://www.kaggle.com/competitions/santa-2026
- Metric: total instruction count over 1,000 puzzles (lower is better); exact replay, no public/private split
- Kaggle CLI slug: `santa-2026`

## Working Rules

- Preserve Kaggle compatibility: code that runs on Kaggle should use `/kaggle/input/...` and `/kaggle/working`.
- Prefer small, auditable notebook/script edits over broad refactors.
- Keep root-level Kaggle UI autosaved notebooks in place unless explicitly asked to copy or move one.
- Put active competition notes in this folder: `COMPETITION.md`, `TASKS.md`, `NOTES.md`, `APPROACHES.md`, and `LEARNINGS.md`.
- Before suggesting a new modeling direction, review `APPROACHES.md` and `LEARNINGS.md` to avoid repeating failed experiments.
- Put local submissions or downloaded outputs under `submissions/`; do not commit generated submission files unless explicitly requested.
- When running on Kaggle from this repository, prefer `../../scripts/kaggle_push_notebook.sh`, `../../scripts/kaggle_status.sh`, and `../../scripts/kaggle_output.sh`.

## Competition Constraints

- External data: allowed if public and reasonably accessible (offline CSV submission)
- Not a code competition: submit `submission.csv` (`id,program`). CPU-only solver work; no GPU needed.
- No leakage concept; the only risk is an invalid program rejecting the whole submission - always run `python3 -I validate_submission.py <csv>` before submitting.
