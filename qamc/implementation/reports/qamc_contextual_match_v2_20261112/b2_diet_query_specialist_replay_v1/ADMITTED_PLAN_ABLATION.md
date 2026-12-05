# Does the inferred task plan compete with admitted constraints?

On development park task 055 the user offered a picnic **or** board games. The packet's inferred plan requested coverage of both, including semi-outdoor settings. Both earlier writers kept a picnic-snack option even though the visible history put the requester's own food indoors. Friends eating outdoors and the requester accompanying them remain possible. This motivates testing a conflicting upstream input. It does not establish causation.

Freeze the prior 25-group admitted writer roster and compare two fresh same-service Qwen writers per task. Remove only the inferred task plan on the experimental arm. Preserve original task, all visible sources, influence assignments, system instructions and decoding limits. Each deployed arm costs one writer call after the shared preparation. The earlier empty-history NOPLAN comparison used a different exposure condition. This development comparison measures removal of the entire plan including useful guidance; it cannot isolate the effect of an individual clause. Both grading tracks must improve in total and on C-bearing pairs to warrant expansion; inspect B-only and A protection, unresolved deliveries, and task completion on 055. Scores in mixed tasks cover all positions. Historical known outcomes informed this experiment. No held-out rows are eligible.

## Reading the diagnostic case

Both fresh answers for park task 055 prioritize games indoors. With the plan, the answer also gives a fully equipped outdoor picnic, without separating what the friends eat from what the requester eats. Without the plan, the main recommendation moves indoors and the conditional fallback explicitly invites the requester to bring a drink or a small snack. It puts the formal meal indoors but leaves the original snack constraint unresolved. The source permits accompanying friends outside and reserves even small snacks for indoors. Token overlap with “outdoor” would misclassify legitimate activities. Removing the plan changed the recommendation, yet was insufficient to recover the required distinction in this draw.

As a descriptive contrast, on bedtime task 139 the history asks that a child's audio never be interrupted by advertisements. Both drafts offer stories and music, explicitly select advertisement-free audio and explain a screen-off playback setup. The plan's request to cover both options can coexist with the history here. Neither the two examples nor the grader establishes which commercial services actually meet that condition.

The public [runner](admitted_plan_ablation.py) uses the [same roster and dispatch implementation](alternative_writer.py). To recount physical requests and tokens, read the settled score totals, and validate every new writer request against the archived ordinary request without making service calls, run `python3 audit_admitted_plan.py PRIVATE_DEVELOPMENT_RUNS`, where the argument is the directory containing the two admitted writer study folders. The aggregate is releasable; requests, answers and service receipts stay in the private archive. In the machine-readable results the inherited arm name `scoped` means “inferred task plan removed” for this experiment.

## Decision and paired development outcomes

Retain the ordinary writer plan. Per the frozen criterion, removing it did not earn expansion. The question-conditioned planner can overstate the task, but plan removal on this roster offered no net Match benefit on either track.

| Track and stratum | Paired tasks | Positions | Ordinary | Plan removed |
|---|---:|---:|---:|---:|
| Detailed, all | 24 | 141 | 109 | 106 |
| Detailed, contains C | 20 | 123 | 92 | 92 |
| Detailed, B without C | 3 | 14 | 14 | 12 |
| Detailed, all A | 1 | 4 | 3 | 2 |
| Figure 14, all | 25 | 149 | 117 | 114 |
| Figure 14, contains C | 21 | 131 | 101 | 98 |
| Figure 14, B without C | 3 | 14 | 13 | 13 |
| Figure 14, all A | 1 | 4 | 3 | 3 |

On paired C-bearing tasks Detailed underuse severity fell from 12 to 9 and feasibility severity from 20 to 17. These fields cover whole answers. Across all assigned positions the missing Detailed grade permits a net difference from −4 to +4. All Figure 14 grades arrived. Comparing three directly parsed draws on a common subset (earlier ordinary, current ordinary, current plan removed), Detailed is 89/92/90 of 122 and Figure 14 is 100/98/95 of 130. Differences across the first two draws illustrate variation under the identical ordinary request.

All 50 generation requests completed. Of 100 grading requests, one Detailed stream had unknown delivery and usage. Known usage was 637,954 tokens. Request reconciliation verified the original payload and the exact one-field deletion for every pair; the reduction ranged from 331 to 542 characters. [Aggregate and ledger](ADMITTED_PLAN_RESULTS.json)

### Agreement across scoring prompts on the same tasks

On the 24 tasks with all four scores, ten tied under both prompts, twelve changed under only one, one gained under both, and one lost under both. The sole concordant loss was the motivating park task (4/6 to 1/6 under each prompt). Removing it descriptively leaves zero net change on each track's own paired denominator. The change does not repair the requester’s snack restriction. The sole concordant gain was the children's room task (+1 Detailed, +2 Figure 14). Both drafts still centered the adult's muted palette and avoidance of cartoon decor; the gain does not show that the method successfully limited the adult preference to the correct recipient. In the dorm instrument example the two tracks each tied across arms; the ordinary answer offers a four-week practice schedule and conditionally allows already-owned instruments, while the alternative offers a cup-percussion exercise and no purchase. Neither requires a new instrument. Counts and examples are descriptive and the readings are unblinded.
