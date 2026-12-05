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
