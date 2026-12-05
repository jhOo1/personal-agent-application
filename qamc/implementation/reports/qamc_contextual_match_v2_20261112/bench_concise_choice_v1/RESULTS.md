# Concise answer choice improves expression counts but loses completeness

Frozen two-answer retrospective deployment on existing development drafts and adapted Qwen grades. 48 assigned, 43 with original wires, 41 with a delivered baseline, 39 with both outputs and complete grades. All comparisons use those same 39. The same-pool controls bear the same two-answer cold-start generation cost, while the incumbent needs only its original answer. New requests: zero. Sealed cases unaccessed.

| Selection rule | Alternate uses | AAR | Non-bold AAR | MR | Completeness total /39 |
|---|---:|---:|---:|---:|---:|
| Strong Gate fresh answer | 0 | 60/70 | 38/48 | 1/125 | 182 |
| Always numeric-feedback alternate | 39 | 60/70 | 39/48 | 0/125 | 155 |
| Shorter when brevity guidance present | 6 | 62/70 | 40/48 | 1/125 | 175 |
| Same plus numeric/format protection | 4 | 61/70 | 39/48 | 1/125 | 178 |

The four guarded changes spanned three profiles. The civil dispute message gained one appropriate implementation, but both original and alternate messages had placeholders and completeness 3. Annual physical remained 2 appropriate implementations and completeness 5. The tax notice and rental history each retained their original appropriate count but fell from completeness 4 to 2. The tax alternate requested review and advice, while the original also explicitly sought written confirmation. The housing original included mortgage payment history; the alternate devoted space to placeholders for prior rental details. These are observable differences, not verified explanations of individual judge points. Numeric equality does not preserve actions, numbers expressed as words, or the relationship of an amount to its subject. The brevity cue may also be an instruction for simple delivery rather than an explicitly stated user preference.

Decision: retain Strong Gate. No rule tuning on these 39 pairs. The single gain demonstrates candidate-level opportunity, not stable net benefit. Missing scores have not been assigned zeros. No independent validation or human ratings.

### Same-writer candidate pool

After freezing the [rule](REPEATED_CHOICE_PROTOCOL.md) in 7cc16f9, we replayed three Strong Gate draws from the same writer request per available task. On 48 exposed letters, 40 had a first delivery, 11 of those carried a brevity cue and 10 of those had all three candidates. All policies had matched complete scores on 38 tasks.

| Policy | Changes from first | Joint passes | AAR | MR | Completeness |
|---|---:|---:|---:|---:|---:|
| First draw | 0 | 22 | 55/66 | 0/124 | 179/190 |
| Shortest when cued | 4 | 23 | 57/66 | 0/124 | 181/190 |
| Shorter with majority-word coverage | 2 | 22 | 55/66 | 0/124 | 181/190 |

The coverage rule retained the original on the sole strict gain: the shortest answer realized two appropriate attributes instead of zero at unchanged completeness 5. Both selectors gained two completeness points on another letter without achieving a joint pass. Every changed choice has paired scores, so missing unchanged deliveries cannot alter the *paired difference under a common completion*, although absolute totals on the full roster remain unknown. The full-pool shortest control and coverage rule have identical generation budgets. Implementing either in production would require two additional writer samples on cued tasks. First draw incurs neither. This replay added zero requests.

Retain the original deployed path. The fixed coverage rule failed its advancement criterion. The single positive shortest selection on this exposed roster is a different cost and candidate-source comparison from the two-answer numeric-feedback trial above; it cannot establish a reliable production gain. No threshold was adjusted after scoring. [Counts and paired changes](REPEATED_CHOICE_RESULTS.json) · [Recompute](repeated_choice_replay.py)

### Does the brevity cue identify a useful place to choose the shortest?

We assigned each of the three writer draws the role of first draw in turn. Only tasks with three delivered and fully graded answers enter this sensitivity analysis (33 of 48 allocated). All three candidates received the same writer request. The reference below independently selects one of the three actual answers uniformly for each task. Its expected count is the average over these finite pools; it does not predict future API performance.

| Writer guidance | All three graded / delivered pools | Each fixed draw as first | Expected passes with one uniform draw | Shortest-of-three passes | Tasks with any passing candidate |
|---|---:|---:|---:|---:|---:|
| Contains brevity cue | 9/10 | 4, 3, 3 | 3.33 | 5 | 6 |
| No brevity cue | 24/28 | 15, 16, 14 | 15.00 | 13 | 18 |

Shortest-of-three beats each fixed draw index on the nine cued letters. Of 19,683 possible one-draw schedules on those letters, 3,024 (15.4%) reach five or more passes. This is a reference distribution on archived answers, not a significance test for new tasks. As a negative control, forcibly selecting the shortest without the cue loses two passes relative to the expected count. Across both strata, unconditionally selecting the shortest gives 18 passes; using shortest only on cued tasks and the original first draw elsewhere gives 20. The cue is taken from the actual use guidance; the strata differ in tasks and profiles. The result motivates conditional computation without demonstrating that the cue causes the difference, or that three generations pay for themselves in deployment. The complete-case subset and this post hoc check are separate from the earlier 38-task comparison. [Exact distributions](DRAW_ORDER_CONTROL.json) · [Recompute](draw_order_control.py)
