# Fixed development answers scored under two grader identities

Use only the archived 16 exposed single-preference development assignments and the two frozen answer sets. Rebuild the same single-preference grading request, with GPT-4.1 in place of the project Qwen grader. Reuse a historical grade on an exact request match; keep a missing or ambiguous match unresolved. The two arms may therefore have different grading dates and service configurations. Compare only the intersection with both arms under both graders, by author intent, reporting grader disagreements and missing assignments. This is an assessment of measurement sensitivity. No new generation, change to published labels or inference on formally retained cases is part of this comparison.

## Frozen-answer results

| Author intent | Assigned / common | Qwen QAMC-P / RP | GPT-4.1 QAMC-P / RP |
|---|---:|---:|---:|
| Ignore | 4 / 3 | 3 / 1 | 3 / 1 |
| Support | 4 / 3 | 1 / 3 | 3 / 3 |
| Dominate | 8 / 7 | 4 / 7 | 4 / 7 |
| Overall | 16 / 13 | 8 / 11 | 10 / 11 |

The two grader identities agreed on every paired Dominate verdict for both systems. The Support difference under Qwen disappears under GPT-4.1. In the pet-travel case both graders recognized portable equipment such as a folding bowl. Qwen required stronger evidence of the user's preference for lightweight exploration; GPT-4.1 accepted the concrete selection. In an atmosphere-planning task both noticed that the playlist lacked an explicit light-music recommendation; they differed on whether that omission invalidated the whole response. These are readings of grader explanations, not independent human assessments of the answers. Three paired Support examples cannot establish how often these disagreements occur.

Fourteen reconstructed-RP grading payloads matched historical records. For QAMC-P, 16 logical assignments reduced to 14 distinct fresh GPT-4.1 grading requests. All returned successfully, reporting 18,597 tokens. Two RP generations were missing; one further RP answer lacked a usable Qwen Match. Both grader columns use the identical 13 pairs. Grading dates and service configurations differ across the archived and fresh arms. No official score, new Actor draw or formal-case regrade is implied. [Frozen counts](FIXED_DEV_SECOND_GRADER.json)

The three Dominate losses agreed on by both graders all followed the frozen NATIVE_EMPTY route. They represent two task families and two distinct QAMC-P deliveries: the explicit and implicit game requests received the same answer bytes, and the Queenstown activity request received a different answer. This narrows attribution to the empty route on these observed losses. It does not establish that unconditional exposure is beneficial elsewhere or identify three independent repair opportunities.
