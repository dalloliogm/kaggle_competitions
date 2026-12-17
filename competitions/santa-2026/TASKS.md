# Tasks

## Current Goal

- Beat the sample baseline (1,490,379) with a valid submission, then drive the total instruction count down.

## Next Experiments

- [ ] Profile `puzzles.csv` / `practice_puzzles.csv` by family (independent, shared, multiplicative, mixed, tiny) and look at how the sample baseline solves each (what is its construction?).
- [ ] Read the competition discussion forum + public notebooks for known constructions and bounds.
- [ ] Write a per-puzzle solver (e.g. build targets from small values via add/sub/mul/div chains, search for shared sub-results, addition-chain style) and benchmark on `practice_puzzles.csv` using `lower_bound` as a reference.
- [ ] Local search / post-processing: dead-instruction removal, reuse of already-produced values, register pressure (48 registers) handling.
- [ ] Per-puzzle best-of tracking so each puzzle keeps its best program across solver versions (merge into `submissions/`).

## Done

- [x] Workspace initialised, official pages saved to `references/`, data downloaded to `data/santa-2026/`.
- [x] `validate_submission.py` written and checked: reproduces sample baseline score 1,490,379 with 0 invalid.
- [x] Competition entered on Kaggle (account shows `userHasEntered=True`).

## Questions

- Is the sample baseline a generic construction (e.g. binary expansion per target)? Its max of 2,873 instructions suggests a weak per-target method.
- How tight is `lower_bound` in practice for each family? Can any puzzle reach it?
- Daily submission limit is not stated in the rules text; check the Kaggle Submit page.
- Competition tutorial notebook (per repo workflow) not created yet - the `jupyter-notebook` skill was unavailable in this session.
