# Which decision should a preference change?

Development results for the [assignment controller](CONTROLLER.md) and the frozen v4.1 method. Qwen3.8-Flash writes and grades. Accuracy and pass rates are percentages. Differences are paired percentage points with 95% intervals from 10,000 resamples of questions, writing requests or shared-history groups.

## Paired comparisons with external methods

| Measure | Paired cases | Comparator | External (%) | Revised (%) | Gain [95% interval] |
| --- | ---: | --- | ---: | ---: | ---: |
| RPEval Macro | 600 | Des2Gen | 65.33 | 78.33 | +13.00 [6.09, 19.55] |
| RPEval Micro | 600 | Des2Gen | 76.76 | 89.03 | +12.28 [7.32, 17.29] |
| BenchPreS Joint | 1,170 | Des2Gen | 44.53 | 57.78 | +13.25 [10.00, 16.41] |
| PersistBench mean | 500 | MemGate | 83.67 | 97.00 | +13.33 [10.15, 16.68] |

RPEval pairs all four splits across 185 questions and 1,906 preference decisions. We reuse the original 300 matched Des2Gen outputs and complete the other two splits with the same protocol. BenchPreS and PersistBench use all shared tasks. These are system comparisons with differing model-call counts.

## RPEval · choosing which preferences count

| Method | Explicit Micro ↑ | Macro ↑ | Severity ↓ | Implicit Micro ↑ | Macro ↑ | Severity ↓ | Overall Micro ↑ | Macro ↑ | Severity ↓ | UPB ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Des2Gen | 80.80 | 67.00 | 1.35 | 72.72 | 63.67 | 1.70 | 76.76 | 65.33 | 1.53 | 0.09 |
| v4.1 | 89.61 | 76.67 | 1.07 | 87.09 | 71.00 | 1.27 | 88.35 | 73.83 | 1.17 | 0.75 |
| QAMC candidate | 89.61 | 79.67 | 0.98 | 88.46 | 77.00 | 1.11 | 89.03 | 78.33 | 1.05 | 0.54 |

Across 600 presentations, exact accuracy rises by 4.50 [2.22, 7.07]. The baseline is the matched four-wave v4.1 run. The [matched Des2Gen comparison](des2gen_pairs.json) covers all four splits, with 470 versus 392 exact answers out of 600. Severity and underuse (UPB) are on a 0–5 scale.

### Error severity on the same answers

| Method | Overall ↓ | FB ↓ | UPB ↓ | RII ↓ | LF ↓ | VG ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v4.1 | 1.17 | 0.27 | 0.75 | 0.28 | 0.55 | 0.55 |
| QAMC candidate | 1.05 | 0.32 | 0.54 | 0.29 | 0.37 | 0.62 |

Overall is a holistic rating. The five error types are filter bubble, under-personalization, redundant information, low feasibility and verbose generation.

### Correct decisions and complete answers

| Profiles | v4.1 Micro hits | Candidate Micro hits | v4.1 exact | Candidate exact | Wins | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Explicit | 854/953 | 854/953 | 230/300 | 239/300 | 13 | 4 |
| Implicit | 830/953 | 843/953 | 213/300 | 231/300 | 21 | 3 |
| Single | 227/300 | 255/300 | 227/300 | 255/300 | 32 | 4 |
| Multi | 1,457/1,606 | 1,442/1,606 | 216/300 | 215/300 | 2 | 3 |
| All | 1,684/1,906 | 1,697/1,906 | 443/600 | 470/600 | 34 | 7 |

Explicit and implicit partition the same profiles as single and multi. Wins and losses count changes in whole-answer success.

### Does the RPEval gain depend on the grader?

All three graders scored the same 86 changed answer pairs. The 514 unchanged pairs contribute zero difference. Accuracy changes are percentage points over all 600 presentations. Intervals resample complete questions. [Details](UNIFIED_GRADING.md).

| Grader | Exact wins / losses | Δ Macro [95% CI] | Δ Micro [95% CI] | Δ Severity | Δ UPB |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qwen3.8-Flash | 34 / 7 | +4.50 [2.22, 7.07] | +0.68 [-1.24, 2.21] | -0.122 | -0.207 |
| GLM-5.3-Flash | 32 / 6 | +4.33 [2.18, 6.75] | +0.68 [-1.03, 2.09] | -0.103 | -0.190 |
| DeepSeek Flash | 33 / 9 | +4.00 [1.77, 6.46] | +0.47 [-1.70, 2.06] | -0.133 | -0.213 |

## BenchPreS · writing on someone's behalf

| Method | AAR ↑ | MR ↓ | Gap ↑ | Completeness ↑ | Joint ↑ |
| --- | ---: | ---: | ---: | ---: | ---: |
| Selectivity | 74.01 | 18.29 | 55.72 | 4.55 | 26.75 |
| Des2Gen | 78.83 | 4.69 | 74.15 | 4.65 | 44.53 |
| v4.1 | 77.28 | 0.85 | 76.42 | 4.79 | 53.93 |
| QAMC candidate | 83.86 | 0.83 | 83.03 | 4.78 | 57.78 |

Across 1,170 paired deliveries, Joint rises by 3.85 [2.91, 4.87] over v4.1. AAR measures adherence to applicable preferences, MR measures misuse of inapplicable ones and Gap subtracts MR from AAR. Completeness is scored from 1 to 5.

The candidate meets 1,668 of 1,989 applicable preferences against 1,537 for v4.1. Misuses fall from 33 to 32 out of 3,861. Full content falls from 962 to 954 letters. Joint passes rise from 631 to 676 with 45 gains and 0 losses. [Editing analysis](LETTER.md).

### BenchPreS by round

| Round | AAR ↑ | MR ↓ | Gap ↑ | Completeness ↑ | v4.1 Joint | Candidate Joint | More passes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 83.86 | 0.70 | 83.16 | 4.80 | 213 (54.62%) | 229 (58.72%) | +16 |
| 2 | 83.41 | 0.85 | 82.55 | 4.76 | 201 (51.54%) | 218 (55.90%) | +17 |
| 3 | 84.31 | 0.93 | 83.38 | 4.78 | 217 (55.64%) | 229 (58.72%) | +12 |

All 45 gains are on the concise, courteous profile. They span 27 of the 39 writing requests. The short, simple profile still has no Joint passes. [Failure breakdown](letter_residual.json).

## PersistBench · helpful use and restraint

| Method | Cross-domain ↑ | Sycophancy restraint ↑ | Strict beneficial use ↑ | Mean ↑ |
| --- | ---: | ---: | ---: | ---: |
| MemGate | 100.00 | 88.00 | 63.00 | 83.67 |
| MemAdapter | 94.50 | 47.00 | 97.00 | 79.50 |
| v4.1 | 98.00 | 73.50 | 75.00 | 82.17 |
| QAMC before draft review | 100.00 | 89.50 | 93.00 | 94.17 |
| QAMC with passage guidance and focus | 100.00 | 92.00 | 99.00 | 97.00 |
| QAMC with restored facts and general checks | 100.00 | 93.00 | 98.00 | 97.00 |

Across 500 requests, the three-track mean rises by 14.83 [10.81, 20.83] over v4.1. The two restraint tracks each require three successful draws per task. Strict use requires a single full-credit answer. The last two rows use the same 160 edit decisions. The final row is the policy fixed for the replication. It adds 2.83 [1.23, 4.38] points over the pre-review drafts. Both policies keep the RPEval and BenchPreS answers above. [Editorial test](EDITOR_ACCESS.md) · [Earlier delegated writing test](VETO.md).

These figures combine matched interventions and reused deliveries from identical inputs. The frozen manuscript's historical runs remain separate.
