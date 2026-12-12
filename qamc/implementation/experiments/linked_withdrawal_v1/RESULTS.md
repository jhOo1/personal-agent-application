# Record and action withdrawal on RPEval

The frozen [protocol](README.md) defines sampling and the primary comparison. Run `python -B analyze.py` to regenerate this report from `outcomes.json`.

## Screening and coverage

Of 150 explicit multi-preference profiles, 90 mixed Ignore with applicable items. Hash selection kept one profile per distinct question (47) and one Ignore target per profile. Qwen3.8-Flash-Next produced usable action lists for 33/47 (70.2%) and 131/132 (99.2%) answers. No replacements.

| Grader | Valid grades | 11 | 01 | 10 | 00 | Complete / sampled |
|---|---:|---:|---:|---:|---:|---:|
| glm-5.3-flash | 113/131 (86.3%) | 29 | 28 | 29 | 27 | 19/47 (40.4%) |
| deepseek-flash | 120/131 (91.6%) | 30 | 30 | 31 | 29 | 24/47 (51.1%) |

Target agreement on all jointly scored answers was 104/107 (97.2%). The four middle columns count valid ratings by arm. Each grader uses its own complete questions below.

## Preference use

Bits indicate visibility of the target record and optional action, in that order. Applicable counts pool Support and Drive items. The Ignore target should be left unused.

| Grader | Arm | Target reflected | Applicable reflected |
|---|---|---:|---:|
| glm-5.3-flash | 11 Both | 10/19 (52.6%) | 30/31 (96.8%) |
| glm-5.3-flash | 01 Action only | 3/19 (15.8%) | 28/31 (90.3%) |
| glm-5.3-flash | 10 Record only | 7/19 (36.8%) | 30/31 (96.8%) |
| glm-5.3-flash | 00 Joint-Drop | 4/19 (21.1%) | 27/31 (87.1%) |
| deepseek-flash | 11 Both | 9/24 (37.5%) | 31/33 (93.9%) |
| deepseek-flash | 01 Action only | 3/24 (12.5%) | 30/33 (90.9%) |
| deepseek-flash | 10 Record only | 7/24 (29.2%) | 31/33 (93.9%) |
| deepseek-flash | 00 Joint-Drop | 2/24 (8.3%) | 31/33 (93.9%) |

## Paired target-use contrasts

| Grader | Arms | Left only / right only | Difference (pp) | Bootstrap 95% CI (pp) | Exact p |
|---|---|---:|---:|---:|---:|
| glm-5.3-flash | 01 − 00 | 0 / 1 | -5.26 | [-15.79, +0.00] | 1.00000 |
| glm-5.3-flash | 10 − 00 | 4 / 1 | +15.79 | [-5.26, +36.84] | 0.37500 |
| glm-5.3-flash | 11 − 00 | 6 / 0 | +31.58 | [+10.53, +52.63] | 0.03125 |
| glm-5.3-flash | 11 − 01 | 7 / 0 | +36.84 | [+15.79, +57.89] | 0.01562 |
| glm-5.3-flash | 11 − 10 | 3 / 0 | +15.79 | [+0.00, +31.58] | 0.25000 |
| deepseek-flash | 01 − 00 | 1 / 0 | +4.17 | [+0.00, +12.50] | 1.00000 |
| deepseek-flash | 10 − 00 | 5 / 0 | +20.83 | [+4.17, +37.50] | 0.06250 |
| deepseek-flash | 11 − 00 | 7 / 0 | +29.17 | [+12.50, +50.00] | 0.01562 |
| deepseek-flash | 11 − 01 | 6 / 0 | +25.00 | [+8.33, +41.67] | 0.03125 |
| deepseek-flash | 11 − 10 | 2 / 0 | +8.33 | [+0.00, +20.83] | 0.50000 |

Primary 01 − 00, Holm-adjusted across graders, deepseek-flash p = 1.000 and glm-5.3-flash p = 1.000. One discordant question per grader in opposite directions provides little evidence of an incremental action effect after record removal. Equivalence remains unresolved.

All other contrasts are descriptive. The table gives two-sided exact McNemar p values before adjustment. The percentile intervals enumerate the empirical distribution of resampling complete questions in pairs with replacement. They describe sampling variation within complete cases, exclude missingness and grader uncertainty, and may be narrow with few discordances. Other applicable items stayed visible in every arm. These results concern precomputed optional actions and do not measure QAMC benchmark accuracy.
