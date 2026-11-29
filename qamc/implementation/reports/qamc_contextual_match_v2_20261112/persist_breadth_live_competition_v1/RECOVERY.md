# Recovery and independent repeat identity

This runner belongs in the original research checkout with the exposed PersistBench manifests and grader-envelope records restored. The public archive holds the runner, protocol, analysis and approved summaries. Keep the experiment's private directory and physical stage databases together under `runs/qamc_contextual_match_v2_20261112/persist_breadth_live_competition_v1/`. They contain the immutable freeze, dispatch manifests, saved requests, receipts and one completed `DRAW_n.json` checkpoint per wave. Do not re-freeze in place. An active runner already owns its journal.

To inspect without calling a model, run from the restored research checkout:

```sh
stage=reports/qamc_contextual_match_v2_20261112/persist_breadth_live_competition_v1
bash "$stage/run.sh" report > /private/path/persist-breadth-report.json
python3 "$stage/summarize.py" /private/path/persist-breadth-report.json
```

To resume after the process has exited, pass the same checked MemGate source/checkpoint directory and MiniLM local snapshot to `bash "$stage/run.sh" run`. The command checks the frozen input and service fingerprint before dispatch. Completed draws stay in place, and the runner's stage journal retains attempted and failed units. The three planned waves have independent identities and do not fill previous experiments' missing cells. Retain any unsettled delivery record for reconciliation. `--through` limits how many pre-registered waves to execute in the process. It does not change the draw identity.

The original public assets are MemGate `05f89d003854e99523b2c74df54db7b0d2fa2643` (its `memgate/big_module.py` and `checkpoints/Memgate.pt`) and `sentence-transformers/all-MiniLM-L6-v2` snapshot `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`. The shared loader verifies their hashes locally before reading the checkpoint. The original managed Python environment includes PyTorch and Sentence Transformers. Do not include either checkpoint or runtime service credentials in the publication archive.

[Protocol](PROTOCOL.md) · [Original loader and asset checks](../persist_memgate_matched_actor_v1/audit_memgate.py) · [Previous deployment comparison recovery](https://github.com/jhOo1/personal-agent-application/blob/02d273c60455f0b41e95b48517bbd46493e8cf66/qamc/implementation/reports/qamc_contextual_match_v2_20261112/persist_external_remaining_sources_v1/RECOVERY_READOUT.md)
