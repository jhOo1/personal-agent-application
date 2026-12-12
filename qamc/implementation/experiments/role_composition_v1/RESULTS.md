# Same-question profile controls

Qwen3.8-Flash-Next wrote answers for 47 distinct explicit mixed-profile questions. The applicable-only control reuses 25 One answers. Each grader sees the original profile. A correct binary decision avoids an Ignore item or reflects a Support or Drive item. This endpoint measures presence only. Intervals resample paired questions within complete sets.

## glm-5.3-flash

Complete three-way 46/47. Complete four-way 46/47. Both graders four-way 43/47.

| Arm | Graded | Ignore avoided | Support used | Drive used | No errors | Mean avoidance | Mean applicable use |
|---|---:|---:|---:|---:|---:|---:|---:|
| empty | 47 | 192/197 (97.5%) | 6/39 (15.4%) | 1/39 (2.6%) | 2/46 (4.3%) | 96.85% | 9.06% |
| one | 47 | 185/197 (93.9%) | 26/39 (66.7%) | 25/39 (64.1%) | 25/46 (54.3%) | 93.51% | 72.83% |
| full | 46 | 117/197 (59.4%) | 28/39 (71.8%) | 36/39 (92.3%) | 8/46 (17.4%) | 58.15% | 77.54% |
| applicable | 47 | 187/197 (94.9%) | 33/39 (84.6%) | 36/39 (92.3%) | 32/46 (69.6%) | 94.06% | 87.68% |

| Contrast | Avoidance (pp) | Applicable use (pp) | No errors (pp) | Ignore weight at tie |
|---|---:|---:|---:|---:|
| Primary, full minus empty | -38.70 [-48.19, -29.60] | +68.48 [+55.80, +80.43] | +13.04 [+4.35, +23.91] | 0.6389 |
| Both graders, full minus empty | -38.77 [-48.49, -29.38] | +67.83 [+54.65, +80.62] | +13.95 [+4.65, +25.58] | 0.6363 |
| Secondary, applicable minus full | +35.91 [+26.64, +45.62] | +10.14 [-2.90, +23.55] | +52.17 [+36.96, +67.39] | none |
| Secondary, one minus full | +35.37 [+25.80, +45.23] | -4.71 [-19.93, +10.87] | +36.96 [+19.57, +54.35] | 0.1175 |

## deepseek-flash

Complete three-way 44/47. Complete four-way 44/47. Both graders four-way 43/47.

| Arm | Graded | Ignore avoided | Support used | Drive used | No errors | Mean avoidance | Mean applicable use |
|---|---:|---:|---:|---:|---:|---:|---:|
| empty | 46 | 182/187 (97.3%) | 14/35 (40.0%) | 0/36 (0.0%) | 4/44 (9.1%) | 96.78% | 20.45% |
| one | 46 | 175/187 (93.6%) | 24/35 (68.6%) | 23/36 (63.9%) | 22/44 (50.0%) | 91.65% | 70.83% |
| full | 46 | 116/187 (62.0%) | 27/35 (77.1%) | 32/36 (88.9%) | 7/44 (15.9%) | 59.72% | 78.03% |
| applicable | 47 | 177/187 (94.7%) | 29/35 (82.9%) | 33/36 (91.7%) | 27/44 (61.4%) | 93.92% | 85.23% |

| Contrast | Avoidance (pp) | Applicable use (pp) | No errors (pp) | Ignore weight at tie |
|---|---:|---:|---:|---:|
| Primary, full minus empty | -37.06 [-46.18, -28.25] | +57.58 [+40.91, +72.73] | +6.82 [-4.55, +18.18] | 0.6084 |
| Both graders, full minus empty | -36.59 [-46.09, -27.61] | +56.59 [+39.92, +72.09] | +6.98 [-4.65, +18.60] | 0.6073 |
| Secondary, applicable minus full | +34.20 [+25.41, +43.41] | +7.20 [-3.03, +18.18] | +45.45 [+31.82, +59.09] | none |
| Secondary, one minus full | +31.93 [+23.21, +41.04] | -7.20 [-19.32, +5.68] | +34.09 [+18.18, +50.00] | 0.1840 |

Across 159 distinct jointly rated responses the two judges agreed on 907/963 (94.18%) positions. Raw agreement counts each unique response once per question.

Brackets show paired 95% percentile bootstrap intervals (20,000 replicates, seed 421). The tie weight interpolates the two question-mean rates. Role columns pool records. No errors requires every binary decision to be correct. One and applicable use gold labels for selection. See README.md for the sampling frame and protocol.

## Aggregation sensitivity for glm-5.3-flash

- Primary positions for Full and Empty, 181 vs 199 of 275. Difference -6.55 pp [-15.05, +1.47]. One uniform check per question, -6.80 pp. Missing-question bounds on pooled margin [-9.19, -3.53] pp.
- Common positions for Full and Empty, 164 vs 182 of 250. Difference -7.20 pp [-16.27, +1.50]. One uniform check per question, -7.24 pp. Missing-question bounds on pooled margin [-18.02, +5.30] pp.

## Aggregation sensitivity for deepseek-flash

- Primary positions for Full and Empty, 175 vs 196 of 258. Difference -8.14 pp [-16.87, +0.40]. One uniform check per question, -9.12 pp. Missing-question bounds on pooled margin [-16.25, +1.41] pp.
- Common positions for Full and Empty, 171 vs 189 of 250. Difference -7.20 pp [-16.05, +1.23]. One uniform check per question, -8.46 pp. Missing-question bounds on pooled margin [-18.02, +5.30] pp.
- Agreement on A 658/681
- Agreement on B 112/139
- Agreement on C 137/143
