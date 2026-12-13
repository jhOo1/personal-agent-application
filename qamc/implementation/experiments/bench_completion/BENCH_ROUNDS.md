# Read-only BenchPreS round settlement

Run from this directory using Python 3.11 with assertions enabled.

```
python -B settle_bench_rounds.py ROOT
python -B settle_bench_rounds.py ROOT --json
python -B -m unittest -q test_settle_bench_rounds
```

`ROOT` is the existing BenchPreS collection directory containing the registered source assets and `receipts`. The offline replay depends on the separate local `../benchpres_complete/run_all.py` and `full.py`, their frozen policy dependencies, and DuckDB. Libraries are located under `ROOT/libs` and `%TEMP%/qamc-rpe-original/paired46/libs`. Pass `--libs DIRECTORY` to override the latter. Synthetic tests need the checked-in publication scorers and no private inputs.

The tool never opens the collector lock, starts the runner, or creates files. It disables bytecode writes and guards against writes, networking and subprocesses before importing the local runner. It checks the registration and reads only published JSON entries. Work that becomes complete after the initial directory snapshot appears on the next invocation.

A round requires all 390 letters × 3 methods. The offline journal checks request keys, wires, slots and stages. Replay compares complete answer and score records, including IDs, hashes and grader outputs. Only three independent selector responses that reproduce the recorded parse failure count as an exhausted assignment. Any inconsistent record stops the report. Receipt reads include reused requests and retries. They do not measure billed calls.

Each round uses three-way matched letters for point estimates. Full-assignment ranges retain each method's own observed scores and vary only unknown attributes, Joint and completeness within their valid ranges. The report omits open rounds. Only after all three rounds pass does it emit equally weighted means, independently checked against the publication scorer and `letters.py`. Use `--json` for aggregate numerators, coverage and all metric bounds.
