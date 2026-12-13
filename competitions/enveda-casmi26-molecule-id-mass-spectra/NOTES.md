# Notes

## Recap of the challenge so far (written 2026-10-31; ends 2026-12-14, entry/merger deadline 2026-12-07)

### Timeline of our work
- Oct 3: library-retrieval baseline LB 0.140 -> own FP-MLP + candidates 0.191 -> public FPNet swap 0.292 (v4). Priors tuned on the NP panel hurt (v5 0.255); more FPNets did not help (v6 0.290).
- Oct 4-6: forks of the public pipeline (FPNet + LightGBM rankers + PubChem tier + ICEBERG/GLACIER fusion) = **LB 0.363-0.379** (best 0.379, v30 fork with POP_MU 0.15). We declined the "visible-id pair" leak notebooks that claimed 0.41x.
- Oct 9-10: "prize path" (own FPNet trained only on train.parquet+COCONUT, no third-party weights): LB 0.261 -> 0.274 (train3). Prize-eligible but ~0.1 below the public frontier.
- Oct 10-31: no activity from us. Field moved from ~0.41 to **0.477 (public code) / 0.517 (leaderboard top)**.
- Oct 31: forked the current public 0.477 notebook (busyaprime m1) as `dalloliogm/casmi26-fork-m1-0477` and submitted it (ref 57838262, commit run ~35 min, scoring rerun pending; expect ~7 h).

### State of the field (2026-10-31)
- Leaderboard top 0.517 (Oleksandr Parfionov, Savko), then 0.504, 0.501, 0.495... ~4,300 teams. Gold line ~0.481 (rank 18 on 10-29). 231 teams sit at exactly 0.477, 175 at 0.472: **the public pipeline is saturated** - 122 of 133 public notebooks scoring >=0.46 attach the same `dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets`.
- Lineage of the 0.477 notebook: Gluzdov "Data behind Spectra to Structures" 0.465 -> Saner Turhaner neural RRF (weight .25) 0.466 -> Roman Rozen leader-safe consensus (ranks 2-25 at .50) 0.468 -> alex chilton ranks 2-25 at .75 = 0.472 -> Roman Tamrazov fragment check (<=2-bond-cleavage MetFrag-lite, untrained) 0.472 -> busyaprime merge (fragment-check leader moves taken from the V2 order on top of the .75 order) **0.477**.
- Negative results documented there: Ahmed Berat Ozer's long-trained neural model -0.019; NX isomer reranker -0.058; provenance reranker +0.000; leader-rule knob sweeps +-0.004 (i.e. noise).
- Public LB is ~31% of the test (~125 molecules): one rank 2->1 move = 0.004. Differences <=0.005 between public notebooks are noise (thread 753525). Top-10 teams are not authors of any public notebook, so 0.50+ uses private ideas.

### Hosts' rulings that matter (discussion threads)
- 750330 (10-17): non-commercial (CC-BY-NC) open data now allowed; NIST and proprietary data are not (derived weights included).
- 748882 / 752541 / 753662 (10-25..30): weights/intermediates need public original training/generation code to be prize-eligible; hosts "reserve the right" to remove non-reproducible submissions from the leaderboard; checks have historically covered prize (sometimes gold) zone only. Pre-built free, openly accessible datasets are OK if not built from proprietary data (David Healey, 10-30); open follow-ups on whether shared weight datasets (ahmedberatozer/*, prvsiyan/*) count.
- 745072: earlier answer - non-commercial inputs make a solution ineligible to win (superseded in part by 750330).
- 752846/753400/751300: Class 3 (novel structures) is unsolved by everyone; rule-based biotransformation of analogs recovers few.
- Final: 2 submissions selectable; private = ~69% of molecules, so keep one diverse pick.

### Where the signal is (hypotheses for the remaining 6 weeks)
1. The public pipeline's ceiling is ~0.477; gains of 0.04 (top teams) come from something not in public notebooks - likely a better spectrum->structure encoder (DreaMS / larger FPNet), Class-3 handling, or better candidate generation.
2. Our own prize-path FPNet (0.274 alone) is far weaker than the shared `sanpier/casmi-spectrum-model-v1` neural scorer; the gap is encoder quality/training data (they likely use the whole 2.5M spectra + COCONUT with longer training).
3. Fragment-coverage scoring (untrained) gave +0.005: cheap physics-style features still add signal.

## 2026-11-01 progress: feature/validation dump (step 0 of STRATEGY_2026-10-31.md)
- Premise check: the strategy agent assumed m1 has a built-in VALIDATION mode. It does NOT (our older v30 fork had one; m1/busyaprime/Spectral Parallax do not). A dump needs a small patch.
- Why patching is needed: the wrapper and the SHA-pinned frozen 0.465 pipeline read the real competition dir; frozen cell 28 asserts `comp in {/kaggle/input/<slug>, /kaggle/input/competitions/<slug>}`. `IS_RERUN` is also true whenever the test spectrum-id signature differs from the visible one, so a held-out test automatically runs every molecule (no SMOKE subset).
- Patch surface (small): frozen cell 4 (`locate_data_dir`: honour an env var first), cell 26 (`COMP = os.path.dirname(find('test.parquet'))` -> env var), cell 28 (relax the path assertion); update FROZEN_B64 and FROZEN_SHA256 (constants in wrapper cell 8; runner.py checks the hash); wrapper cell 2 COMP discovery. No other hard-coded paths found in frozen cells or helper modules.
- Held-out set design: build `/kaggle/working/valcomp/{train,test,sample_submission}` in a prep cell by streaming train.parquet with pyarrow (never load all 2.5M spectra): pick ~200 enveda-180 structures + ~100 enveda-np-examples structures, remove ALL train rows of those inchikey14 from train, write held-out spectra as test (new `molecule_id`/`spectrum_id`, label columns dropped to the 12 test columns), save labels to val_labels.csv. ~300 molecules to stay inside 9 h (v30 validation of 250 mols took ~2.1 h).
- Dump contents to save from /kaggle/working: frozen_candidate_evidence.parquet, outsider_evidence.parquet, neural_candidate_features.parquet, variants/*.csv, fragment-check report; add per-candidate score table + per-molecule MRR of each variant.
- Caveats: held-out structures are still in the candidate pool/pretrained weights (optimistic; prefer fold-safe assets where possible); S2 = drug-like enveda-180 (not natural products); validation has no class-1 molecules by construction.
- Status: design done, patched notebook NOT yet built or run. Submission 57838262 still PENDING at last check. Local kaggle CLI needs `uvx --with six` (missing dep in uv cache).

### 2026-11-01 update
- Submission 57838262 (unmodified fork of public m1) scored **public LB 0.477**: reproduces the public number, so the pipeline is deterministic enough. Ties ~466 teams at 0.477.
- Validation dump kernel `dalloliogm/casmi26-m1-validation-dump` v1 pushed 2026-11-01 ~16:50 UTC; still running at 18:14 UTC.

## 2026-11-01 validation dump RESULTS (kernel dalloliogm/casmi26-m1-validation-dump v1, ~4 h, COMPLETE)
Files: `validation_dump_2026-11-01/` (scores, labels, per-molecule RR, candidate/neural tables, answer files). Big raw outputs (query spectra, held-out test, valcomp) stay in the Kaggle kernel output.
Setup: 300 held-out molecules (200 S2 = enveda-180-only structures, 100 S1 = enveda-np-examples), all train rows of those structures purged, whole unchanged m1 pipeline run (`is_full_run: true`, 300 molecules).

| answer file | ALL | S2 | S1 |
|---|---|---|---|
| final submission.csv (m1 incl. fragment check merge) | 0.789 | 0.736 | 0.896 |
| CUSTOM (.25/.75 neural) | 0.795 | 0.737 | 0.911 |
| V0 (0.465 baseline, no neural) | 0.792 | 0.730 | 0.916 |
| V1 (neural .25) | 0.795 | 0.735 | 0.915 |
| V2 (.25/.50) = V3 | 0.801 | 0.745 | 0.915 |
| V4 (.25/1.0) | 0.789 | 0.732 | 0.903 |
| e004/e006 controls | 0.801 | 0.743 | 0.918 |

Rank distribution of the truth in the final list: rank 1 64.7% (S2 55.0%, S1 84.0%), ranks 2-6 33.3% (S2 43.5%), ranks 7-25 1.7%, miss 0.3%. hit@25 = 99.7%.

Interpretation:
- **Not representative of the hidden test in absolute terms**: MRR 0.79 vs LB 0.477 and hit@25 0.997. The held-out structures are still in the precomputed candidate pool (v2-pool / COCONUT / train-derived tiers) and in the pretrained FPNet/neural weights, so recall is ~100% and class 3 is entirely absent. Use only for *ordering among candidates present*; never as an LB predictor.
- Within that scope the headroom is the rank-1 decision: 33% of molecules have the truth at ranks 2-6 (S2: 43.5%). An oracle arbiter would move MRR from 0.79 toward ~0.95; a realistic one capturing a few % of these is the +0.005-0.015 hypothesis.
- All public knob variants differ by <=0.012 (V2 best) which is ~3-4 molecules at n=300; the fragment-check merge changed only 4 molecules, all for the worse here (-0.006 vs CUSTOM). Consistent with "knob differences are noise".
- Contamination caveat for training an arbiter on this dump: neural scores for held-out structures are inflated (weights saw them). Features from the frozen FPNet/neural scorer are therefore biased towards the truth; prefer fold-safe checkpoints (`dmitriigluzdov/casmi26-fold-safe-fpnet`) or restrict the arbiter to features not trained on the structure (fragment coverage, formula, GLACIER/ICEBERG, popularity/doc counts).
- Cost/housekeeping: the cleanup cell left `ice_site/`, `eng/`, etc. in the output (~1.3 GB); fine but slow to download (~15 min).

## 2026-11-04 rank-1 arbiter v0 (validation-dump only; code in `arbiter/`)
Pairwise model: for each molecule, leader (final rank 1) vs each challenger at ranks 2-6 (1500 pairs / 300 molecules; truth is the leader in 194, in ranks 2-6 in 100). Label = which of the pair is the truth (pairs where neither/both are dropped). Swap = best challenger to rank 1, old leader to rank 2, when P(challenger) > threshold. 5-fold grouped-by-molecule CV x 5 repeats. Scripts: `build_pair_features.py` (needs `frag_rescore.py` from the public m1 notebook, not redistributed), `arbiter_cv.py`, `arbiter_ablate.py`; features `pairs_validation_2026-11-01.parquet`; results `arbiter_cv_results.csv`.

Feature sets: **clean** = within-molecule, not exposed to held-out structures: ICEBERG/GLACIER scores + their ranks and differences, fragment coverage (MetFrag-lite) + ranks/differences, Tanimoto leader-vs-challenger, same-formula flag, heavy-atom/ring differences, challenger's current rank. **unbiased** adds molecule-level library_max, n_spectra, n_adducts (these proxy the S1/S2 subset, not usable). **biased** adds neural score, main/prefusion/engine ranks (weights saw the held-out structures).

Net MRR change vs the m1 final list (top-6 view; baseline all 0.787 / S2 0.735 / S1 0.892; oracle swap 0.980):

| features | model | thr | d_all | d_S2 | d_S1 | molecules changed (of 300) | pair AUC |
|---|---|---|---|---|---|---|---|
| clean | lgbm | 0.70 | +0.036 | +0.054 | +0.001 | 27 | 0.914 |
| clean | lgbm | 0.80 | +0.025 | +0.038 | -0.000 | 15 | 0.914 |
| clean | logreg | 0.55 | +0.027 | +0.045 | -0.009 | 35 | 0.892 |
| unbiased | lgbm | 0.70 | +0.048 | +0.079 | -0.013 | 35 | 0.932 |
| biased | lgbm | 0.60 | +0.159 | +0.238 | +0.001 | 87 | 0.992 |

Read-outs:
- The biased set shows how much contamination inflates this validation (+0.16): never use neural/engine-rank features trained on the held-out structures when fitting on this dump.
- Ablation (AUC, all unbiased): dropping GLACIER -0.013, fragment coverage -0.018, library_max -0.019, meta -0.018, ICEBERG -0.003; single groups alone 0.84-0.88 (ice .873, gl .877, frag .838). So the three forward-model/fragment signals each carry independent information.
- library_max / n_spectra are subset proxies (S1 truth-is-leader 97% vs S2 86%) - excluded from the clean set.
- Caveats before trusting a gain on the hidden test: (1) calibration - the real leader is less often right than 65% (LB 0.477 implies top-1 maybe ~40%), the model was fit where the FPNet-based ranking was inflated, so probabilities are optimistic for "leader is right"; (2) only 300 molecules, 100 pairs with a true challenger; sd of CV estimate ~0.003-0.005 but the true uncertainty (few dozen molecules) is larger; (3) S1 (famous NPs) shows no gain; the hidden test is natural-product-like so the S2 gain may not transfer; (4) the fragment check already moved 4 leaders in the pipeline (all worse here), so some of this signal is already partly used. Realistic hidden-test expectation: +0.005-0.015, worth one rerun at the conservative threshold (0.8).

### 2026-11-05 arbiter submission
- `dalloliogm/casmi26-m1-arbiter` v1 = public m1 + arbiter cell (thr 0.8). Commit run (12-molecule smoke) printed `ARBITER {'status': 'ok', 'molecules_scored': 12, 'swapped': 0, 'max_p': 0.59}`; submission.csv valid (400 rows, unique ids, <=25 guesses, no dups). Submitted as **ref 58019927** (scoring rerun ~7 h). Expected public LB 0.477 +0.005-0.015; if exactly 0.477 the arbiter swapped nothing/too few; a drop below ~0.465 would mean the validation-trained model transfers badly (miscalibrated leader confidence).
- Ops: `kaggle kernels output` hits 429 on ListKernelSessionOutput when the output has >1000 files (our cleanup cell leaves ice_site/ etc.); use `--file-pattern '.*(submission|log|report).*'` and retry. TODO: delete ice_site/eng/v43 dirs in the final cell.

### 2026-11-06 arbiter result
- Submission 58019927 (m1 + arbiter thr 0.8) scored **public LB 0.477**, identical to the unmodified fork (57838262). Public LB covers ~125 molecules (0.004 per rank move), so either the arbiter made no swaps on the public molecules, or its swaps netted to zero. We cannot tell which: the hidden-run submission file is not downloadable (`submission-download` returns the rules error for code-competition reruns) and the commit run only scores 12 smoke molecules.
- Lesson: the validation-trained arbiter produced no measurable public gain at thr 0.8. Either lower the threshold (0.7: +0.036 CV vs +0.025 at 0.8, ~27 vs 15 swaps of 300) to get more swaps, or the signal does not transfer (model over-trusts a leader that is less often right on the real test, or fragment/ICEBERG signal already used by the pipeline). To learn which, next versions should write the number of swaps and mean P into the notebook's visible outputs and also save `submission_pre_arbiter.csv`/`submission.csv` diff counts to a small report file in /kaggle/working (the rerun's working dir is not retrievable, so print it in a form we can see - e.g. encode the swap count in the submission description is impossible; use two submissions at different thresholds and compare).

## 2026-11-07 decision
- User decision: **solo competitor, no team mergers, nothing posted or sent to other participants.** Team-merger direction closed (see TEAM_MERGER_PLAN.md, marked superseded). Remaining levers are our own: arbiter at a lower threshold with visible swap counts, class-3 tail slots, deduplication, final-selection discipline (2 finals by Dec 13; no new code in the last 72 h).

### 2026-11-07 arbiter v2 submitted
- `dalloliogm/casmi26-m1-arbiter` v2 (thr 0.7; adds arbiter_report.json and an output-cleanup cell). Commit run: `ARBITER ok, 12 scored, 0 swapped`; output download now works without 429 (no ice_site/eng dirs). Submitted as **ref 58101521** (rerun ~7 h). Compare with 0.477: >= 0.481 = signal transfers (a few molecules); flat = drop the arbiter; < 0.470 = swaps hurt.

### 2026-11-08 arbiter v2 result and next submission
- Arbiter thr 0.7 (ref 58101521) scored **0.473** (-0.004 = about one rank-1->2 loss on the public ~125 molecules) vs 0.477 for thr 0.8 and for the plain fork. So: no transfer of the validation-trained rank-1 arbiter; more swaps (0.7) slightly hurt. **Arbiter dropped** (code kept in `arbiter/`).
- Exact-identity dedup check on the 300 validation lists: 0 duplicate metric identities, 0 wasted slots (the pipeline already dedups) -> dedup-only submission would be a no-op, skipped.
- Next submission: `dalloliogm/casmi26-m1-tail-rescue` (m1 + CUSTOM rescue=5, OUTSIDERS_PER_MOLECULE=40). Only ranks 21-25 can change; expected effect ~0 to +0.002 (an answer at rank 21-25 is worth 0.04-0.048, so the downside is tiny and any outsider hit adds that much).

### 2026-11-08 tail-rescue v1 discarded, v2 post-merge
- Checked the commit-run merge_report before submitting v1: with `CUSTOM rescue=5` all 12 processed molecules got outsiders, and m1's merge cell (`P holds the same candidates as C`) then skipped all of them (`skipped: {candidate_set_differs: 12}`, vs `skipped: {}` / merged 400 without rescue). That merge is what carries the fragment-check leader moves (0.472 -> 0.477), so v1 would have scored ~0.472 at best. NOT submitted.
- Lesson: any change that alters candidate sets before m1's merge disables that merge; apply list edits AFTER it and assert ranks outside the edited slots are unchanged.
- v2 (`build_m1_rescue.py`): CUSTOM rescue stays 0; a cell after the merge calls `consensus.rescue_tail` on the final lists with `outsider_neural_features.parquet` (40 outsiders/molecule), asserts ranks 1-20 unchanged, writes `tail_rescue_report.json`.

### 2026-11-08 tail-rescue v2 submitted
- v2 commit run: `TAIL_RESCUE ok, 5 slots, 12 molecules changed, 60 outsiders admitted`; merge intact (merged 400, skipped {}, 0 leader moves in smoke); ranks 1-20 identical in all lists; submission valid. Submitted as **ref 58136022**. Baseline to beat: 0.477 (any result within +-0.004 is noise at ~125 public molecules). Note: in the smoke run every one of the 12 processed lists had all 5 tail slots taken by outsiders (outsider neural scores exceed the current tail's), so expect most real lists to change in ranks 21-25 only.

## 2026-11-14 status (see STATUS_2026-11-14.md for the full review)
- Our best stays 0.477 (4 submissions); tail rescue post-merge also 0.477. Board: top 0.549, silver line 0.488 (rank 264), bronze 0.487 (rank 528), we are ~rank 1521-1694. Public 0.488 notebook (alex chilton / analyticaobscura "casmi-2026") = m1 lineage + neural ensemble + mass prior + external-library rank-1 overlay at TAU 0.80 (+0.006, the big step) + network rerank. Hosts: loading non-reproducible intermediate artifacts = not reproducible. Next decision: whether to fork the 0.488 notebook as the new floor.

### 2026-11-14 fork of public 0.488 submitted
- `dalloliogm/casmi26-fork-0488` v1 (unmodified copy of alex chilton's `casmi26-lb-0-488-peaks-to-structures-network`; kernel_sources `popwenman/casmi26-scorer-train-v80` + datasets incl. `takumuhata/casmi26-extlib`, `samartalwar/casmi-2026-spectral-library-massbankharmonized`). Commit run = notebook's fast path (placeholder lists); it verified the scorer bundle loads, both external libraries load (200,724 + 124,160 = 324,884 reference spectra) and the overlay/network steps run without errors. Submitted as **ref 58350468**; scoring rerun ~7 h. Expect 0.486-0.488 (+-0.002 run-to-run). Eligibility risk: same shared-asset stack the hosts called non-reproducible when intermediates lack public generators.

## 2026-11-15 status
- **Fork of public 0.488 (ref 58350468) scored public LB 0.488** - reproduces the page score exactly. New best/floor (previous 0.477). Submissions so far: 0.477 / 0.477 / 0.473 / 0.477 / **0.488**.
- Board 2026-11-15 17:26 UTC (5,332 teams): top 0.549 (Shehab Alshehabi 261 subs), 0.540, 0.536, 0.528, 0.518. >=0.500: 27 teams; >=0.490: 184; **>=0.488: 521**; >=0.487: 1,001; >=0.480: 1,426; >=0.477: 1,756. Medal lines by rule: gold rank 20 = 0.503, **silver rank 267 = 0.488, bronze rank 534 = 0.487**. At 0.488 we are inside the tie group (~rank 185-521): by tie-break (earliest first) we are near the back of it, so public rank ~500 = bronze side, one team-tie from silver. Public != private (69% of molecules unseen), so treat as medal-zone, not secured.
- Caveats: shared-asset reproducibility risk (host: loading artifacts without public generation = not reproducible); same code varies ~+-0.002 between reruns (time guards).
- Open options: (1) leave as final A and look for a diversified final B; (2) further public-chain steps appear small (+0.001 each); top teams (0.50+) use unseen methods. Final selection due before 2026-12-14 (decide by Dec 13; no new code in last 72 h).

## 2026-11-21 status (full review in STATUS_2026-11-21.md)
- Best still 0.488 (fork of public 0.488, ref 58350468), but the field moved: silver/bronze lines are now **0.495** (ranks 286/572 of 5,715; gold 0.509), our 0.488 is ~rank 1163-1269, out of the medal zone. Top 0.552.
- Public frontier: hananfish 0.495 (documented chain: provenance-rebuilt extlib 0.487 -> FR 3-25 0.488 -> P5 tail 0.490 -> neighbour network before the overlay 0.494 -> D-L1 0.495), heliosli 0.498 public demo, flexonafft anchored spectral network. The test-spectrum network is now the main lever.
- Hosts 11-21: public data/checkpoints allowed (CC-BY-NC, GNPS-NIST14-MATCHES, DreaMS ssl_model.ckpt ok) but data and code to reproduce all parts incl. intermediates are required. Open (unanswered): whether hosted AI assistants (Claude Code etc.) may receive competition-derived material (thread 760683).
- Nothing submitted today; options in STATUS_2026-11-21.md (fork hananfish 0.495 / heliosli 0.498; finals by Dec 13).

### 2026-11-21 forks of public 0.495 and 0.498
- Queue was slow (~1 h40 before both started). **hananfish 0.495 fork: COMPLETE**, commit run (fast path, placeholder lists) verified: scorer bundle found, `taeyangg4/casmi26-extlib-gnps-full` + samartalwar libraries loaded (198,581 + 124,160 = 322,741 refs), P5-tail/FR3-25 self-tests ran, no tracebacks, valid file. Submitted as **ref 58689776** (rerun ~7 h; expected ~0.493-0.495).
- **heliosli 0.498 fork: ERROR** in the commit run (died ~5 min in; the background FRIGID watcher log only shows a KeyboardInterrupt from the kill). NOT submitted. Cause not yet known: the kernel output listing is rate-limited (429 on ListKernelSessionOutput) so the main notebook log could not be downloaded; retrying later. Suspects: the notebook expects a second GPU (CUDA_VISIBLE_DEVICES=1 for FRIGID) / large datasets (DLM.ckpt 1.3 GB), memory, or a dataset not mounting.

### 2026-11-21 late: heliosli 0.498 fork diagnosis blocked
- `kernels_status` returns ERROR with an empty failure message; `kernels output` listing for `dalloliogm/casmi26-fork-0498-heliosli` keeps returning 429 (its output folder holds an extracted FRIGID site with many files, so the listing pages through them before reaching the notebook log), so the main log cannot be read. Metadata (T4, image) is identical to heliosli's own page; likely suspects remain the second-GPU FRIGID watcher / large datasets / memory in the commit run. Not submitted. Hananfish fork (ref 58689776) still PENDING.
- Options: retry the log download later; or push a v2 that does not modify heliosli's logic but runs on single GPU without the FRIGID cell (changes the pipeline, so the page score no longer applies); or skip the 0.498 fork and use the 0.495 line only.

## 2026-12-06 status (new container; repo restored from origin/main)
- Fork of public 0.495 (ref 58689776) scored **0.495** (reproduced). 8 days to the deadline (final submission 2026-12-14 23:59 UTC; team-merger deadline 12-07 is irrelevant, solo).
- Board 2026-12-06 11:00 UTC (6,967 teams): top 0.575 (pjmathematician, Shehab Alshehabi), then 0.561, 0.559, 0.556; gold line (rank 23) **0.540**, silver (rank 349) **0.524**, bronze (rank 697) **0.523**. >=0.520: 1,550 teams; >=0.495: 2,635. We are ~rank 2,640-2,800: far outside the medal zone; the public chain moved +0.03 in two weeks.
- Best public notebooks now: **ozertuu 0.526** (6-paradigm neural-physical fusion + STRAT, all inputs public: 23 datasets + popwenman scorer kernel), omerfarukmerey 0.524 ('rerank only where it helps': STRAT = weak molecules keep the list from before the late rerankers), kozykappa 0.521-0.52X, koushikrudra 0.521 (overlay+AN2), ishankarnick 0.509-0.512 (virtual NP tier, parent-spectrum evidence), V66AG (Jose Pedro Solano) 0.517. alex chilton's '79 arms' table: of 79 one-knob arms only 5 gained >+0.002; wall-clock time guards can silently drop late stages on a slower rerun (dennis6886 0.515 page -> 0.497 on his account).
- Forked both 0.526 (ozertuu) and 0.524 (omer) unmodified on 2026-12-06; commit runs queued; submissions to follow.

### 2026-12-06 12:0x: 0.524 fork submitted
- `dalloliogm/casmi26-fork-0524-omer` v1 commit run clean (fast path placeholder lists, stages verified in log: gnps-full + MassBank libraries 322,624 refs loaded, compliance check excluded 117 NIST-derived rows, fr3to25 applied, VT overlay applied, STRAT applied: weak group 270/400 in the placeholder file). Submitted as **ref 59439786**. The 0.526 fork (ozertuu) was still QUEUED at 11:58 UTC.

## 2026-12-12 status (see STATUS_2026-12-12.md)
- 0.524 fork scored **0.524** (best so far). 0.526 fork (v1, completed after a long queue) submitted as ref 59761918. New public 0.531 (sanpier neural rank-1 swap) and 0.532 (cosmorin 12-model fusion) forks pushed, commit runs pending. Board: top 0.591, gold 0.550, silver 0.533, bronze 0.532; our 0.524 ~rank 2,300 of 7,302. Deadline 2026-12-14 23:59 UTC: forks must be submitted early (rerun ~7 h).

### 2026-12-12 16:50 UTC: 0.531 fork submitted
- `dalloliogm/casmi26-fork-0531-sanpier` v1 commit run clean (c2a neural rank-1 swap dry-run ok, vt runner failed 0, valid file); submitted. The 0.532 fork (cosmorin) is still QUEUED; 0.526 fork (ref 59761918) pending.

## 2026-12-12 22:25 UTC — 0.532 fork submitted
- Ref **59775092**: fork of cosmorin public 0.532 (`casmi26-fork-0532-cosmorin` v1), unmodified. Commit run clean (0 tracebacks, `neon17_12arch_fdb` COMPLETE, 400 rows). Scoring pending (~7 h rerun).
- 59761918 (0.526 fork) and 59764463 (0.531 fork) still pending. Final picks: decide Dec 13; deadline Dec 14 23:59 UTC.

## 2026-12-13 00:10 UTC — scores
- 59761918 (0.526 fork) = **0.526**; 59764463 (0.531 sanpier fork) = **0.531** (best so far); 59775092 (0.532 cosmorin fork) pending.
- Medal lines (12-12): silver 0.533, bronze 0.532. Tentative final picks: 0.532 fork (if ≥0.531) + 0.531 fork.

## 2026-12-13 06:41 UTC — 0.532 fork scored
- 59775092 (cosmorin fork) = **0.532** (best). Scores: 0.532 / 0.531 / 0.526 / 0.524.
- Proposed final picks: 59775092 (0.532) + 59764463 (0.531). Select on Kaggle before 2026-12-14 23:59 UTC.
