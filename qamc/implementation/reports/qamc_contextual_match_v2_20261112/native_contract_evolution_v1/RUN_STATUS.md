# Run status and recovery

The registration is frozen. The common seed shows 27 of 28 RPEval roots and 18 of 20 PersistBench roots with both grading fields valid in the search partitions. The public snapshot records a prepared comparison, not a completed optimization result. The source-separated check has a frozen roster of six roots per benchmark. Its runner binds the two frontier winner hashes before scoring any promotion answer.

In the original worktree use `run.sh seed`, `run.sh trace`, `run.sh score` and then `promote.sh --execute`, in this order. The original private run directory is `runs/qamc_contextual_match_v2_20261112/native_contract_evolution_v1/`. Check active workers, their logs and the stage ledgers before starting a command. The public snapshot alone cannot reconstruct exact author data, prior results and service bindings. The recovery files include `private/FROZEN.json`, `private/BASE`, `private/TRACE`, `private/SCORE` and the stage request journals. `private/PROMOTION_SELECTION.json` records the winner lock. Logs and raw responses stay in the original workspace.

Use `aggregate.py` in the original worktree for counts, reported tokens, latency, and both search results. `--require-complete` rejects an in-flight ledger. See [published judge availability](JUDGE_REPRODUCIBILITY.md) before planning author-protocol rescoring.
