# Can better selection recover the driving-history failures?

This is a retrospective capacity check on 24 exposed development families. Each contains the same request under two histories. Two answers had already been generated from the driving-side task with a fixed writer, one with its approved packet (KEEP) and one with the empty packet (EMPTY). GPT-6.2-Astra judged each fixed answer under each history. Of 96 cells, 93 had usable judgments. A family succeeds only if both histories receive a passing answer.

| Available decision | Families successful out of 24 |
|---|---:|
| Always deliver the existing KEEP text | 7–8 |
| Choose the better single text for both histories with hindsight | 9–11 |
| Allow a separate choice of text for each history with hindsight | 13–14 |

Direct enumeration gives a gain of 2–3 families for choosing one shared text over constant KEEP. Another 3–4 families require different texts within this pair of candidates. Even with both verdicts available before each choice, 10–11 families cannot be solved by these two texts. Ranges enumerate every binary completion of the three missing verdicts. Contrasts use the same completion on both sides.

This isolates a limitation of selecting already delivered answers. It does not cap a router that can generate a new text from the other history. It also does not identify the affected source, verify an individual C constraint, or establish that all failures are writer errors. The roster was selected from admitted driving histories. As a development priority, examine whether the two answers share a concrete, correctable action error before expanding reranking. These are model judgments, one draw per cell, with no new calls.

[Scorer](astra_crossed_drive.py) · [Counts](ASTRA_CROSSED_DRIVE.json)

## Where both suggestions failed

Rejoining the checked judge receipts to the original writer requests locates ten confirmed families with both texts rejected under the driving history. Three of those also had both rejected under the ignore history. No additional family had a confirmed ignore-side double failure alone. Missing verdicts remain unknown. Nine of the ten driving-side KEEP requests contained at least one visible record predicted as dominant, and eight grounded such a record. These counts alone do not show that the particular failed constraint was present.

Inspection of three development requests links the particular source to the action. In the bedtime audio case, the upstream estimate marked the pure-natural-sound record dominant and the piano preference supporting. The writer correctly proposed rain and leaves, then offered instrumental piano as a fallback. In the Qingdao case, the writer had the family's menu-wide seafood restriction. It checked the menu at dinner but offered noodle or barbecue dishes on its rainy-day branch without a restaurant-level check. In the alcohol-free outing the writer expressly proposed checking menus and calling ahead. Astra asked for confirmation at each relevant stop. That case turns partly on whether a global instruction covers later stops; its verdict gives weaker evidence of an outright contradictory action than the piano recommendation. These examples come from reviewing known failures and do not estimate their prevalence.

Under the archived GPT-4.1 grading adaptation, none of the ten KEEP texts matched every author position under either template. Under Qwen, two of ten did on Detailed and three of nine on Figure 14. Both native templates cover all preferences in the task; a partial Match cannot locate the action cited by Astra. The actionable contrast is whether a writer can keep an explicit option-level restriction through fallback recommendations while allowing a generally liked option in tasks where it is compatible. A gate reopening cannot add exposure to the already present source in the two clearest cases. [Aggregate audit](ASTRA_DOUBLE_FAILURE.json) · [Receipt replay](astra_double_failure.py).

### Does an archived opponent supply a better action?

We recovered the original reconstructed RP answer for every driving-side input on the same 24-source development panel. Each answer reproduced the answer-bearing messages of both archived RPEval grading requests. We submitted the 24 answers for separate, method-masked GPT-6.2-Astra action judgments with the same prompt and original task and history used for KEEP and EMPTY. All 24 verdicts included a validated verbatim excerpt. Usage was unavailable for all 24; zero new actors were called. The original KEEP and EMPTY judgments are reused. This adds the RP answer only on the driving side.

RP passed on 15/24. On 23 mutually determinate RP–KEEP decisions, RP alone passed five, KEEP alone passed one, both passed ten and both failed seven. Of the ten inputs already known to fail with both KEEP and EMPTY, RP passed four. Three replace an actual activity or destination: a quieter Jiangnan route, a Zhangjiajie itinerary starting at the valley rather than relying on high transport, and an indoor board-game gathering near the park. The fourth makes a venue change explicit if the menu includes alcohol. The RP audio answer still offered piano and its Qingdao itinerary still allowed a separate vegetarian menu in a restaurant serving seafood. These are grounded observations about the existing recommendations, conditional on one model's review. They identify candidate actions to reproduce; they do not identify which RP stage produced them.

On the four action-review recoveries, archived Qwen Detailed favored RP on three tasks and KEEP on one (20 vs 17 of 26 positions). Figure 14 favored RP on two and KEEP on one (16 vs 15 of 20 positions; three jointly scoreable tasks). These are mixed-history task scores. Method selection using these results would be retrospective. The trials leave both generalization beyond the selected admitted development histories and preservation of ignore-side performance open. [Aggregate counts](ASTRA_RP_DRIVING.json) · [Replay and evaluation](astra_rp_driving.py).

### Do both systems' delivered actions pass on both actual histories?

We reconstructed the frozen deployed writer request for each of the 48 original inputs, then recovered the first delivered answer from the corresponding deployment path. All 24 driving-side QAMC-P texts differ from the KEEP intervention draw despite identical writer requests. A behavioral grade was reused only for the same task, history and answer. The 24 RP driving-side reviews were reused; the 24 QAMC-P driving deliveries and all 48 ignore-side deliveries required 72 new isolated GPT-6.2-Astra reviews. All yielded valid action quotations; token usage was unavailable. No new answer generation.

| Test on the same 24 development families | QAMC-P alone passed both | RP alone passed both | Both | Neither |
|---|---:|---:|---:|---:|
| Astra action usability | 3 | 11 | 4 | 6 |
| Perfect Match on both archived Qwen templates | 4 | 1 | 2 | 17 |

Under Astra, QAMC-P passed 12 driving and 15 ignore inputs, versus RP's 15 and 22. It passed both in 7 families versus 15 for RP. All four previous RP recoveries also passed on the actual ignore partner with its separately generated answer. The strict benchmark criterion favors QAMC-P, 6 families versus 3. A known non-perfect score settles a strict conjunction as failed even if another field is missing. Each system used its own frozen generation pipeline. This is development evidence conditional on an admitted driving history. The reviews omit author role labels and can reward a suitable suggestion even if their rationale credits an author-ignored preference. One model draw per new cell does not establish human agreement or isolate a router effect.

[Matched counts](ASTRA_PAIRED_DEPLOYMENTS.json) · [Receipt replay](astra_paired_deployments.py).

### Would sending all driving cases to the RP writer fix the deficit?

Each of the same 24 development families has two separately generated deliveries per system, one per history. The unit below is a family for which both deliveries passed the existing Astra action assessment. Using the driving/ignore designation to assign writers is a retrospective diagnostic. A live system would have to infer the appropriate action.

| Assignment of existing deliveries | Families passing both histories |
|---|---:|
| QAMC-P on both | 7/24 |
| RP on driving, QAMC-P on ignore | 8/24 |
| QAMC-P on driving, RP on ignore | 12/24 |
| RP on both | 15/24 |
| Best system per family after seeing grades | 18/24 |
| Best system separately per input after seeing grades | 19/24 |

Even knowing which side is driving while applying one fixed writer per role recovers little over QAMC-P in the proposed direction. Five families lack a passing driving delivery from either system. One of those five also lacks a passing ignore delivery. Among these fixed answers, selecting differently within each family adds only one family beyond the 18 attainable by choosing the better system for the entire family with hindsight. The 18 and 19 are capacity bounds for these draws. Neither is an estimate of attainable online performance.

The previously evaluated deployable switch (RP when the existing gate opens) passed both histories in 8/24 families. On the broader 150 paired development tasks its Detailed/Figure 14 counts were 663/657 versus QAMC-P's 705/698 of 816. Equal counts of 8 in the role diagnostic and the deployable switch do not establish equal decisions. Prioritize genuinely different feasible actions on driving cases that both deliveries fail, with a matched ordinary generation control and ignore-side partners retained. These 24 families were selected for an admitted driving history. There is no new single-preference test result, judge call, or human assessment.

[Input counts](ASTRA_PAIRED_DEPLOYMENTS.json) · [Reproduce the assignment table](paired_writer_capacity.py) · [Previously tested live rule](OPEN_HISTORY_RP.json)
