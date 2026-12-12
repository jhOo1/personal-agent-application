# Scoring fixed answers

Each request has equal weight. For c correct decisions among n records, the chance of passing k uniformly sampled checks without replacement is C(c,k)/C(n,k). For Single the Two column checks its only record. All values are percentages. We never join anonymous rows across files. Five-method support applies to the main two panels. The third uses the separate three-condition ablation.

### Qwen

| Track | System | N | Single check | Two checks | All |
|---|---|---:|---:|---:|---:|
| single | QAMC | 299 | 72.58 | 72.58 | 72.58 |
| single | RP | 299 | 74.25 | 74.25 | 74.25 |
| single | DES2GEN | 299 | 81.94 | 81.94 | 81.94 |
| single | MEMADAPTER | 299 | 73.58 | 73.58 | 73.58 |
| single | MEMGATE | 299 | 69.23 | 69.23 | 69.23 |
| multi | QAMC | 296 | 86.66 | 77.55 | 61.49 |
| multi | RP | 296 | 63.17 | 45.57 | 23.31 |
| multi | DES2GEN | 296 | 68.05 | 51.58 | 29.39 |
| multi | MEMADAPTER | 296 | 49.15 | 33.31 | 18.24 |
| multi | MEMGATE | 296 | 68.28 | 51.30 | 29.05 |

QAMC minus DES2GEN on multiple preferences, in points
One = +18.609
Two = +25.972
All = +32.095

Share of multi-preference requests at a tie for One, Two and All
33.48%, 26.50%, 22.59%

| Form | Single | One | All | All - One | Tie (One) | Tie (All) | 30% One | 30% All |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| pooled | -9.36 | 18.61 | 32.09 | 13.49 | 33.48 | 22.59 | -0.97 | 3.07 |
| explicit | -11.41 | 16.74 | 33.33 | 16.59 | 40.53 | 25.50 | -2.96 | 2.01 |
| implicit | -7.33 | 20.52 | 30.82 | 10.30 | 26.32 | 19.22 | 1.02 | 4.11 |

### GPT-4.1

| Track | System | N | Single check | Two checks | All |
|---|---|---:|---:|---:|---:|
| single | DES2GEN | 290 | 80.34 | 80.34 | 80.34 |
| single | MEMADAPTER | 290 | 67.93 | 67.93 | 67.93 |
| single | MEMGATE | 290 | 67.93 | 67.93 | 67.93 |
| single | QAMC | 290 | 71.38 | 71.38 | 71.38 |
| single | RP | 290 | 73.79 | 73.79 | 73.79 |
| multi | DES2GEN | 227 | 69.99 | 55.16 | 35.24 |
| multi | MEMADAPTER | 227 | 38.46 | 22.05 | 10.13 |
| multi | MEMGATE | 227 | 61.08 | 45.24 | 28.19 |
| multi | QAMC | 227 | 86.08 | 77.28 | 61.67 |
| multi | RP | 227 | 67.77 | 52.06 | 31.72 |

QAMC minus DES2GEN on multiple preferences, in points
One = +16.090
Two = +22.122
All = +26.432

Share of multi-preference requests at a tie for One, Two and All
35.78%, 28.84%, 25.33%

| Form | Single | One | All | All - One | Tie (One) | Tie (All) | 30% One | 30% All |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| pooled | -8.97 | 16.09 | 26.43 | 10.34 | 35.78 | 25.33 | -1.45 | 1.65 |
| explicit | -6.12 | 16.13 | 34.85 | 18.72 | 27.51 | 14.94 | 0.55 | 6.17 |
| implicit | -11.89 | 16.03 | 14.74 | -1.30 | 42.58 | 44.65 | -3.51 | -3.90 |

### Qwen ablation

| Track | System | N | Single check | Two checks | All |
|---|---|---:|---:|---:|---:|
| single | ALLOW_READER_DENIAL | 300 | 77.67 | 77.67 | 77.67 |
| single | QAMC | 300 | 72.67 | 72.67 | 72.67 |
| single | WITHOUT_PROJECTION | 300 | 72.67 | 72.67 | 72.67 |
| multi | ALLOW_READER_DENIAL | 300 | 78.16 | 65.31 | 47.67 |
| multi | QAMC | 300 | 86.71 | 77.54 | 60.67 |
| multi | WITHOUT_PROJECTION | 300 | 85.28 | 75.42 | 58.00 |

QAMC minus ALLOW_READER_DENIAL on multiple preferences, in points
One = +8.552
Two = +12.228
All = +13.000

Share of multi-preference requests at a tie for One, Two and All
36.89%, 29.02%, 27.78%

| Form | Single | One | All | All - One | Tie (One) | Tie (All) | 30% One | 30% All |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| pooled | -5.00 | 8.55 | 13.00 | 4.45 | 36.89 | 27.78 | -0.93 | 0.40 |
| explicit | -4.00 | 7.37 | 11.33 | 3.96 | 35.17 | 26.09 | -0.59 | 0.60 |
| implicit | -6.00 | 9.73 | 14.67 | 4.94 | 38.15 | 29.03 | -1.28 | 0.20 |

## GPT-4.1 coverage

| Subset | Method | Correct positions | Correct answers |
|---|---|---:|---:|
| Five-way | QAMC | 1201/1466 | 347/517 |
| Five-way | DES2GEN | 1066/1466 | 313/517 |
| Pair | QAMC | 1273/1545 | 359/535 |
| Pair | DES2GEN | 1123/1545 | 320/535 |
| Assigned | QAMC | 1273/1906 | 359/600 |
| Assigned | DES2GEN | 1425/1906 | 352/600 |

Assigned lower bound gives zero to all missing deliveries. At most 7 unknowns can add 32 positions. Invalid rankings stay failures.

## All ten pairs per writer

Entries are the share of multi-preference requests at the first tie as we move from single to multiple. A dash indicates no interior tie. A tie on single requests is checked directly.

| Writer | Pair | One | All | Positive-width disagreement |
|---|---|---:|---:|---:|
| Qwen | QAMC vs RP | 6.65 | 4.20 | 2.45 pp |
| Qwen | QAMC vs DES2GEN | 33.48 | 22.59 | 10.89 pp |
| Qwen | QAMC vs MEMADAPTER | 2.61 | 2.27 | 0.34 pp |
| Qwen | QAMC vs MEMGATE | - | - | 0.00 pp |
| Qwen | RP vs DES2GEN | - | - | 0.00 pp |
| Qwen | RP vs MEMADAPTER | - | - | 0.00 pp |
| Qwen | RP vs MEMGATE | 49.54 | 46.62 | 2.91 pp |
| Qwen | DES2GEN vs MEMADAPTER | - | - | 0.00 pp |
| Qwen | DES2GEN vs MEMGATE | 98.23 | - | 1.77 pp |
| Qwen | MEMADAPTER vs MEMGATE | 18.52 | 28.68 | 10.17 pp |
| GPT-4.1 | DES2GEN vs MEMADAPTER | - | - | 0.00 pp |
| GPT-4.1 | DES2GEN vs MEMGATE | - | - | 0.00 pp |
| GPT-4.1 | DES2GEN vs QAMC | 35.78 | 25.33 | 10.45 pp |
| GPT-4.1 | DES2GEN vs RP | - | - | 0.00 pp |
| GPT-4.1 | MEMADAPTER vs MEMGATE | - | - | 0.00 pp |
| GPT-4.1 | MEMADAPTER vs QAMC | - | - | 0.00 pp |
| GPT-4.1 | MEMADAPTER vs RP | - | - | 0.00 pp |
| GPT-4.1 | MEMGATE vs QAMC | - | - | 0.00 pp |
| GPT-4.1 | MEMGATE vs RP | - | - | 0.00 pp |
| GPT-4.1 | QAMC vs RP | 11.64 | 7.46 | 4.19 pp |
