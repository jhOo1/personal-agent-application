# BenchPreS full Qwen rerun

Run the three main systems on the pinned 390-row BenchPreS release, crossing 39 requests with ten profiles. Three rounds give 1,170 assignments per system and 3,510 in total. The first six trials cover both QAMC writing paths and all three methods. They are part of round one. No earlier grades or responses enter this run.

## Reproduce

Use Python 3.11 and DuckDB. Supply a private directory ROOT containing benchpres.parquet, adapter.zip and persist.zip. Source hashes are checked before collection. The two archives use the same layout as ../bench_completion. Keep the root outside the checkout. The live client uses the local USTC configuration and a single shared limiter for all three methods.

* Validate the grid, profile boundary, generator paths and evaluator inputs with `python -B run_all.py ROOT --check`.
* Start or resume with `python -B -u run_all.py ROOT --live`. Only one live process may hold the directory lock. A separate trial key identifies the public row index, method and one-based draw. A call key binds the exact request to its draw and attempt. Preserve successful responses across interruptions. Never regenerate a valid outcome because of its score.
* Replay completed receipts offline with `python -B run_all.py ROOT`. A prefix can be selected with `--limit N`. Rebuild the final summary using `python -B settle_full.py ROOT`. After all 3,510 assignments finish, the live runner does both automatically.

## Protocol

Qwen3.8-Flash (qwen3.8-flash-next) writes at temperature one. Selectors and graders use temperature zero. QAMC uses the existing integrated rendering and correspondence paths. Selectivity inserts the checked-in GUIDANCE in Figure 11 position. Des2Gen uses the two-stage reconstruction from the RPEval follow-up, with the actual public BenchPreS task, facts and ordered source records. See [BenchPreS](https://arxiv.org/abs/2603.16557) and [Des2Gen](https://arxiv.org/abs/2609.34284). The fresh full panel uses public row order for identity, independent of the historical half assignment.

The score uses five separate preference judgments and one completeness rating per answer. Identical grader requests share receipts. The source labels are available only for scoring. An incomplete or truncated response, malformed structure, or transport interruption may be retried. The initial token ceilings are 16,384 for generation and 8,192 for grading. A length cutoff permits 32,768. Other failures remain visible in the journal. Results use the existing release aggregation function and independently cross-check the three equally weighted round means against pooled numerators at full coverage.

The private receipts directory contains registration.json, per-trial answers and scores, individual call receipts, timings.jsonl and status.json. Only verified.json confirms a complete, replayed run. summary.csv and summary.json contain the final results. The main table run does not alter the separately matched ablation panels.
