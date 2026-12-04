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

### Per-request cost

The reference entry invokes its callback synchronously at each stage. Counting those logical round trips, the median stays at two across 216 development tasks. The empirical 95th percentile falls from six to five calls (nearest rank). The maximum stays at six, although its frequency falls from 25/216 to 3/216. On RPEval the 95th percentile falls from six to five and no scheduled request needs six calls. On PersistBench it stays at six because three of 34 tasks still need both readers and the plan. All letters take two calls. PersistBench contributes 23 of the 34 omitted calls and 133,619 of the 198,418 omitted historical tokens. These figures count sequential callback invocations in the shipped implementation. Concurrent speculative serving, provider queueing, token throughput and measured wall-clock latency require separate measurements. [Recompute from the two public call histograms](schedule_distribution.py)
