# Santa 2026 - The Elf Calculator

## Links

- Competition: https://www.kaggle.com/competitions/santa-2026
- Kaggle workspace slug: `santa-2026`
- Kaggle CLI slug: `santa-2026`
- Official pages saved in `references/kaggle_*.md`

## Objective

Combinatorial optimisation, not ML. For each of 1,000 puzzles, write a straight-line
program on a 48-register calculator that produces every target number using as few
instructions as possible. Starting values (1-8 of them) sit in registers 0..n-1; each
instruction `[op, i, j, d]` computes `reg[i] op reg[j]` into `reg[d]`.

## Evaluation

- Metric: total instruction count over all 1,000 scored puzzles. **Lower is better.**
- Validation approach: exact replay with a local validator (`validate_submission.py`); no
  public/private split and no randomness, so the local score *is* the leaderboard score.
- Any invalid program rejects the whole submission (no partial credit).
- Reference points: sample baseline = 1,490,379; trivial lower bound (targets not already
  in the starting values) = 26,898. The bound is "generally loose".

## Data

- Kaggle input path: `/kaggle/input/santa-2026/`
- Local data path: `data/santa-2026/` (gitignored; re-download with `kaggle competitions download santa-2026`)
- Key files:
  - `puzzles.csv` - 1,000 scored puzzles: `id, starting_values, targets, value_limit, registers`
  - `practice_puzzles.csv` - 200 unscored puzzles, same columns + `family, design_tier, lower_bound`
    (families: independent/shared/multiplicative/mixed/tiny; tiers: hard/medium/easy)
  - `sample_submission.csv` - valid baseline program for every puzzle (~21 MB)
- Scored set: ~30 targets/puzzle (max 32), up to 8 starting values, `value_limit` from 7 up to ~1e18.

## Calculator rules (summary - see `references/kaggle_data.md`)

- Ops `+ - * /`; all values positive integers; `a-b` needs `a>b`; `/` must be exact.
- Every result (intermediates too) must be `<= value_limit`.
- Sources must be defined; destination may equal a source (reads happen before the write);
  initial registers may be overwritten; `["/", r, r, d]` yields 1.
- A target is covered once its value appears in any register (even if overwritten later).
- Limits: 48 registers, 4,096 instructions/program, 128 KiB per `program` cell.
- Every instruction counts, even redundant ones or those after the last target.

## Submission

- Expected file: `submission.csv` (UTF-8, columns exactly `id,program`)
- `program` = JSON array of `[op, src1, src2, dst]`, e.g. `[["/",0,0,1],["-",0,1,2]]`;
  write it with a CSV writer so quotes are escaped. All `scored_0001..scored_1000` once each.
- Generated outputs: `submissions/` (gitignored by `submission*` patterns - keep names that match)
- Check locally first: `python3 -I validate_submission.py submissions/submission.csv`

## Rules And Constraints

- External data: allowed if publicly available at no cost to others / reasonable.
- Internet: n/a (this is an offline CSV submission, not a code competition).
- GPU/TPU: n/a.
- Team/merge rules: max team 5; merger deadline Jan 21 2027; select up to 2 final submissions.
- Winners must open-source (CC BY 4.0 or Apache 2.0) and post a write-up within 14 days.
- No private code sharing outside teams; sharing is fine if posted publicly on the forum.

## Timeline

- Start Nov 18 2026; entry + team-merger deadline **Jan 21 2027**; final submission **Jan 28 2027** (23:59 UTC).
- Prizes: $12k / $10k / $10k / $8k, plus $10k Rudolph Prize for longest time at #1.

## Current Baseline

- Local CV: 1,490,379 (sample submission, verified with local validator)
- Public LB: TBD
- Notebook/kernel: TBD
