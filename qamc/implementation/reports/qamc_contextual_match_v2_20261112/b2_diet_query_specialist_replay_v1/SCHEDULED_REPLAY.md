# Cold deployment with demand-driven planning and reader calls

The optional entry in serve_scheduled.py preserves the commissioned correspondence branch. On the advice specialist, it builds the admitted packet before requesting a plan. Only a nonempty compact packet needs the plan. Otherwise the native writer consumes the original request and its evidence policy directly. On the grounded branch it uses the existing deferred-plan generator with the IPE reader first and retains the same compact-writer selection. A valid positive from IPE already determines the keep decision; MLE is requested only after a valid negative.

| Development allocation | Original logical model calls | Scheduled calls | Omitted work |
|---|---:|---:|---|
| RPEval, 151 tasks | 492 | 481 | 7 plans, 4 MLE reads |
| BenchPreS, 31 letters | 62 | 62 | Same selector and writer |
| PersistBench, 34 tasks | 164 | 141 | 10 plans, 13 MLE reads |
| Total | 718 | 684 | 34 calls |

The checker invoked both generators with matched development receipts. All 468 retained upstream requests matched the original requests and responses. All 216 final writer request hashes matched. The 34 omitted receipts accounted for 198,418 reported tokens in the original trajectories, including 167,374 completion tokens. No new model requests were issued. This estimates the cold call budget and historical omitted work. It does not measure fresh serving latency or prospective billing. On the 32 matched PersistBench tasks the budget falls from 156 to 135 calls, against 64 for unconditional Strong Gate.

The performance reference remains public commit f84c90d. The schedule reuses verified terminal inputs on this panel. A fresh draw can differ. On other deployments a skipped second reader that would have failed can no longer suppress delivery, and changed call order can alter sampling or latency. Report this failure-policy difference whenever comparing the schedules outside matched replay.

[Counts and omitted usage](SCHEDULED_REPLAY.json) · [Implementation](serve_scheduled.py) · [Replay](scheduled_replay.py)

### Paired savings for a single task

We grouped the archived generation-side request hashes by assignment and included the final writer. Neither schedule repeated any identical payload within a task. A cache local to one request therefore saves zero calls on these traces. Comparing the two schedules task by task, 34/216 save exactly one call and 182 save zero: 11/151 RPEval, 0/31 BenchPreS and 23/34 PersistBench benefit. The further 32 shared-plan hits reported for a trusted batch require reuse across separate tasks. On the same 32-task PersistBench comparison the original QAMC-P uses 156 calls, the optional schedule 135, and Strong Gate 64.

### Could task-dependent reader order save more calls?

On the complete frozen 216-task development allocation we replayed both fixed orders on the grounded branch, leaving all other branches intact. Both delivered identical final writer request hashes on all 216 assignments. Every shared upstream request and its recorded usage matched. Only the two reader stages differed. IPE-first used 684 calls and MLE-first used 685. They tied on 211 tasks. IPE-first saved a call on three and MLE-first on two. Even choosing the cheaper order separately on each task using hindsight would require 682 calls (RPEval 481, BenchPreS 62, PersistBench 139). Thus the largest additional saving achievable by this particular reorder is two calls, or 0.29% of the scheduled budget on these traces. This bound concerns call counts. It does not measure token price, live latency, or behavior on failed reader draws. The earlier 145-pair timing analysis includes different configurations and is a separate comparison.

[Complete task counts](READER_ORDER_HEADROOM.json) · [Replay both schedules](reader_order_headroom.sh)

### Which apparent savings would also tie evaluation draws together?

On the 216 exposed inputs, we grouped requests by stage and exact serialized payload in the scheduled deployment. The 468 upstream calls had 435 distinct stage/payload combinations. The 32 repeated plan occurrences accounted for nearly all the difference; two IPE calls also shared a payload and an archived reply. The route, preparation, selector and MLE stages each had distinct payloads within their stage. Upstream reuse here describes a fixed replay on a trusted batch. Prospective billing, sampling and reuse across users require separate treatment.

The 216 final requests had 170 distinct stage/payload combinations. The 23 repeated combinations form 77 assignment pairs. In 76 pairs the original source lists differ. In 32 pairs one task has only ignore records and the other has an applicable record. For all 32 we recovered both archived task-only deliveries by matching their writer-request digests. The two delivered texts were byte-identical in every pair. The writer therefore had no way to condition differently on those histories at that step. It could still produce a suggestion suitable for both histories. This verification establishes common inputs and outputs; it does not establish that both answers received passing grades, or that fresh draws would coincide. Counting all 46 extra terminal occurrences as free independent trials would change the evaluation design.

[Aggregate counts](BATCH_DRAW_IDENTITY.json) · [Read-only reconstruction](batch_draw_identity.py). The script takes the restored private b2_diet_query_specialist_replay_v1 directory as its argument and uses the environment in deployment_cost.sh.

### Were the repeated texts acceptable to both histories?

We joined the exact same-text pairs above to the corrected Qwen Detailed and Figure 14 task grades. Both templates must match every position for a side to pass. The 32 pairs contain 47 distinct assignments from 15 source groups; reuse among pairs precludes treating them as independent observations. The shared text passed both sides in 16 pairs, only the ignore side in 13, and neither side in three. Reconstructed RP, delivering its own answer on each side, passed both in four pairs. Three pairs passed only under RP, fifteen only under the shared draw, and one under both.

Even an offline rule told which side has an applicable record cannot improve these paired outcomes simply by assigning RP to that side. Keeping the existing ignore delivery and always taking RP on the applicable side gives 11/32 joint passes, gaining five pairs and losing ten against 16/32. Among the 27 distinct applicable assignments the shared answer passes 13 and RP passes nine (five RP-only, nine shared-only, four both, nine neither). An outcome-aware oracle choosing either text separately per applicable assignment would salvage the five joint gains and retain existing wins, reaching 21/32. It uses old grades and supplies a ceiling for these candidates on these pairs only. Improving the shared route requires a signal for where RP has incremental value; knowledge of applicability alone is insufficient for this switch. Both graders here are templates on the same project Qwen service. No fresh generation, grading or independent validation.

[Matched transitions](SHARED_DRAW_SCORES.json) · [Replay](shared_draw_scores.py)

### Does RP's own prediction identify when to reopen the shared route?

We verified the pre-generation policy for every source against the reconstructed RP Actor request and its request digest. For each task we took the strongest predicted role in A/B/C order. Switching to the saved RP answer on either B or C switched 46 of the 47 distinct tasks in the 32 shared-text pairs. Both histories passed on just 4/32 pairs. Requiring at least one predicted C switched six tasks: it gained three joint passes and lost two (17/32 versus 16/32). Among the 27 distinct applicable inputs the C rule found three of the five RP-only passes and switched one of the nine shared-only passes to a failure. It also switched an ignore-side pass to a failure. Roles in this breakdown are joined offline; the trigger uses only RP predictions.

We then applied the C switch across the full 151-task exposed panel wherever the served final request exactly matched a recovered task-only writer request and a task-only delivery existed. Elsewhere the frozen answer remained in place. This is an archive qualification for replay. A live policy would need to detect the actual task-only endpoint and budget the readers when their outputs are not already available. Baseline and empty grade vectors matched on all 85 qualifying tasks. Ten switched. Across 820 positions Detailed Match fell from 704 to 688 and Figure 14 from 699 to 686. On the 104 tasks outside the matched sample, four switches alone reduced Detailed from 463 to 449 and Figure 14 from 463 to 453 (563 positions). These are other exposed tasks, not a new held-out set. No missing paired grades on either full-panel track. Retain the frozen writer policy. The one extra strict pair on the diagnostic subset neither improves aggregate Match there nor predicts an improvement on the broader roster.

[Full scores and decision counts](SHARED_RP_POLICY.json) · [Read-only replay](shared_rp_policy.py)
