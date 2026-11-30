# Archived strong methods on the corrected promotion panel

The study's 12 promotion roots were assigned before the search. The companion reference pass adds archived answers on these exact tasks. Opponents were registered without reading any promotion scores. On RPEval the two references are the companion full RP-Reasoner reconstruction and the archived MemAdapter adaptation. On PersistBench they are the first draw of the released MemGate selector adaptation and the first draw of the author's defensive Rubric. All four have a request-bound answer for all six allocated tasks. BenchPreS Strong Gate is unaffected by this pass.

The RPEval companion RP answer comes from the same documented service and exact original fully active RPEval route. MemAdapter is a distinct memory-use system. The two PersistBench references are historical complete-system answers whose Actor timing may differ from the candidate. Scores are taken only from exact current-service grading receipts using the corrected study's whole-answer score frames. Cross-version approximate or unmatched results are not substituted. Historical delivery failures and journal entries lacking a verified final receipt remain unavailable. The remaining scoring jobs, if any, use the same scorer settings with no generation. The maximum before reuse is 48 scorer requests, with no new Actor calls. The result will establish a same-scorer development comparison and will not reproduce official hosted judges or three-draw PersistBench risk rates.

With the prerequisites restored, `recover.sh opponents freeze` reproduces the opponent roster and stored-answer bindings. `recover.sh opponents compare` requires both corrected winners to have been locked and the 12-root promotion stage to have settled before it opens comparison scores. Output is under `native_contract_evolution_v2/private/matched_opponents`. Its plan and original raw results stay private. The public registration lists only coverage and a digest. [Frozen opponent coverage](REGISTRATION_OPPONENTS.json) · [Original corrected protocol](PROTOCOL.md)

After both stages settle, `recover.sh readout` independently reparses the saved grader responses and checks the winning-instruction and opponent-answer bindings. The output gives a five-method common denominator, judge-specific pairs, and the best and worst raw differences allowed by missing outcomes over every assigned root. For OPB, UPB and FM, lower raw differences are favorable. The readout exports aggregate values only and issues no requests. BenchPreS has no new scores in this experiment.

## Check the Actor-to-grader chain

`cell_receipt_audit.py` independently reconstructs each candidate's Actor request from the frozen card and the exact proposed instruction. It requires the stored answer and status to match the corresponding request receipt. Each grader request is then reconstructed with that answer, matched against the receipt, and reparsed. Cache reuse is checked against the exact legacy request. For a promoted candidate, `--include-promotion` also runs the existing matched-opponent settlement checks before verifying the winning candidates' answer chains.

Run from the original repository root with the restored runtime:

```sh
d=reports/qamc_contextual_match_v2_20261112/native_contract_evolution_v1
eval "$(tail -n +5 "$d/run.sh" | sed '$d')"
../qamc/.venv/bin/python "$d/cell_receipt_audit.py"
```

The first verified snapshot included all 270 settled TRACE candidate-root cells and 138 SCORE cells. It retained four unavailable Actor results and scored from both graders on 394 cells. The check also rejected four in-memory corruptions of an otherwise valid cell: altered Actor answer, substituted grader digest, modified raw grader response, and modified derived score. It never dispatches requests and prints counts without exporting task text, sources, answers or individual scores. This audit checks receipt lineage and leaves semantic grading disagreements unchanged. [Receipt-chain verifier](cell_receipt_audit.py)
