# Benchmark-specific Actor dispatch

Every RPEval arm inherits the fixed 4,096-token Figure 17 request and every PersistBench arm inherits the fixed 8,192-token GEPA request. The shared transport accepts one token cap per stage. The amendment changes only journal stage assignment, using RPEActor and PersistActor. It leaves full Actor wires, formulator, worksheets, comparisons, grades and the 105-call limit intact. The original frozen plan and dated source commit remain authoritative.

When the original runner has exited, use the existing run environment to invoke the replacement entrypoint. It verifies the original plan exactly and uses the same Formulate journal before sending any downstream request. Previously attempted exact Actor or Judge wires are handled by the existing archive lookup. It never redelivers an unknown request after an observation timeout.

```sh
# From the original research checkout; substitute the verified TeX source.
entry=reports/qamc_contextual_match_v2_20261112/coupled_plan_solver_v1/run.sh
bash -c "$(sed 's@coupled_plan_solver_v1/trial.py@coupled_plan_solver_v1/resume.py@' "$entry")" "$entry" run VERIFIED_FIGURE14_TEX
```

Replace run with report for a no-call verification against the same private records. Read the original process outcome first. Do not run this entry concurrently with the original.

The first attempt also reached the transport circuit while formulating. Two physical receipts had unresolved delivery; an additional claimed row failed before its visible dispatch record was created. Keep all three sample journal entries. After the original process exited and the previously authorized cooldown elapsed, the dispatch database was moved to a private epoch archive. Only the pacing circuit starts a fresh epoch. The original manifest, sample database, receipts and request hashes stay in place. The amendment can skip successful or retained units and place only unclaimed requests. A subsequent transport incident keeps its own stop state and does not trigger automatic re-arming.
