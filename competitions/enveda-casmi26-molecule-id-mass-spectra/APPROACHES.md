# Approaches

Track modeling approaches, experiments, submissions, and outcomes here. Prefer short entries with enough detail that a future chat can understand what was tried and whether it is worth revisiting.

## Current Best

| Date | Approach | Local CV | Public LB | Private LB | Notebook/commit | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-10-31 | Fork of public m1 (busyaprime, 0.477): v4g pipeline + neural RRF .25/.75 + fragment check | n/a | 0.477 (ref 57838262, reproduced 2026-11-01) | - | dalloliogm/casmi26-fork-m1-0477 v1 | quick catch-up submission, unmodified |
| 2026-11-05 | m1 + rank-1 arbiter (LightGBM on ICEBERG/GLACIER/fragment/structure, swap leader with rank 2-6 if P>0.8) | grouped CV +0.025 (clean features, validation dump; optimistic) | 0.477 (ref 58019927; = baseline, no measurable effect) | - | dalloliogm/casmi26-m1-arbiter v1 | expect +0.005-0.015 vs 0.477 |
| 2026-11-07 | m1 + rank-1 arbiter, thr 0.7 (same model as thr 0.8 run) | grouped CV +0.036 (clean, lgbm, 0.7; ~27 swaps/300) | 0.473 (ref 58101521; -0.004 vs baseline) | - | dalloliogm/casmi26-m1-arbiter v2 | tests whether more swaps help; v1 (0.8) = 0.477 |
| 2026-11-08 | m1 + tail rescue (outside candidates compete by neural score for ranks 21-25; 40 outsiders/molecule), no arbiter | n/a (validation has ~100% recall) | v1 DISCARDED; v2 = 0.477 (ref 58136022, flat vs baseline) | - | dalloliogm/casmi26-m1-tail-rescue v2 | v1 put rescue inside CUSTOM -> m1's merge skipped every molecule with a changed candidate set (candidate_set_differs 12/12 in the smoke run), which would drop the fragment-check rank-1 moves (+0.005). v2 applies the rescue after the merge |
| 2026-11-14 | Fork of public 0.488 (alex chilton / analyticaobscura `casmi-2026`): m1 lineage + neural ensemble + mass prior + external-library rank-1 overlay (TAU 0.80) + network rerank | n/a | **0.488** (ref 58350468; reproduces the page score) | - | dalloliogm/casmi26-fork-0488 v1 | unmodified, attributed; new floor if it reproduces ~0.486-0.488 |
| 2026-11-21 | Fork of public 0.495 (hananfish `casmi26-0498-lotus-verify`; base guhongbin v589 + provenance-rebuilt extlib `taeyangg4/casmi26-extlib-gnps-full` + FR 3-25 + P5 tail + neighbour network D-L1) | n/a | **0.495** (ref 58689776; reproduces the page score) | - | dalloliogm/casmi26-fork-0495-hananfish v1 | unmodified, attributed |
| 2026-11-21 | Fork of public 0.498 (heliosli `casmi26-0-498-public-demo`: FRIGID E1 on a 2nd T4 + joint ranker + RR v3 etc.) | n/a | NOT SUBMITTED: commit run ERRORed | - | dalloliogm/casmi26-fork-0498-heliosli v1 | cause being diagnosed |
| 2026-12-06 | Fork of public 0.526 (ozertuu `0-524-casmi26-dual-neural-physical-isomer`; omerfarukmerey 0.524 STRAT base + jnliang fwdfrag/crossphys/isomercross scorers, all-polarity) | n/a | pending | - | dalloliogm/casmi26-fork-0526-ozertuu v1 | unmodified, attributed |
| 2026-12-06 | Fork of public 0.524 (omerfarukmerey `casmi26-lb-0-524-rerank-only-where-it-helps`: V66AG analog channel + virtual NP tier + overlay/AN2/ICE+GL, STRAT rule) | n/a | pending | - | dalloliogm/casmi26-fork-0524-omer v1 | **0.524** (ref 59439786, reproduced); commit run clean, all stages ran incl. STRAT; alex chilton reproduced 0.524 exactly |
| 2026-12-12 | Fork of public 0.526 (jnliang e160 via ozertuu: 6-model KEEP1 fusion + STRAT) | n/a | pending (ref 59761918) | - | dalloliogm/casmi26-fork-0526-ozertuu v1 | unmodified |
| 2026-12-12 | Fork of public 0.532 (cosmorin: 12-arch rank 2-25 fusion on sanpier 0.531 neural rank-1 swap) | n/a | pending | - | dalloliogm/casmi26-fork-0532-cosmorin v1 | deadline-critical |
| 2026-12-12 | Fork of public 0.531 (sanpier neural rank-1 swap on ICE-blind lists) | n/a | pending (submitted 2026-12-12 ~16:50 UTC) | - | dalloliogm/casmi26-fork-0531-sanpier v1 | all inputs public; commit run clean |

## Tried

| Date | Approach | Changes | Local CV | Public LB | Outcome | Follow-up |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-10-03 | Library cosine retrieval | class-1 only | 0.917 (class-1 holdout) | 0.140 | Hidden test mostly class 2/3 | superseded |
| 2026-10-03 | Own FP-MLP + pool candidates + thresholded lib | pool_popularity candidates | 0.657 (optimistic) | 0.191 | superseded | - |
| 2026-10-03 | + PubChem tier (4000/window) | wider candidates | 0.368 honest | 0.175 | weak encoder cannot rank extra isomers | needs strong encoder first |
| 2026-10-04 | Public FPNet (v4) | swap encoder | 0.865 | 0.292-0.297 | big jump | - |
| 2026-10-04 | NP-panel tuned blend (v5) | pop .25, nn .5 | 0.748 NP panel | 0.255 | panel not representative | never tune on panel |
| 2026-10-04 | FPNet x4 + merged views (v6) | ensemble | 0.863 | 0.290 | no gain | - |
| 2026-10-04..06 | Fork public pipeline (FPNet+LGBM+tier+ICEBERG/GLACIER) | none | - | 0.363-0.379 | +0.08 | best old floor (POP_MU .15 = 0.379) |
| 2026-10-09 | Prize path own FPNet (train.parquet+COCONUT) | 100k steps | 0.70 held-out | 0.261 | prize-eligible, weak | - |
| 2026-10-10 | Prize path + own PubChem tier channel | delta=1 | - | 0.209 | hurt | - |
| 2026-10-10 | Prize path train3 (merging+aug+EMA) + tier delta=4 | regularised | 0.706 | 0.274 | best prize-eligible | - |

## Backlog

| Idea | Rationale | Expected impact | Cost | Priority |
| --- | --- | --- | --- | --- |
| TBD | TBD | TBD | TBD | TBD |

## Abandoned

| Approach | Why dropped | Evidence | Revisit if |
| --- | --- | --- | --- |
| TBD | TBD | TBD | TBD |


## Library retrieval baseline (notebook: casmi26-library-retrieval-baseline)

- Neutral mass from adduct -> shortlist train structures by formula mass (max(0.01 Da, 15 ppm)); binned (0.02 Da) sqrt-intensity cosine; best match per structure per spectrum, mean across molecule's spectra; top 25 unique inchikey14.
- Only class 1. Status: untested on real data.
