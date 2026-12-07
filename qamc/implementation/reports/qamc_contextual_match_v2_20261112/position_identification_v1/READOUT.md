# Which preference positions can account for the development gain?

The 150-task five-way comparison contains 655 ignore (A), 68 supporting (B) and 95 driving (C) positions. The equal-call 12-task comparison contains 45 A, seven B and 18 C positions. Every task in the latter set contains C, yet nearly two thirds of its positions are A.

Each project grader reports the total matches for a task. If the task has n positions, k of the label of interest and m matches, the possible number of matches for that label is between max(0, m−n+k) and min(k, m). We subtract opposite endpoints for the two methods within each task and sum. These are arithmetic bounds conditional on the recorded totals, not confidence intervals. They use no interpretation of graders’ free-text reasons. Intervals for different labels need not attain their endpoints simultaneously.

| Contrast (frozen QAMC minus comparator) | Group | Detailed possible difference | Figure 14 possible difference |
|---|---|---:|---:|
| Three-draft six-call selector | A, 45 positions | −2 to +21 | −5 to +17 |
| Same | B, 7 | −2 to +6 | −3 to +5 |
| Same | C, 18 | −7 to +14 | −7 to +14 |
| Same | B and C jointly, 25 | −7 to +16 | −8 to +14 |
| Reconstructed RP, broad panel | A, 655 | +71 to +249 | +64 to +237 |
| Same | B and C jointly, 163 | −71 to +107 | −65 to +108 |

The broad comparison guarantees an ignore-position gain over reconstructed RP under each template. The six-call comparison establishes a total advantage on mixed tasks but permits either sign on driving positions. A position-specific behavioral review of fixed answers could resolve some of the ambiguity. It would constitute a new outcome distinct from the original total score.

The [complete intervals](RESULTS.json) include every external comparator. Run `bash run.sh /absolute/path/to/qamc-contrastive` with the restored development receipts to reproduce them. Zero model calls. The [five-system comparator](../integrated_external_league_v1/league.py) supplies the matched rows, and the [six-call comparison](../frozen_advice_best_of_three_v1/READOUT.md) supplies the frozen selections.
