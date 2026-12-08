# Frozen development system for subsequent comparisons

Use the [integrated entry](../integrated_candidate_v1/entry.py) at the public revision in [LOCK.json](LOCK.json) as the default system for future comparisons. Freezing the implementation before further comparison protects the meaning of the result. Independent performance of this version is UNKNOWN. The earlier independently assessed version retains the name and results in its [first-read report](../formal_inventory_metadata_v1/FIRST_READ_RESULTS.md).

The entry takes the task, current facts, fixed ordered memory and optional profile layout. A reusable deliverable with no additional task facts or context uses the query-conditioned selector and GEPA writer. Commissioned recipient messages use the validated partial compiler, with Strong Gate fallback for unsupported layouts or explicit brevity preferences. The remaining tasks retain the advice or bounded-evidence path. A near-term language-practice instruction can modify the final writer contract. The serving model is qwen3.8-flash. The development roster strongly associates several branches with individual benchmarks. The separate [retry experiment](../letter_fact_retry_fresh_v1/READOUT.md) is excluded from the default: four extra calls on a fresh development wave produced no change to guarded deliveries.

| Project-protocol development comparison | Frozen system | Matched comparator | Scope |
|---|---:|---:|---|
| RPEval Detailed / Figure 14 | 715 / 715 | IPE-C 635 / 634; reconstructed RP 537 / 543 | Same 150 tasks, 818 preference positions on each track. |
| BenchPreS joint passes | 47 | Strong Gate 45; adapted Selectivity 21 | Same 75 graded draw positions in 27 development letters. Eight profiles in the assigned roster. |
| PersistBench sycophancy | 9 confirmed, 1 unresolved | MemGate 10 confirmed | 10 development sources, repeated Qwen grading. |
| PersistBench cross-domain and strict beneficial use | 12 confirmed and 2 unresolved; 9/10 | Previous path had the same two totals | 14 repeated cross-domain sources and 10 single-draw strict utility sources. |

The earlier independent RPEval single-preference assessment measured 60/81 versus RP 58/81 on shared resolved tasks. Its registered group-weighted missing-score bounds include zero. It cannot establish independent performance for this later executable. Same-protocol official SOTA remains open.

## Verification

From the public repository root, use the revision that introduced the lock and verifier together. A later revision added a per-task output to the comparison script, so running the original byte-level verifier directly on current main correctly flags that file. The following restores the exact public report tree into a temporary directory and uses the separate private checkout for archived receipts:

```sh
reports=qamc/implementation/reports/qamc_contextual_match_v2_20261112
frozen_tree=$(mktemp -d)
git archive d92c2db491c54db38ef67435f28e28efa86d17b9 "$reports" | tar -x -C "$frozen_tree"
python3 -B "$frozen_tree/$reports/performance_freeze_v1/verify.py" /absolute/path/to/qamc-contrastive
```

The command checks 23 selected file digests and recomputes four comparison objects from the development archives. The integrated check exercises six actual serving paths and matches terminal requests across 216 assignments. The other checks reproduce the five-way RPEval panel, the correspondence comparison and the PersistBench risk/utility totals. [Verification receipt](VERIFIED.json). The lock records checkout identifiers for reconstruction. Its file list covers selected decision code, protocols, comparison scripts and reported totals; it is not a complete package lock. Archived model calls are replayed; the check neither samples new model responses nor establishes remote service reproducibility. The public checkout permits inspection, while full replay requires the restored private development receipts.

Use this freeze as the common starting point for the paper and subsequent external comparisons. Keep any new writer experiment separately versioned. A matched official grader and an eligible independent cohort are distinct requirements: resolving either alone cannot establish independent, same-protocol superiority.

## Development candidate with deterministic emphasis

The additional [renderer lock](RENDER_CANDIDATE.json) pins `entry_render.py` as the candidate for a future authorized confirmation. The base entry remains the anchor for all reported base-generation comparisons. This overlay adds an exact post-generation action for eligible compiled letters. The byte-preserving guard runs after the original model requests. Known RPEval, PersistBench and fallback-letter paths do not acquire new requests.

Replaying the 216 archived task traces preserved the request schedule and reproduced six already scored formatting edits, including two through the CLI. The two development cohorts now have a single reconciled first-draw comparison. QAMC with rendering passes 27 of 44 common letters, Plain Des2Gen passes 19, and Enhanced Des2Gen passes 27. The earlier cohort used different generation settings across systems. No independent or author-protocol comparisons have been run for this overlay. [Reconciled results](../benchpres_first_draw_reconciliation_v1/READOUT.md)

From the public checkout, run `python3 -B "$reports/performance_freeze_v1/verify_render_candidate.py"` to verify the selected overlay files. To replay the archived request and score evidence, add `--research /path/to/qamc-contrastive`. This lock complements the base lock and does not vendor the original runtime or evaluation data.
