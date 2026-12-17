# Approaches

Track modeling approaches, experiments, submissions, and outcomes here. Prefer short entries with enough detail that a future chat can understand what was tried and whether it is worth revisiting.

## Current Best

| Date | Approach | Local CV | Public LB | Private LB | Notebook/commit | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| TBD | TBD | TBD | TBD | TBD | TBD | TBD |

## Tried

| Date | Approach | Changes | Local CV | Public LB | Outcome | Follow-up |
| --- | --- | --- | --- | --- | --- | --- |
| TBD | TBD | TBD | TBD | TBD | TBD | TBD |

## Backlog

Cost scale: baseline ~1,490 instrs/puzzle; trivial lower bound ~27/puzzle. Expected-impact numbers are estimates, not measurements.

| Idea | Rationale | Expected impact | Cost | Priority |
| --- | --- | --- | --- | --- |
| A. Shared helper pool + meet-in-the-middle per target | Spend ~20-30 instrs once to build a pool of ~30-40 "rich" values, then hit each target as `u op v` with u,v in a 2-level expression set over the pool (~1e8 values, hashed/sorted). Counting argument: a 50-bit random target needs >=4 instrs of ~13 bits each, so ~5-6/target looks feasible vs ~72 now | Very high (up to ~10x on independent/mixed) | High (C++/numba, memory, register allocation) | 1 |
| B. Window / Horner with multiplicative constants | `t = ((d1*B + d2)*B + d3)...` with precomputed digit registers; 2 instrs per window instead of ~1.5/bit. Cheap first win over the baseline, but capped by 48 registers | Medium (~2-3x) | Low | 1 (fast baseline) |
| C. Exploit shared clusters (shared family) | Neighbouring targets differ by a few hundred: build one base once, then `base + small` per target; small offsets come from a pool of small values | High on shared | Low-Med | 2 |
| D. Factor-aware construction (multiplicative family) | 43% of targets divisible by a start; build `t = s_i * q` recursively, share cofactors across targets, use exact `/` to reuse big products | High on multiplicative | Medium | 2 |
| E. Pool/value-limit aware scheduling | `value_limit` is only ~2x max target; order targets and choose helpers so intermediates stay legal; overwrite dead registers to keep 48-register budget | Enabler for A/B | Medium | 2 |
| F. Per-puzzle best-of + post-pass | Keep best program per puzzle across all methods; dead-instruction elimination and re-validation with `validate_submission.py` | Medium, risk-free | Low | 1 (infrastructure) |
| G. Joint optimisation across targets | Choose helper pool to maximise the number of targets with cheap MITM hits (local search over pool), since pool cost amortises over ~30 targets | High (compounds with A) | High | 3 |

Next concrete step: implement F + B as a first valid sub-baseline submission on all 1,000 puzzles, then prototype A on one `independent` practice puzzle to measure real instrs/target.
