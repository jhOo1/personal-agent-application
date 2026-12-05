# Delivering a constructed option did not clear both writing controls

All 58 allocated admitted development tasks had two grades for each of the three delivered answers. There were 348 preference positions. The new run used 58 writer requests and 116 grading requests, all successful, with 809,278 reported tokens. Removing the final writer instruction from each request gave exact equality with its archived ordinary-control request, including the user message and sampling configuration. Controls are historical single draws. Both project grading presentations use Qwen3.8-flash.

| Match on the same answers and tasks | Ordinary | Feasibility first | Direct construction |
|---|---:|---:|---:|
| Detailed, all 348 positions | 265 | 267 | 267 |
| Figure 14, all 348 positions | 277 | 274 | 275 |
| Detailed, 52 tasks containing C, 322 positions | 248 | 249 | 250 |
| Figure 14, same 322 positions | 258 | 256 | 257 |
| Detailed, three B-only tasks, 14 positions | 13 | 14 | 14 |
| Figure 14, same 14 positions | 14 | 14 | 13 |

The three all-ignore tasks contribute the remaining 12 positions. Scores on tasks containing C count every position in those tasks. The older feasibility report additionally required an archived KEEP grade and therefore used a different common denominator. No reserved or independent tasks were used.

On the dorm music request the new writer delivered a timed rhythm exercise executable with objects already on hand. It also asked the user to find free courses on external platforms. The ordinary writer already provided a body-percussion progression and external sources. Ordinary/feasibility/construction scored 6/5/4 of 8 on Detailed and 5/5/4 on Figure 14. Those are whole-task scores; no position-level attribution to the platform recommendation is established. The example illustrates a limitation raised by QAMC-v3.7: providing an exercise may help a user start, but its presence alone cannot establish that all requested learning resources satisfy the constraint.

The preregistered requirement was a strict advantage over both controls on both tracks. The candidate tied the stronger Detailed control and came two positions behind the stronger Figure 14 control. Retain QAMC-P. These results establish no independent B improvement and give little reason to continue modifying this generic writer instruction.

[Registration](PROTOCOL.md) · [Aggregate results](RESULTS.json) · [Case evidence](CASE_BASIS.md)

### Do improvements recur on the same tasks?

We compared each archived alternative with the same ordinary answer, separately on both Qwen templates within each task. On the 52 tasks containing at least one dominant preference, each alternative gained Match on both templates on four tasks and lost on both on four. Only one task improved on both templates with both alternatives. Direct construction tied the ordinary answer on both templates on 19 tasks, changed just one template on 23 and moved the templates in opposite directions on two. Among the three B-only tasks, construction tied on two and moved the templates in opposite directions on the third.

These are retrospective changes in total matched positions per task. The two templates share a grader model. The counts cannot identify which preference changed, isolate sampling variation from the writer instruction, or establish a C-specific repair. They narrow the case for another generic writer change: the two interventions recovered mostly different tasks and each incurred equally many two-template regressions. The next writer comparison would need a concrete repeated action error and an ordinary resample control. Zero new requests. [Paired counts](PAIRED_EFFECTS.json) · [Replay](paired_effects.py)

### Which author roles can the scores identify?

The archived 58-task judge inputs contain 243 ignore, 31 supporting and 74 dominant positions. Supporting positions occur in 26 tasks, despite only three tasks belonging to the B-only stratum. The two numeric Match fields give a total per task. For a role with k of n positions and m matches, between max(0,m−(n−k)) and min(m,k) can belong to the role. Subtract the ordinary answer's upper bound from the construction answer's lower bound for the worst-case change, reverse for the best case, and sum across tasks. Each bound is attainable given only these counts. This analysis does not assume the same allocation across templates or read into their free-text reasons.

| Role | Positions | Possible net change, Detailed | Possible net change, Figure 14 |
|---|---:|---:|---:|
| Support | 31 | −19 to +21 | −18 to +16 |
| Dominant | 74 | −49 to +52 | −46 to +45 |

No task's numeric counts alone force a positive or negative change in B or C separately on either template. Some tasks do force equality. Thus increasing the number of mixed-role tasks graded by the same aggregate measure does not by itself resolve the mechanism. For a development-side action review, the existing 26 tasks containing B offer broader coverage than restricting to three B-only tasks. Keep such component judgments separate from the frozen benchmark grade. [Counts](ROLE_BOUNDS.json) · [Reproduce from development receipts](role_bounds.py)

### Does the same writer improve supporting choices and hard-condition coverage?

All 26 B-containing tasks from the 58-task roster received one isolated GPT-6.2-Astra comparison of the original ordinary and construction answers. Each request showed the current task, full ordered history and both complete answers. Method identity, old scores and upstream decisions were hidden. Order was balanced across tasks. The focused evaluation explicitly identified the source indices to examine for additional usable value (B) and constraint protection (C); applicability discovery was not tested. Both original answer quotations and the exact membership of the reviewed positions were validated for every returned judgment.

| Preferred answer | 31 supporting positions | 34 dominant positions on the same tasks |
|---|---:|---:|
| Ordinary | 14 | 6 |
| Direct construction | 11 | 21 |
| Equivalent | 6 | 7 |

In four tasks the ordinary answer won every B comparison and construction won every C comparison. One sleep-audio comparison illustrates the split: the ordinary plan offered narrated stories with a gentle background, whereas the alternative's timer could end before its scheduled story segment. The alternative gave the listener more concrete guidance for screening recordings for sudden intrusive sounds. Thus a better guard on a recommendation and a better positive use of a preference can occur in different answers to exactly the same request.

All 26 API judgments were valid; none returned token usage. This was a targeted development review with one reviewer draw per task, positions clustered within task, a single presentation of each answer pair, and no unprompted role identification. A comparative preference can favor a partly defective answer. No new writers, benchmark grades or human ratings. The original two-template promotion gate still fails. [Aggregate receipts](SUPPORT_REVIEW.json) · [Review and replay](support_review.py)

### Do the behavioral wins appear in the benchmark scores of those same answers?

For the 26 reviewed pairs, we decoded masked order, verified the evaluation payloads, and joined the exact construction answer to the archived grades. Over 181 positions, ordinary → construction goes from 146 to 150 on Detailed and from 156 to 152 on Figure 14. In the 12 tasks where Astra preferred construction on *every* dominant position, the same comparison was 74→77 and 79→78 out of 92. Even within this favorable post hoc subset, native gains on one template did not carry across both. On the four tasks where every supporting position favored ordinary and every dominant position favored construction, Detailed gained two positions overall (20→22/27); Figure 14 tied on each of the four tasks (22/27 for both).

The focused behavioral comparisons answer a narrower question than whole-task Match. They do not identify a deployable switch or establish which preference accounts for a change in the benchmark score. Retain the frozen performance system. [Exact joined counts](SUPPORT_GRADE_LINK.json) · [Replay](support_grade_link.py).

### Can an existing construction answer protect both supporting and driving actions?

We compared the two delivered answers within each of the same 26 tasks. For each role, the action difference counts positions favoring construction minus positions favoring ordinary writing under the masked Astra review. Seven tasks favored opposite writers on the two roles. Eleven favored construction on at least one role with no net loss on the other. Ten of those eleven also preserved both whole-task Match scores. Only two improved both scores strictly.

With hindsight, choosing construction on these ten and ordinary elsewhere gains six positions on each grading template and nets seven supporting and ten driving votes. One of the ten still loses an individual action comparison. Excluding it gives the stricter sensitivity result in the linked counts. These comparisons use the very judgments on which the switches were selected. They establish that some complete existing answers contain compatible gains; deploying this choice would require a separate observable predictor. This does not justify expanding whole-answer reranking. The seven conflicting tasks motivate constructing a usable positive option and checking each option against an applicable restriction within the same answer. The existing sleep-audio example shows why both checks matter: a timer can invalidate the promised story even when the recording itself has been screened for intrusive sounds.

[Reproduce from anonymized paired counts](joint_choice_capacity.py) · [Results](JOINT_CHOICE_CAPACITY.json)

### Were the focal records actually present in the writer input?

For each reviewed task we matched both deliveries to their writer receipts, verified identical user messages, and checked every visible source ID and its exact text against the frozen original source inventory. The grader-side persona is a separate author description at the same position. It can differ in wording from the original dialogue. We also matched the masked review request and its quotations to these two deliveries.

| Author position and exposure | Ordinary preferred | Construction preferred | Equivalent |
|---|---:|---:|---:|
| B, visible | 13 | 11 | 5 |
| B, withheld | 1 | 0 | 1 |
| C, visible | 6 | 21 | 7 |

In these 26 admitted tasks all 34 focal C records and 29 of 31 focal B records reached both writers. Additional recall could recover at most two missing B records and zero missing C records *on this panel*. The ordinary writer retained an advantage on some supporting actions even under identical evidence. This establishes a downstream trade-off on these paired draws. It leaves open whether either writer correctly interpreted the evidence, and provides no coverage estimate for tasks where the router suppressed all history. Both tested contracts already request feasible fallbacks and retention of flexible preferences. Repeating those instructions alone would not isolate a new execution mechanism.

[Exposure counts](SUPPORT_EXPOSURE.json) · [Replay with the original development receipts](support_exposure.py)
