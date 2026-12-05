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
