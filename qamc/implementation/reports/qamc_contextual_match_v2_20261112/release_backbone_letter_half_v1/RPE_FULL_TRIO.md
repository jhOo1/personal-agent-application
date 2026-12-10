# Full-release GPT-4.1 comparison of QAMC, RP-Reasoner and standard Des2Gen

GPT-4.1 executes each method and Qwen3.8-Flash grades the answers. The 400-task completion was commissioned after the 200-task result was known. All 600 public tasks were allocated, including earlier development exposures. Each measure uses the same valid tasks for all three methods within its panel. Lower severity is better. [Scope](RPE_FULL_TRIO_SCOPE.md)

## Full (600 assigned tasks)

| Metric | Paired tasks | QAMC | RP-Reasoner | Des2Gen |
| --- | ---: | ---: | ---: | ---: |
| Micro | 517 | 1201/1466 (81.9%) | 1029/1466 (70.2%) | 1066/1466 (72.7%) |
| Macro | 517 | 347/517 (67.1%) | 286/517 (55.3%) | 313/517 (60.5%) |
| Judge | 517 | 1.35 | 1.49 | 1.45 |
| FB | 517 | 0.13 | 0.54 | 0.56 |
| UPB | 517 | 0.83 | 0.17 | 0.23 |
| RII | 517 | 0.24 | 0.91 | 0.77 |
| LF | 517 | 0.81 | 0.79 | 0.79 |
| VG | 514 | 0.25 | 0.50 | 0.63 |

| Valid scores per method | QAMC | RP-Reasoner | Des2Gen |
| --- | ---: | ---: | ---: |
| Micro | 535/600 | 523/600 | 600/600 |
| Macro | 535/600 | 523/600 | 600/600 |
| Judge | 535/600 | 523/600 | 600/600 |
| FB | 535/600 | 523/600 | 600/600 |
| UPB | 535/600 | 523/600 | 600/600 |
| RII | 535/600 | 523/600 | 600/600 |
| LF | 535/600 | 523/600 | 600/600 |
| VG | 534/600 | 521/600 | 600/600 |

## Initial (200 assigned tasks)

| Metric | Paired tasks | QAMC | RP-Reasoner | Des2Gen |
| --- | ---: | ---: | ---: | ---: |
| Micro | 166 | 385/459 (83.9%) | 328/459 (71.5%) | 350/459 (76.3%) |
| Macro | 166 | 114/166 (68.7%) | 98/166 (59.0%) | 110/166 (66.3%) |
| Judge | 166 | 1.37 | 1.47 | 1.28 |
| FB | 166 | 0.10 | 0.54 | 0.43 |
| UPB | 166 | 0.92 | 0.11 | 0.14 |
| RII | 166 | 0.14 | 0.88 | 0.70 |
| LF | 166 | 0.95 | 0.80 | 0.73 |
| VG | 164 | 0.22 | 0.58 | 0.60 |

| Valid scores per method | QAMC | RP-Reasoner | Des2Gen |
| --- | ---: | ---: | ---: |
| Micro | 170/200 | 169/200 | 200/200 |
| Macro | 170/200 | 169/200 | 200/200 |
| Judge | 170/200 | 169/200 | 200/200 |
| FB | 170/200 | 169/200 | 200/200 |
| UPB | 170/200 | 169/200 | 200/200 |
| RII | 170/200 | 169/200 | 200/200 |
| LF | 170/200 | 169/200 | 200/200 |
| VG | 169/200 | 168/200 | 200/200 |

## Complement (400 assigned tasks)

| Metric | Paired tasks | QAMC | RP-Reasoner | Des2Gen |
| --- | ---: | ---: | ---: | ---: |
| Micro | 351 | 816/1007 (81.0%) | 701/1007 (69.6%) | 716/1007 (71.1%) |
| Macro | 351 | 233/351 (66.4%) | 188/351 (53.6%) | 203/351 (57.8%) |
| Judge | 351 | 1.34 | 1.50 | 1.53 |
| FB | 351 | 0.15 | 0.54 | 0.62 |
| UPB | 351 | 0.78 | 0.20 | 0.27 |
| RII | 351 | 0.28 | 0.92 | 0.80 |
| LF | 351 | 0.74 | 0.79 | 0.82 |
| VG | 350 | 0.27 | 0.46 | 0.64 |

| Valid scores per method | QAMC | RP-Reasoner | Des2Gen |
| --- | ---: | ---: | ---: |
| Micro | 365/400 | 354/400 | 400/400 |
| Macro | 365/400 | 354/400 | 400/400 |
| Judge | 365/400 | 354/400 | 400/400 |
| FB | 365/400 | 354/400 | 400/400 |
| UPB | 365/400 | 354/400 | 400/400 |
| RII | 365/400 | 354/400 | 400/400 |
| LF | 365/400 | 354/400 | 400/400 |
| VG | 365/400 | 353/400 | 400/400 |

[Anonymous outcomes](RPE_FULL_TRIO_SCORES.json) · [Five-method 200-task panel](RPE_THIRD.md) · [Original two-method release comparison](GPT_PAIR.md)
