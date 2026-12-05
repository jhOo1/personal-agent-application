# Switching to the reconstructed RP endpoint after history admission

This development-only replay keeps the archived QAMC-P answer whenever the actual terminal writer saw an empty history. Otherwise it substitutes the archived reconstructed RP answer to the original task and full candidate memory. The branch uses only visible history presence. This tests a full endpoint substitution, including its memory representation and generation contract. Online cost equivalence has not been established.

Of 151 assigned RPEval tasks, 150 had paired scores on both project Qwen templates. The switch changed the endpoint on 65. Detailed / Figure 14 totals fell from 705 / 698 to 663 / 657 on the same 816 positions. On 66 tasks containing a dominant preference they fell from 320 / 317 to 285 / 280 on 406 positions. On 24 tasks with supporting preferences and no dominant preference they fell from 130 / 134 to 125 / 131 on 144 positions. These development strata and denominators differ from the independent single-preference evaluation.

On 24 matched development families, a blinded gpt-6.2-astra action assessment required the delivered answers to pass under both the driving history and its all-ignore partner. Frozen QAMC-P passed 7, the switch passed 8 and full reconstructed RP passed 15. The 24 driving inputs were selected from open nonempty paths. These counts reuse the verified archived model judgments, with zero new generation or grading. Model assessments do not adjudicate the authors’ gold labels. Retain the frozen endpoint.

[Machine-readable totals](OPEN_HISTORY_RP.json) · [Blinded endpoint review](ASTRA_PAIRED_DEPLOYMENTS.json) · [Replay implementation](astra_paired_deployments.py) (use --policy-replay with the restored development packet).
