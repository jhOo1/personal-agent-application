# Reproduce the frozen CUPID assessment

[Protocol](PROTOCOL.md) specifies the data and scores. [Preregistration](PREREGISTRATION.json) records the private freeze digest, counts and before-result dispatch audit. The author evaluator and dataset are pinned to the exact revisions there. The data and source-level ledger are kept in the restricted research environment. The published method and the test adapter remain distinct.

## Setup

Use Python 3.12 with PyYAML 6.0.3, PyArrow 19.0.1, and the frozen serving installation's tokenizer dependency. The author scorer checkout should be at the recorded commit. Use the Parquet from the recorded dataset revision. The execution command requires the existing research gateway integration and exposure archives from the restricted QAMC checkout.

```sh
export PYTHONPATH="$research_checkout/src:$research_checkout"
umask 077
python3.12 -B trial.py prepare \
  --root "$private_run" --dataset "$cupid_parquet" \
  --author "$cupid_author_checkout" --research "$research_checkout"
```

Check the enrollment counts and freeze digest before the one-time evaluation. The public model entry, protocol and trial implementation are pinned. Stop and reconcile any mismatch before dispatching. To launch, substitute `run` for `prepare` in the same command. The runner stores prior receipts and attempt reservations by request identity. Mark a deliberate stop with a `STOP` file inside the private run directory and let the current in-flight requests settle. A subsequent replay on an authorized run requires the same directory and unchanged manifests. Existing receipts, including unknown or failed deliveries, remain in the denominator.

The [transport amendment](IMPLEMENTATION_AMENDMENT.json) and [capacity amendment](CAPACITY_AMENDMENT.json) identify the allowed wrapper versions for resuming this run. The original freeze digest and staged request manifests remain the identities checked during replay. The child serving program, its capacity limit and every endpoint stay pinned.

Once `ROWS.json` is present, recompute the aggregate without evaluator or generator calls:

```sh
python3.12 -B settle.py "$private_run"
```

The public inventory can verify preregistration and aggregate arithmetic. Full replay needs the restricted receipts and pinned source data. Keep the inputs, references, case IDs, free-text answers and raw scoring files outside public releases.
