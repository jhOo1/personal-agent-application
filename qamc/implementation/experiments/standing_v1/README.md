# Frozen memory control on NLSI

The [protocol](DESIGN.md) was fixed in f5742cb6. A validation-only parser note (f218a139) precedes the test download. The input manifest and writer implementation were committed in aa17315a before any inference. The three original benchmark panels use their existing generation contracts.

## Inputs

Python 3.11. Copy train.jsonl, val.jsonl and test.jsonl from the pinned [NLSI dataset](https://huggingface.co/datasets/nikitam/nlsi/tree/ff0d567adf82518a1694389d116629c980855ddb) and experiments/prompts/DIRECT.txt from the pinned [NLSI source](https://github.com/nikitacs16/nlsi/tree/82a2b01c3c64ca6e20bba8bc50206b475c14b000) to an external ROOT named standing_v1. Preserve subdirectories and original bytes. See [scoring](SCORING.md) for the six read-only scoring files required under the same root. The suite checks SHA-256 for all source assets. The files containing text and service responses stay outside the repository.

Use the original QAMC environment and imports from paired_switch_v1. Without a provider configuration the following commands can still verify data and tests. Run from this directory.

```sh
python -B standing_data.py ROOT
python -B sample_run.py ROOT pilot --check
python -B sample_run.py ROOT test --check
python -B test_native.py --root ROOT
python -B -m unittest -q test_standing test_estimate
```

## Run or replay

The collection script uses the existing three-key client and private experiment lock. Only the explicit --live switch sends requests. A live process requires the standing_v1 reservation on the existing shared queue with the letter job paused and at least 65 seconds of quiet after the last request. On restart provide the same ROOT and phase. The sampler reuses the original content-addressed responses and validates the header. Twelve already-used validation examples form the pilot. Test inference also requires a passed pilot and a further quiet period. API call predictions are parsed as inert data.

```sh
python -B sample_run.py ROOT pilot --live
python -B sample_run.py ROOT test --live
```

Without --live the sampler replays the exact requests and intercepts the controller at the writer. The offline extractor verifies the complete private outputs, checks all receipt counts, and joins references. The phrase --publish-ledger below denotes writing three new files to the local directory. No data is sent. Existing files must be identical. Omit that flag to check all three instead.

```sh
python -B sample_run.py ROOT pilot
python -B sample_run.py ROOT test
python -B extract_actions.py ROOT --publish-ledger
python -B estimate.py actions.json --check results.json
```

The last command needs only the standard library. Each action row includes the public example ID, original instruction positions, per-arm output validity, source indices, action exactness, counts of missing and extra field triples, and secondary scorer results. Equal integer request labels within one row denote a shared writer response. They have no meaning across rows. The source scores use the observable record set, even when the downstream writer has a syntax failure. Costs per method count the common plan, the corresponding policy calls, and the final draft when available. The union counts reused calls once. Only the overall service timing accounts for transport-level retries.
## Reporting checks

Run `python -B action_table.py` in the same directory as the complete released ledger to render the manuscript table on stdout. No service access is needed. It recomputes all summary fields and enforces a common denominator. Keep and Other use the pooled counts of applicable and irrelevant instructions, respectively. Set counts whole instruction subsets. Action counts exact matches to the full collection of calls.

For the additional offline sensitivity checks, run `python -B sensitivity.py ROOT` after test collection. This compares candidate-level versus group-level deduplication, verifies writer request digests, tests symmetric whitespace handling on references, and runs the author slot scorers without the primary syntax gate. It leaves the original sample and primary scores intact.
