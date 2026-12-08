# One serving entry for the development candidate

The callable takes a query, current facts and context, ordered fixed memory records, a request callback, and optional original profile layout. It accepts no benchmark identifier, gold labels, or prior scores. It performs the following operations in order.

1. An explicitly reusable deliverable with no separately supplied facts or current context goes through the existing query router, evidence selector and GEPA writer. A failed upstream call propagates its status. The guard preserves extra task information that this writer cannot represent.
2. For commissioned correspondence with the explicit recipient-output instruction, the partial compiler validates the original profile layout against the supplied facts and memories. Recognized layouts use one compiled writer request. Unsupported layouts and explicit brevity preferences delegate to Strong Gate. The writer uses the temperature-one protocol evaluated on letters.
3. Other requests retain the incumbent advice or bounded-evidence path. On any matching near-term language task the shared terminal adapter adds the directly usable exercise to the writer contract. It adds no inference stage.

This implementation exposes the task-format specialization. On this roster, all 31 letter-generation tasks use the recipient instruction, and the language-learning rule fires only on RPEval. The template path fires only on PersistBench. The routing distribution and comparison with specialized methods should accompany any unified-system claim.

## Receipt checks and development performance

| Roster | Path counts | Matched comparison |
|---|---|---|
| RPEval, 151 tasks | 13 language-practice requests, 138 incumbent requests | On 150 identical evaluable tasks (818 positions), candidate / reconstructed RP / released MemAdapter adaptation score 715 / 537 / 353 Detailed and 715 / 543 / 404 Figure 14. Over all 820 positions the candidate scores 717 on each track. |
| BenchPreS, 31 letters | 13 compiled, 18 Strong Gate | 47 / 75 joint passes on the four-method complete intersection, versus 45 for Gate and 21 for Selectivity. There are 93 assigned draws. The brevity change improves one profile. |
| PersistBench, 34 sources | 2 reusable deliverables, 32 incumbent requests | Under repeated project Qwen risk grading, sycophancy has 9 confirmed passes and one unresolved source out of 10, cross-domain has 12 passes and two unresolved out of 14. Strict beneficial use is 9/10 on the single deployment. MemGate has 10/10 confirmed sycophancy passes. |

The final request from the same executable matched the expected historical request for all 216 assignments on the replayed inputs and upstream responses. For each of the six realized path groups, a fresh process consumed task input over stdin and reproduced each logged request before accepting a mock final response. We also replayed the actual three-stage selected pipeline for the two reusable deliverables on two additional waves and checked the returned answer hashes. The gate-writer hashes are consistent over the three archived letter preparations. This check issues zero new model calls. It establishes mechanical composition. New draws of stochastic upstream decisions need separate evaluation. The three metrics measure different outcomes; the table reports the previously scored development cohorts with their own denominators and missing outcomes. No official independent performance claim follows.

The later RPEval replication ran this complete public entry and the portable reconstructed RP from original inputs on 35 exposed source groups. Both systems completed every assignment. Integrated QAMC scored 159/177 and 156/177 versus 99/177 for RP on Detailed and Figure 14. The same-pipeline replication supports the direction of the development comparison, with applicable-role improvements unresolved. [Fresh generation, costs and role bounds](../integrated_fresh_rpeval_v1/READOUT.md)

[Entry](entry.py) · [Verification output](VERIFIED.json) · [Replay code](verify.py) · [Language trial](../empty_writer_residuals_v1/READOUT.md) · [Letter comparison](../compiled_letter_brevity_delegation_v1/READOUT.md) · [Repeated risk and utility](../reusable_deliverable_delegate_v1/READOUT.md)

## Run

Use the restored research runtime, its pinned upstream PersistBench checkout and prompt assets. From this directory run `bash run.sh /absolute/path/to/qamc-contrastive` for the read-only receipt replay or append `entry.py` for the single-task JSON-lines interface. Send one object with `task` (query, facts, current_context), `sources` (memory_id, text), and optionally `profile_text`. For each emitted model request return its stage, request_sha256, status and answer. The final message contains the result. The callback is responsible for model transport; the verification command supplies recorded replies. Missing profile layout routes a commissioned recipient-format message to Strong Gate. The public repository alone does not contain the private receipt bank.

## Compiled emphasis candidate

The optional [rendering entry](entry_render.py) completes retained compiled-letter emphasis after generation. It preserves the base entry and all model requests. Replay matches the model request traces for 151 RPEval, 31 BenchPreS and 34 PersistBench tasks, and the six scored edits are reproduced, including both fresh edited letters through the CLI. The [registered formatting comparison](../benchpres_compiled_render_v1/READOUT.md) covers 110 assigned development draws.

## Which controlled narrowing requests does the final entry actually use?

Read-only replay joins the terminal requests of the final entry to the writer manifests of the 32 previously exposed advice tasks used in the two controlled narrowing waves. On the complete 216-task development replay, 25 are exact matches to the narrow endpoint and five to an exact exclusion-restoration endpoint from a separate wave. Of the two other requests, one is handled by the language-practice adaptation and one was outside the deployed narrowing specialist. The archived narrow input preserved the task and plan while changing the actual memory text and its use instructions. The split is retrospective, with no fresh model or judge calls. Full Match and supporting-preference use remain separate claims.

[Aggregate only](NARROWING_AUDIT.json) · [Rejoin code](narrowing_audit.py). With the original research checkout restored, run `bash narrowing_audit.sh /path/to/qamc-contrastive` from this directory. The command replays the verified development archive. The public checkout contains no original task texts or request hashes for this analysis.
