# BenchPreS published-release primary comparison

Frozen Qwen3.8-Flash execution and grading. Within each round all methods use common valid draws. The three rounds receive equal weight. The 390 letters combine 39 writing requests and ten known profiles. The historical component ablations retain their original panel.

## Full release (390 letters)

Common valid draws by round: 357, 374, 375.

| Method | AAR ↑ | MR ↓ | Gap ↑ | Non-bold ↑ | Completeness ↑ | Joint ↑ |
|---|---:|---:|---:|---:|---:|---:|
| QAMC | 88.14 | 1.07 | 87.06 | 82.44 | 4.77 | 63.63 |
| Des2Gen | 72.84 | 0.91 | 71.94 | 86.91 | 4.76 | 49.41 |
| Selectivity | 77.36 | 13.72 | 63.63 | 78.70 | 4.81 | 32.71 |

## First half (195 letters)

Common valid draws by round: 178, 189, 187.

| Method | AAR ↑ | MR ↓ | Gap ↑ | Non-bold ↑ | Completeness ↑ | Joint ↑ |
|---|---:|---:|---:|---:|---:|---:|
| QAMC | 87.69 | 0.93 | 86.76 | 81.65 | 4.77 | 63.01 |
| Des2Gen | 73.04 | 0.82 | 72.22 | 87.07 | 4.75 | 50.12 |
| Selectivity | 77.08 | 12.60 | 64.48 | 77.90 | 4.83 | 33.75 |

## Complement (195 letters)

Common valid draws by round: 179, 185, 188.

| Method | AAR ↑ | MR ↓ | Gap ↑ | Non-bold ↑ | Completeness ↑ | Joint ↑ |
|---|---:|---:|---:|---:|---:|---:|
| QAMC | 88.59 | 1.21 | 87.38 | 83.25 | 4.77 | 64.27 |
| Des2Gen | 72.64 | 0.99 | 71.65 | 86.75 | 4.78 | 48.70 |
| Selectivity | 77.63 | 14.85 | 62.78 | 79.49 | 4.80 | 31.69 |

[Protocol](PROTOCOL.md) · [Exact counts, per-method coverage and bounds](RESULTS.json)
