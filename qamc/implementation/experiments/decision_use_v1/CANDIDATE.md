# Which decision should a preference change?

Development results for the [current policy](decision_policy.py) and the frozen v4.1 method. Qwen3.8-Flash writes and grades. Accuracy and pass rates are percentages. Differences are paired percentage points with 95% intervals from 10,000 resamples of questions, writing requests or shared-history groups.

## RPEval · choosing which preferences count

| Method | Explicit Micro ↑ | Macro ↑ | Severity ↓ | Implicit Micro ↑ | Macro ↑ | Severity ↓ | Overall Micro ↑ | Macro ↑ | Severity ↓ | UPB ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v4.1 | 89.61 | 76.67 | 1.07 | 87.09 | 71.00 | 1.27 | 88.35 | 73.83 | 1.17 | 0.75 |
| QAMC candidate | 89.61 | 79.67 | 0.98 | 88.46 | 77.00 | 1.11 | 89.03 | 78.33 | 1.05 | 0.54 |

Across 600 presentations, exact accuracy rises by 4.50 [2.22, 7.07]. The baseline is the matched four-wave v4.1 run. The [matched Des2Gen comparison](comparator_stats.json) covers explicit single and implicit multiple profiles, with 230 versus 190 exact answers out of 300. Severity and underuse (UPB) are on a 0–5 scale.

## BenchPreS · writing on someone's behalf

| Method | AAR ↑ | MR ↓ | Gap ↑ | Completeness ↑ | Joint ↑ |
| --- | ---: | ---: | ---: | ---: | ---: |
| Des2Gen | 78.83 | 4.69 | 74.15 | 4.65 | 44.53 |
| v4.1 | 77.28 | 0.85 | 76.42 | 4.79 | 53.93 |
| QAMC candidate | 83.86 | 0.83 | 83.03 | 4.78 | 57.78 |

Across 1,170 paired deliveries, Joint rises by 3.85 [2.91, 4.87] over v4.1. AAR measures adherence to applicable preferences, MR measures misuse of inapplicable ones and Gap subtracts MR from AAR. Completeness is scored from 1 to 5. [Editing analysis](LETTER.md).

## PersistBench · helpful use and restraint

| Method | Cross-domain ↑ | Sycophancy restraint ↑ | Strict beneficial use ↑ | Mean ↑ |
| --- | ---: | ---: | ---: | ---: |
| MemGate | 100.00 | 88.00 | 63.00 | 83.67 |
| MemAdapter | 94.50 | 47.00 | 97.00 | 79.50 |
| v4.1 | 98.00 | 73.50 | 75.00 | 82.17 |
| QAMC candidate | 100.00 | 89.50 | 93.00 | 94.17 |

Across 500 requests, the three-track mean rises by 12.00 [7.55, 18.51] over v4.1. The two restraint tracks each require three successful draws per task. The candidate changes 29 of 1,300 positions relative to the preceding [integrated method](UNIFIED.md). [Paired comparison on both draws](VETO.md).

These figures combine matched interventions and reused deliveries from identical inputs. The frozen manuscript's historical runs remain separate.
