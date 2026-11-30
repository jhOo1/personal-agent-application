# First-round generation receipts and scoring continuation

All 90 registered Actor requests settled across 15 open-history training tasks and six instructions. **83 delivered, five terminated with a length reason, and two deliveries are unknown.** The two stream errors occurred in the reflective construction variant. Both received HTTP 200, ended after about 603 seconds with an in-band error, did not receive the stream end marker, and have no usage report. None of the 90 requests was resent.

| Actor compared on these 15 tasks | Registered outputs | Successful outputs | Successful-call median reported total Token | Successful-call median elapsed seconds |
|---|---:|---:|---:|---:|
| Archived Figure 17 | 15 | 15 | 1,945 | 15.27 |
| Archived Common | 15 | 15 | 2,351 | 15.20 |
| Six new strategies | 90 | 83 | 4,628 | 51.64 |

All 15 archived results in each comparison bind to a physical Actor receipt. The executions are from different deployment times. The registered setup fixes the alias, sampling and output cap. Actual resource usage varies across instructions and requests, so the resource difference cannot be assigned entirely to the prompt. The new Actors report 535,278 Token across 88 known requests, with two unknown usages.

All five length returns had a requested cap of 4,096. The service reported more total completion tokens and, after subtraction of its numeric reasoning counter, the same value of 4,098 on each of the five. These numbers do not provide a verified visible-token count. They corroborate treating the terminal finish reason as a known length failure. Keep these answers unavailable for semantic grading. A service call can complete its transport and still have no usable full answer.

Both scoring manifests exist for the exact 83 delivered answers. When the second stream error tripped the Actor/scoring circuit, neither scoring stage had issued any request. The behavior observation runs from the same saved answers in a separate namespace. Once the active process finishes and the existing one-minute cooldown elapses, the recovery command reopens dispatch once for this pause, with the 90 Actor receipts and both original score manifests verified. The original runner then reuses the Actor and existing behavior receipts and sends only unissued work. Keep the circuit's pre-recovery evidence and both failed Actor receipts. A second interruption requires inspection of the current ledger. This report contains no benchmark or behavior scores.

[Aggregated receipts](OPTIMIZER_ACTOR_USAGE.json) · [Offline replay](actor_usage.py) · [Scoring-only recovery checks](resume_evolution_grades.py) · [Frozen protocol](EVOLUTION_PROTOCOL.md)
