# Learnings

Capture durable information learned while working on this competition. This is for insights that should guide future modeling and prevent repeated mistakes.

## Data

- **Baseline anatomy (measured):** sample programs build `1` via `x/x`, then run a binary double-and-add chain per target (e.g. scored_0001: 2,308 `+`, 32 `*`, 1 `/`; ~72 instrs per ~50-bit target). The baseline is a deliberately naive generic method, not a hint at the optimum.
- **Targets are not derivable from each other** (practice set, 1-step test over starts+targets): ~0% for independent/mixed/multiplicative, ~1% shared. No planted chain between targets.
- **Depth from starts alone (measured, tree cost <= 6):** independent 0/153 targets reachable, mixed 0/147, shared 4/127, multiplicative 15/149. Independent/mixed need shared helper values or much deeper programs.
- **independent:** random-looking 1e11-1e15 numbers; ~1% divisible by a start value; min gap between targets is huge; gcd between pairs ~0.
- **shared:** ~42% of targets divisible by a start value; ~2.3 tight clusters/puzzle (neighbouring targets within 0.1% of each other, gaps of a few hundred) -> big base + small offsets.
- **multiplicative:** ~43% of targets divisible by a start value; smallest targets (1e3..1e7) are cheap (cost 4-6 trees).
- **mixed:** ~29% divisible by a start value; mixture of the above.
- Scored set: `value_limit` is 1e17-1e18 for ~half the puzzles (224 have 18 digits); limit/max-target ratio is 1.0-5.0 (median 2.2) so intermediates can barely exceed the largest target - big-overshoot tricks are limited.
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
