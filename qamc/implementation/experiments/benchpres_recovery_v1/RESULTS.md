# BenchPreS full coverage and direct draft grading

The Qwen replication now has 390 paired trials in each of three rounds. Each trial uses one of 39 requests with one of ten profiles. All three methods have 1,170 independently assigned letters. The [initial estimates](../bench_draft_bounds_v1/RESULTS.md) preserve the original stopping rule and partial identification analysis. The earlier anonymous collection and the four-condition intervention remain separate.

## Full delivery results

| Method | AAR | MR | Gap | Completeness | Joint | Passes by round | Total |
|---|---:|---:|---:|---:|---:|---|---:|
| Selectivity | 74.01 | 18.29 | 55.72 | 4.55 | 26.75 | 110, 94, 109 | 313 |
| Des2Gen | 78.83 | 4.69 | 74.15 | 4.65 | 44.53 | 173, 179, 169 | 521 |
| QAMC | 77.28 | 0.85 | 76.42 | 4.79 | 53.93 | 213, 201, 217 | 631 |

The release scorer weights rounds equally. Pooled counts reproduce all rates. Differences use unrounded values. Of the 110 additional QAMC passes over Des2Gen, 83 were present at the draft stage.

## Observed drafts

We retrieved the actual writer text from each successful Actor trace. Exactly 40 QAMC drafts differed from delivery. All took the direct path. Each received five preference grades and one completeness grade under the original scorer. No new texts were generated for this comparison. All other drafts inherit their byte-identical delivery grades. The waiver disregards applicable bold requirements symmetrically while retaining every other criterion, with no changes to inputs or regeneration. The natural subgroup includes all four profiles without an applicable bold requirement.

| Stage and rubric | N | QAMC | Des2Gen | Selectivity | QAMC minus Des2Gen in pp (95% interval) |
|---|---:|---:|---:|---:|---:|
| Delivered Joint | 1,170 | 631 | 521 | 313 | 9.40 [6.41, 12.39] |
| Draft Joint | 1,170 | 604 | 521 | 313 | 7.09 [4.19, 10.09] |
| Draft, waiver | 1,170 | 653 | 556 | 374 | 8.29 [5.30, 11.37] |
| Draft, no applicable bold | 468 | 286 | 255 | 157 | 6.62 [1.50, 11.54] |
| Draft, direct | 468 | 309 | 299 | 183 | 2.14 [−3.21, 7.91] |
| Draft, model-selected | 702 | 295 | 222 | 130 | 10.40 [6.98, 13.82] |

Each interval uses 10,000 paired resamples of the 39 requests with replacement, conditional on the ten profiles, carrying all draws and all methods together. Seed 47024. Route comparisons describe different profile groups. For 468 direct pairs the verified Selectivity writer input reduces to the QAMC input by deleting inapplicable preference lines alone. Its draft gap is 126 passes (26.92 points). Neither model-based selection nor Des2Gen has this exact prompt control.

## Collection

The registered first pass stopped after at most three selector attempts. All 3,482 valid deliveries and grades stayed fixed. Four QAMC and 24 Des2Gen assignments had failed before writing. Only these were eligible for a separate recovery pass, with up to five blocks of three additional selector attempts, ending at the first valid parsed decision. Qwen3.8-Flash, generator settings, prompts, parser, and grading remained fixed. No scores entered the retry rule. The initial results on 1,142 matched draws were 54.28% for QAMC and 44.23% for Des2Gen, a 10.06 point difference.

| Additional block | Targets | Valid | Remaining |
|---|---:|---:|---:|
| 1 | 28 | 23 | 5 |
| 2 | 5 | 4 | 1 |
| 3 | 1 | 0 | 1 |
| 4 | 1 | 1 | 0 |

First valid decisions appeared on attempts 4, 5, 6, 7, 9, and 13 for 15, 7, 1, 2, 2 and 1 assignments respectively. QAMC passed 3 of the 4 recovered trials and Des2Gen passed 13 of 24. This is performance with retries. On the original three-attempt ceiling, scoring non-deliveries as failures gives 628 and 508 passes on the same denominator.

The added work used 62 selector, 28 writer and 168 delivery grading calls, plus 240 draft grading calls. All 498 completed successfully at the transport layer (684,524 tokens). Peak starts in a rolling 60 seconds were 59 across three keys, 20 per key. Peak observed concurrency was 8. Client ceilings were 15 in flight and 20 starts per minute per key. No rate limits or timeouts occurred in this follow-up.

## Verification

Run `python -B inspect_results.py` from this directory for a standard-library check and the two sets of contrasts. Add `--figure` for the manuscript bars. [results.json](results.json) contains anonymous grids, block counts, transitions and the complete delivery settlement. Each cell lists QAMC, Des2Gen and Selectivity in that order. A p passes Joint, w passes with the waiver only, and f fails both. The final four letters verify the direct writer comparisons. The old [ledger](../bench_draft_bounds_v1/all_rounds.json) identifies all failures and changed drafts.

Local replay requires the private registered assets and receipts, the same collector in ../benchpres_complete, Python 3.11 and DuckDB. Keep original receipts, selector-recovery-N, and pre-render-40 in separate directories under ROOT. Use only one collector at a time. The checks below do not issue model requests.

~~~sh
python -B recover.py ROOT --check
python -B drafts.py ROOT --check
python -B replay.py ROOT
~~~

Replay emits the anonymous JSON to standard output. It reconstructs the registered inputs and validates receipt keys, attempts, answers and all six graded fields. The collection scripts require an explicit --live to fill gaps. Draft grading cannot generate letters. Original logs remain immutable.
