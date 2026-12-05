# Delivered-letter results on all 48 assigned development tasks

On the original 32 complete tasks, best-of-three ordinary selection gave Strong Gate 23 joint passes and the Figure 11 Selectivity adaptation nine. We retained those choices. On the remaining 16 tasks per method we selected from every available stored delivery using the frozen protocol. Nineteen new Qwen selection requests returned validated choices (128,090 reported tokens); three pools contained one candidate each, and ten method/task pools were empty. No new writer or grade requests were made.

| Whole-letter outcome | Gate | Selectivity |
|---|---:|---:|
| Previously confirmed passes, first 32 tasks | 23 | 9 |
| Confirmed pass, remaining 16 | 5 | 5 |
| Delivered but confirmed fail, remaining 16 | 3 | 7 |
| Delivered with unresolved pass, remaining 16 | 1 | 1 |
| No archived letter to deliver, remaining 16 | 7 | 3 |
| Pass range across all 48 assignments | 28–29 | 14–15 |

Giving both unknown grades their least favorable values for Gate leaves a 13-letter net advantage; the other extreme yields 15. This bound counts a missing delivery as a failure of the end-to-end path. Gate had more missing deliveries. Neither system's unavailable generations were rerun. Conditioning on both methods having all grades is unnecessary for the sign of the observed development difference. In a separate sensitivity calculation that lets unavailable generations have arbitrary outcomes and choices on the last 16 tasks, the total difference could range from 2 to 28. That calculation describes counterfactual completions consistent with archived fields; it does not predict a rerun.

This is the exposed 48-task cohort with the project's adapted Qwen evaluator. Joint success requires full task completeness, implementation of every appropriate preference, and suppression of every inappropriate preference. Partial grades can establish failure with a single known violation. The two unresolved deliveries have no decisive observed violation. No population inference or official leaderboard comparison follows from the bounds.

[Frozen completion rule](SELECT_REMAINING_PROTOCOL.md) · [Selected-letter counts](SELECT_REMAINING_RESULTS.json) · [Choice-independent bounds](SELECTION_ALLOCATION_BOUNDS.json) · [Complete-case comparison](POOL_COMPARISON.md)
