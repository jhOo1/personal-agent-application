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
