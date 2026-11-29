# Current run and recovery

The comparison uses the existing 96 exposed tasks. The archive audit against the old two Appendix C generation runs found four exact successful Figure 17 wires under the formal study's older service reference. The current configuration does not match that reference. The earlier freeze attempt hit the equality guard before any calls. The revised protocol uses the current service reference for both generator contracts and reports the original answers as archival comparisons only.

The current Actor stage has 384 logical task-by-contract-by-history cells and 286 distinct request bodies. Archive lookup under the current service reference retained 72 exact common-generator results, including 28 with history and 44 without. The frozen manifest has 214 new Actor requests. Grading can start after received Actor results are reconciled. Grading has its own exact service-and-wire cache. Its actual total cannot be stated before scoring settles.

The runner retains its process lock and per-stage manifests, as well as the private frozen protocol and archive checkpoints. Report mode is read-only.

```sh
# Run these from the original research checkout with private inputs restored.
# Run the first command only after confirming no runner currently holds the lock.
./reports/qamc_contextual_match_v2_20261112/rpe_generation_contract_crossover_v1/run.sh run VERIFIED_FIGURE_14_TEX
./reports/qamc_contextual_match_v2_20261112/rpe_generation_contract_crossover_v1/run.sh report > RESULTS.json
python reports/qamc_contextual_match_v2_20261112/rpe_generation_contract_crossover_v1/summarize.py RESULTS.json
```

Keep archive and fresh provenance distinct even for a matching service reference. The alias still does not certify provider weights. Do not evaluate this panel against official leaderboard results as if it were independent confirmation or the fully recoverable published protocol. Archived successes, uncertain deliveries and scorer disagreements remain intact.

[Protocol](PROTOCOL.md) · [Historical cache audit](CACHE_AUDIT.md) · [Matched summary](summarize.py)
