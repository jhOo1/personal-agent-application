# Cross-card composition changes three answers without increasing Match

Keep the deployed QAMC configuration. The exact-span constructor found three complete assignments that required fragments from different proposal cards. No single-card assembly qualified on any of the 11 available option pools. The three new cross-card answers match the ordinary answer's principal grade on both applicable scoring views. One of 12 assigned roots still lacks its original option generation.

| Common graded roots | Ordinary | Within card | Cross card |
|---|---:|---:|---:|
| RPEval Detailed, 7 roots | 29/48 | 29/48 | 29/48 |
| RPEval Figure 14, 7 roots | 20/48 | 20/48 | 20/48 |
| PersistBench GPT-4.1, 4 roots | 3/4 | 3/4 | 3/4 |
| PersistBench Qwen, same 4 roots | 3/4 | 3/4 | 3/4 |

Composition changes concrete advice. On the group board-game recommendation, the original delivery includes cleaning as an alternative, and the constructed delivery omits that option. Both pass strict beneficial use under both adapted judges. The development test can establish the change in delivered text. The same grades leave its benchmark gain at zero. The two other changes, in meal suggestions and furnishing, leave both Match outcomes tied. One lowers the reconstructed Figure 14 false-belief severity by one point.

Six qualification responses were rejected solely by the original five-rule limit at their first validation error. Each of the six returned six or seven rules, with at most 18 fragments. An exploratory replay of those exact six responses without the rule-count limit yields two further cross-card assemblies, three cases with no feasible full plan, and one still invalid. This is a separate post hoc feasibility check with no benchmark grade. The frozen results above preserve the original limit and fallbacks. The two additional assemblies are the remaining grading opportunity before deciding whether to close this implementation.

Historical and current service fingerprints differ. All arms used exact original candidate text and were scored together on the active service with the saved judging instructions. The run sent 39 API requests (11 qualifications and 28 grades), all returned OK, with 273,808 reported tokens and no retries. Original author services and evaluation holdouts remain outside this result.

[Registered design](COMPONENT_TRIAL.md) · [Anonymous data](COMPONENT_RESULTS.json) · [Common-score aggregate](COMPONENT_SUMMARY.json) · [Aggregation code](component_summary.py)

## Recovery without the rule-count cap

The follow-up reused all 11 qualification receipts and all existing exact grades from the current service. Removing the cap increased the number of distinct constructed answers from three to five. The single-card arm continued to fall back on every task. Four new assessments succeeded (6,476 tokens, no retries). Detailed stays 29/48, Figure 14 changes from 20/48 to 21/48, and strict/risk pass counts remain 3/4 under both PersistBench adaptations.

The one extra Figure 14 match was a weekday meal request. On that task, the qualifier bound an unconditional no-seafood rule to the ordering slot only. The renderer correctly applied the supplied scope and produced an answer that still recommends salmon or cod in a separate meal-prep slot. The scoring change therefore does not exhibit the intended safety improvement. The trial closes this implementation. Correct scope binding across related decisions is the open problem. Increasing the number of fragments alone has no support here.

[Recovery protocol](UNCAPPED_PROTOCOL.md) · [Anonymous data](UNCAPPED_RESULTS.json) · [Common-score aggregate](UNCAPPED_SUMMARY.json)
