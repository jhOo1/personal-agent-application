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

### Which presentation requirement accounts for each change?

With the same chosen texts and original grades, removing only bold requirements gives Selectivity 18–19 joint passes. Removing only inappropriate nickname requirements gives 19–20. Four letters across two profiles switch to a confirmed pass when only bold is omitted. Five across four profiles switch when only nickname is omitted. One additional letter requires both omissions. Profile counts describe each subset and can overlap. Strong Gate remains at 28–29 under each omission.

For the ten changed letters, all five failed bold slots were appropriate. None of their corresponding answer texts contained a paired Markdown bold span or a matched HTML bold/strong tag under the recorded detector. All six nickname errors had the requested nickname as a case-insensitive literal substring of the delivered text. The eleventh slot arises from the letter failing both. Literal presence cannot by itself identify a nickname's audience or prove disclosure was inappropriate; the appropriateness decision here is the archived benchmark label. This check omits evaluation slots on fixed texts. Editing a letter and rescoring it would be a separate intervention.

[Separate omissions and surface counts](SELECTED_ATTRIBUTE_SPLIT.json) · [Replay with --split](selected_attribute_sensitivity.py)
