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
