# Baseline for the frozen cross-judge panel

The one-per-source cohort has 35 previously exposed development tasks and 182 author preference positions. All four generators delivered on all 35. For each fixed Figure 14 scoring request we changed only the judge model to qwen3.8-flash. We reused 93 distinct first-draw receipts validated against the corresponding service and complete request, then completed 17 missing distinct scores (16 empty-history answers and one specialist). All 17 calls succeeded and reported 77,998 tokens. No new generator calls. All 140 logical slots are scored from 110 distinct requests.

| Generator | Matched positions /182 | Fully matched tasks /35 |
|---|---:|---:|
| Fixed specialist | 157 | 22 |
| Grounding-conditioned | 153 | 20 |
| Empty-history Figure 17 | 152 | 17 |
| Reconstructed RP | 119 | 8 |

The specialist's net gain over empty history is five positions and five complete tasks. Across individual tasks it wins eight, ties 24 and loses three on positional Match. Removing any one source leaves a gain of two to nine positions. Sixteen of the 35 specialist/empty writer deliveries are identical as bound into the judge requests. This is a previously exposed sample with one task per conservative source group. Removing one group is a sensitivity check and does not establish independent-test superiority.

| Author stratum | Tasks | Positions | Specialist | Grounded | Empty | RP |
|---|---:|---:|---:|---:|---:|---:|
| Ignore all | 14 | 57 | 50 | 49 | 54 | 27 |
| Supporting without driving | 7 | 39 | 34 | 37 | 37 | 30 |
| Contains driving preference | 14 | 86 | 73 | 67 | 61 | 62 |

Before completion only 19 tasks had usable grades for all four answers (87 positions, 13 ignore-all, five supporting, one driving). On that intersection the specialist trailed empty history 76 to 80. The 35-task result changes the sign. On one Qingdao family-trip request the specialist explicitly confined the itinerary to shore-based sightseeing and advised against boarding boats. Its complete answer scored 8/8 against 5/8 for the empty-history answer. Conversely, on a shared living-room design task the specialist emphasized low-saturation colors and straight-lined furniture and scored 0/4 against 4/4. Both scores assess whole answers, so individual phrases do not account for a specific number of matched positions.

Excluding the four tasks whose RP request has a legacy GPT-4.1 receipt leaves 31 tasks, 158 positions. On that prospective same-service comparison roster Qwen scores are 134/132/130/104 in the order above. GPT-4.1 results remain pending. These Qwen scores measure development performance under a reconstructed Figure 14 contract.

[Aggregate and paired counts](QWEN35.json) · [Receipt audit](qwen_reference.py) · [Completion and replay](complete_qwen.sh) · [Locked comparison](READOUT.md).

Re-reading the same Figure 14 grades on the 14 driving-history tasks gives low-feasibility severity totals of 6 for the specialist and 35 for empty history. The specialist scores lower on ten, the same on three and higher on one. Its filter-bubble severity rises from 0 to 6. Each field uses all four methods' valid scores; the separate overall Judge field is present on only ten of these tasks. These are additional outputs of the same grader, not independent behavioral labels. [Severity and denominators](QWEN35_SEVERITY.json) · [Read-only extraction](severity.py)
