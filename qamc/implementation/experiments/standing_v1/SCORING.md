# Offline NLSI action scoring

Use Python 3.11 with the standard library. Work in this directory and pass the external data directory as `ROOT`. Preserve the original bytes and line endings of each file. The paths below are relative to `ROOT`.

| Pinned source | Local files |
| --- | --- |
| [NLSI validation](https://huggingface.co/datasets/nikitam/nlsi/blob/ff0d567adf82518a1694389d116629c980855ddb/val.jsonl) | `val.jsonl` for the self-check only |
| [NLSI evaluator](https://github.com/nikitacs16/nlsi/tree/82a2b01c3c64ca6e20bba8bc50206b475c14b000) | `nlsi/interpret/utils.py`, `nlsi/evaluation/eval.py`, `experiments/scripts/analyze_evals.py` |
| [TAPS evaluator](https://github.com/grill-lab/taps/tree/c38ecf54fd25b6f92a7bd1295538fd49b6a2fc96) | `taps/src/evaluation/utils.py`, `taps/src/evaluation/evaluator.py`, `taps/data/locations.json` |

`native.py` checks SHA-256 against `_HASHES` before loading the listed author definitions in memory. It uses the verified TAPS location table. No external package imports, downloads, model calls or action execution are needed.

```text
python -B native.py ROOT
python -B test_native.py --root ROOT -v
```

## Primary action score

Compare `normalized_calls(gold_lines) == normalized_calls(predicted_lines)` for valid deliveries. Both arguments are lists of individual calls. The parser ignores empty argument positions outside quoted literals, including a leading comma. The strict `canonical_calls(lines)` parser retains the earlier grammar. Record strict failures separately. Each parser accepts a named `Get[A-Za-z]+` action with string literal keyword arguments. It rejects positional arguments, duplicate case-insensitive keys and nested calls. It reads the syntax tree only. Matching ignores order and case, collapses whitespace in values and counts repeated calls.

An empty list produces an empty counter. Score absent or invalid predictions zero before comparing counters. A reference that still fails parsing stays in the denominator and is flagged separately as specified in DESIGN.md.

## Author sensitivity checks

Call `native_rows(Path(ROOT), gold, pred)` with equally long lists of call lists. Use original call strings, with `[]` for absent or unparseable predictions. The returned rows preserve input order. Each evaluator supplies `_exact`, `_f1`, `_call_count_diff` and `_error` with prefix `nlsi` or `taps`. NLSI exact requires equal call counts. TAPS exact uses its slot set and reports count disagreement separately. Each scorer retains its own text processing. A row-local exception gives the affected evaluator a stage and exception class in its error field and `None` for its metrics. Report these errors separately. Missing files and hash failures stop scoring.

## Validation replay

All 251 references contain 359 calls in total. Strict parsing accepts 239 references. Empty positions affect 16 calls in the other 12 references. Symmetric normalization accepts all 251 and preserves every strict match. Using the untouched references as predictions gives 236 NLSI exact matches with mean F1 0.95140121 and 247 TAPS exact matches with mean F1 0.99742580. These are parser checks on reference text, independent of model performance.
