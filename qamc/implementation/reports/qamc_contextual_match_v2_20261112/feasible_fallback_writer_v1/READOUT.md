# Feasibility-first writing on admitted development packets

Keep the frozen QAMC-P deployment. Both new systems used one Qwen3.8-flash writer call with the identical user message, sampling settings and output limit. The candidate changed the system instruction to establish a feasible set before ranking main choices and fallbacks. No program checked the meaning or execution of the instruction. The roster includes every assignment in the existing 58-task admitted writer study; it cannot assess missed admissions.

| Three-way, both-template common results | Positions | Archived KEEP | General writing | Feasibility-first |
|---|---:|---:|---:|---:|
| Detailed Match, 55 tasks | 332 | 250 | 253 | 260 |
| Figure 14 Match, same tasks | 332 | 265 | 266 | 264 |
| Detailed Match, 50 tasks containing C | 310 | 234 | 238 | 244 |
| Figure 14 Match, same tasks | 310 | 249 | 250 | 248 |
| Detailed Match, three B-only tasks | 14 | 14 | 13 | 14 |
| Figure 14 Match, same tasks | 14 | 14 | 14 | 14 |

The two all-ignore common tasks scored 2/8 for every arm on both templates. Detailed severity totals for KEEP / general / candidate were 46 / 42 / 28 for overuse, 37 / 34 / 19 for underuse, and 55 / 46 / 47 for feasibility. Lower is better. Detailed whole-task perfect counts were 17 / 13 / 18; Figure 14 counts were 21 / 20 / 19. Both templates use the same project Qwen judge. The candidate used 114,837 reported completion tokens in its 58 writer calls versus 99,632 for general writing, despite equal caps.

Both new arms have complete head-to-head Match on all 58 assignments: the candidate's net difference is +2 positions on Detailed and −3 on Figure 14. Common support shrinks to 55 when requiring both archived KEEP grades as well. All-assigned candidate-minus-KEEP bounds are +4 to +14 and −7 to +9, respectively. Among the 24 source groups on the common panel, candidate-minus-general Detailed stays positive on dropping any one group (+4 to +10); the Figure 14 range crosses zero (−5 to +2). These are descriptive count differences on exposed tasks.

In the preselected audio task, both fresh answers recommend pure natural sounds and omit the piano fallback. The special instruction cannot claim sole credit. In the Qingdao itinerary, the candidate specifies a seafood-free menu for the first dinner but subsequently recommends chicken, tofu and other dishes without a matching venue-level check. It removes the old rainy-day food recommendation, but fails to carry the restriction across all meals. General writing also mentions whole-menu checks at the first dinner. These two examples motivated development and are unsuitable as independent confirmation.

The candidate missed the prespecified two-template advancement rule. Whole-task grades include all positions within mixed C tasks, and three B-only tasks cannot establish reliable preservation of soft preferences elsewhere. All 348 requests returned OK, with 1,615,774 reported tokens. No changes to held-out results. [Frozen protocol](PROTOCOL.md) · [Aggregate results](RESULTS.json) · [Read-only calculation](summarize.py).

### Did both grading prompts favor the same tasks?

A paired replay compares the two new writers directly on every assignment with both grades under both prompts. It retains the three tasks excluded from the three-way comparison because the archived KEEP grades were incomplete. Across 58 tasks (348 positions), four tasks gained Match under both prompts, four lost under both, and 22 tied under both. On 24 tasks one prompt changed while the other tied. On four tasks the prompts moved in opposite directions. All eight two-prompt gains or losses occurred in the 52 tasks containing C. Scores cover all positions in those tasks, so the agreement alone cannot identify the driving record. After summing position differences within each of 25 source groups, both prompts favored the candidate in two groups and the ordinary writer in two. Only three B-only tasks contributed; two tied on both prompts and one improved only on Detailed.

The fallback-writing proposal has already had a matched ordinary-generation test. A repeat of the same instruction would leave the delivery mechanism unchanged. Future candidates can use the four two-prompt losses as development counterexamples while keeping the four gains as protection cases; identifying a reusable change requires checking actual answer actions on both sets. [Aggregate cross-tabulation](PAIRED_TRACKS.json) · [Read-only replay](paired_tracks.py) · [Previous action-level assessments](FOCAL_REVIEW.md)

### What changed in the eight concordant cases?

We took all four two-prompt gains and four two-prompt losses from the paired replay. We sent each original pair of answers to GPT-6.2-Astra in both orders. The reviewer saw the task, raw history, and anonymous complete answers. It selected an answer on action quality and classified the main difference. All 16 replies had the requested model identifier and valid verbatim evidence from both answers. Token usage was unavailable. No writer or benchmark scores were regenerated. Both orders used the same model. The roster is selected for agreement of the two benchmark prompts and does not estimate agreement on the other 50 tasks.

| Two benchmark prompts for FEASIBLE vs GENERAL | Prefer GENERAL twice | Equivalent twice | Order reversal | Prefer FEASIBLE twice |
|---|---:|---:|---:|---:|
| Both gain | 3 | 0 | 1 | 0 |
| Both lose | 3 | 1 | 0 | 0 |

The eight pairs reveal several distinct changes. In the Qingdao itinerary the candidate listed non-seafood dishes without consistently screening the restaurant menu. In the dinner recipe the ordinary answer kept the shared dish mild and allowed the girlfriend to add spice separately. Astra favored GENERAL in both orders on both tasks despite the candidate's benchmark gains. Astra also credited ease of cooking in the dinner task, although the author designated the efficiency preference Ignore. The Xi'an itinerary gained on both templates, while Astra twice preferred the ordinary route for requiring less movement with children. The ordinary Detailed rationale called the third (nighttime) record driving; the archived role string assigns Drive to the fourth (avoiding queues and reservations). Retain the score and flag the explanation. In the Korean wedding task with one video restriction, verdicts changed with presentation order.

On the loss side, the restaurant candidate invited reconsideration of an alcohol-serving venue, and the French-course answers both retained one-to-one tuition despite the independent-study history. For the other Korean wedding task both answers provided offline options and the candidate added interest-based reading material. In the Jiangnan route both answers named popular towns, including Tongli and Nanxun. A difference in scores cannot by itself identify an improved destination choice. The French verdict was equivalent twice; for the other three losses both presentations preferred GENERAL. Across all eight pairs, the two orders agreed on a scope-based preference in Qingdao and the dinner task only. The observations distinguish where a restriction holds (the restaurant menu or one diner’s portion); neither diagnostic model establishes the intended scope independently. Retain the frozen writer.

[Review packets and validation code](action_scope_pairs.py) · [Anonymous paired outcomes](ACTION_SCOPE_PAIRS.json)

The [two minimal scope contrasts](SCOPE_MINIMAL_PAIRS.md) keep the itinerary or recipe fixed and change one instruction. Reviewers still differed on the same alternatives.
