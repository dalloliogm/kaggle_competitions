# Notes

## EDA Observations

- 1,000 scored puzzles, median 30 targets (max 32), 1-8 starting values, 48 registers.
- Sum of trivial lower bounds (targets not in starting values) = 26,898 (~27/puzzle); sample baseline = 1,490,379 (~1,490/puzzle). Huge headroom.
- `value_limit` varies from 7 to ~1e18; large-limit puzzles allow big intermediates (multiplication-heavy constructions), small-limit ones force careful add/sub.
- Practice set has 170/200 "hard" tier and a larger share of `tiny` puzzles; proportions differ from the scored set.

## Feature Ideas

- n/a (no learning component) - think constructions: addition chains, shared prefixes between targets, differences between sorted targets, gcd/factor structure for `/`.

## Model Ideas

- Search over programs per puzzle: beam search / A* over register states, greedy "cover next target cheapest", meet-in-the-middle for small puzzles.
- Use `["/", r, r, d]` to mint 1, and `x - 1`, `x + x`, etc. as cheap primitives.
- Exploit that registers are overwritable: a rolling window of 48 live values with garbage collection of values no longer useful.

## Useful References

- Official pages: `references/kaggle_description.md`, `kaggle_evaluation.md`, `kaggle_data.md`, `kaggle_rules.md`
- `docs/kaggle-competition-lessons.md` (repo-level lessons)
- Local validator: `validate_submission.py`
- Kaggle CLI in this env needs `--with six`; the `pages` subcommand is broken for positional slug, use the Python client `api.competition_list_pages('santa-2026')`.
