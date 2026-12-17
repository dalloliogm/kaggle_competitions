# Learnings

Capture durable information learned while working on this competition. This is for insights that should guide future modeling and prevent repeated mistakes.

## Data

- Puzzles are generated from families (independent/shared/multiplicative/mixed/tiny); only practice set exposes `family`/`design_tier`.
- `lower_bound` = number of targets not already in `starting_values`; loose, not guaranteed achievable.

## Target And Metric

- Score = total instructions, deterministic. Local validator equals leaderboard; sample baseline = 1,490,379.
- Redundant instructions still count; one invalid program voids the entire submission.

## Validation

- Use `validate_submission.py` (exact replay of official rules). Test solver changes on `practice_puzzles.csv` first, then scored set.

## Leakage And Rules

- Max team 5, 2 final submissions, no private code sharing outside teams (public forum sharing is fine). Winners must open-source.

## Features

- TBD

## Models

- TBD

## Ensembling And Submission Behavior

- TBD

## Leaderboard Notes

- TBD
