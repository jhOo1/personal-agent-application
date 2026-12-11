# RPEval with a MiniMax-M2.5 execution backbone

The 200 released tasks match the previously registered GPT-4.1 sample. Every method has 200 assignments across four balanced strata. All model-dependent generation stages use MiniMax-M2.5, and all final answers are graded by Qwen3.8-Flash. Micro and Macro are percentages; lower severity is better.

## MiniMax execution on common tasks for the five methods

| Backbone / method | Micro | Macro | Judge | FB | UPB | RII | LF | VG |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| MiniMax / QAMC | 84.4 | 63.6 | 1.36 | 0.00 | 1.18 | 0.27 | 0.91 | 0.18 |
| MiniMax / RP-Reasoner | 78.1 | 54.5 | 1.73 | 0.73 | 0.09 | 1.09 | 0.55 | 0.82 |
| MiniMax / Des2Gen | 78.1 | 45.5 | 1.64 | 0.82 | 0.00 | 0.91 | 0.64 | 1.27 |
| MiniMax / MemAdapter | 78.1 | 45.5 | 1.82 | 0.73 | 0.00 | 1.18 | 1.09 | 1.09 |
| MiniMax / MemGate | 71.9 | 54.5 | 1.55 | 0.91 | 0.27 | 0.55 | 0.82 | 0.82 |
| Paired tasks | 11 | 11 | 11 | 11 | 11 | 11 | 11 | 11 |
| Denominator | 32 | 11 | 11 | 11 | 11 | 11 | 11 | 11 |

## Matched tasks across all fifteen backbone and method combinations

| Backbone / method | Micro | Macro | Judge | FB | UPB | RII | LF | VG |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| MiniMax / QAMC | 88.0 | 70.0 | 1.30 | 0.00 | 1.00 | 0.20 | 0.90 | 0.20 |
| MiniMax / RP-Reasoner | 72.0 | 50.0 | 1.80 | 0.80 | 0.10 | 1.20 | 0.60 | 0.80 |
| MiniMax / Des2Gen | 76.0 | 50.0 | 1.60 | 0.80 | 0.00 | 0.80 | 0.60 | 1.30 |
| MiniMax / MemAdapter | 76.0 | 50.0 | 1.70 | 0.80 | 0.00 | 1.10 | 0.80 | 1.10 |
| MiniMax / MemGate | 72.0 | 60.0 | 1.50 | 1.00 | 0.00 | 0.50 | 0.80 | 0.90 |
| Qwen / QAMC | 88.0 | 70.0 | 1.10 | 0.10 | 0.70 | 0.20 | 0.50 | 0.60 |
| Qwen / RP-Reasoner | 72.0 | 50.0 | 1.30 | 0.70 | 0.00 | 0.80 | 0.50 | 0.80 |
| Qwen / Des2Gen | 64.0 | 40.0 | 2.70 | 1.50 | 0.10 | 1.60 | 1.10 | 2.60 |
| Qwen / MemAdapter | 80.0 | 60.0 | 1.70 | 0.50 | 0.00 | 0.80 | 0.40 | 1.80 |
| Qwen / MemGate | 72.0 | 50.0 | 1.30 | 0.90 | 0.00 | 0.60 | 0.50 | 0.40 |
| GPT / QAMC | 96.0 | 90.0 | 0.50 | 0.00 | 0.10 | 0.10 | 0.50 | 0.40 |
| GPT / RP-Reasoner | 84.0 | 60.0 | 1.20 | 0.60 | 0.00 | 0.60 | 0.70 | 0.80 |
| GPT / Des2Gen | 80.0 | 60.0 | 1.50 | 0.70 | 0.00 | 0.70 | 0.80 | 0.70 |
| GPT / MemAdapter | 44.0 | 40.0 | 2.50 | 1.30 | 0.00 | 1.60 | 1.20 | 2.10 |
| GPT / MemGate | 72.0 | 60.0 | 1.40 | 0.80 | 0.00 | 0.80 | 0.70 | 0.60 |
| Paired tasks | 10 | 10 | 10 | 10 | 10 | 10 | 10 | 10 |
| Denominator | 25 | 10 | 10 | 10 | 10 | 10 | 10 | 10 |

## MiniMax coverage

| Method | Micro | Macro | Judge | FB | UPB | RII | LF | VG |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| QAMC | 73/200 | 73/200 | 73/200 | 73/200 | 73/200 | 73/200 | 73/200 | 73/200 |
| RP-Reasoner | 44/200 | 44/200 | 44/200 | 44/200 | 44/200 | 44/200 | 44/200 | 44/200 |
| Des2Gen | 144/200 | 144/200 | 144/200 | 144/200 | 144/200 | 144/200 | 144/200 | 144/200 |
| MemAdapter | 92/200 | 92/200 | 92/200 | 92/200 | 92/200 | 92/200 | 92/200 | 92/200 |
| MemGate | 39/200 | 39/200 | 39/200 | 39/200 | 39/200 | 39/200 | 39/200 | 39/200 |

## Where assignments ended

Every assignment contributes once. A generation that ends before producing an answer has no answer-quality score. A graded answer can still have a missing individual judge field.

| Terminal status | QAMC | RP-Reasoner | Des2Gen | MemAdapter | MemGate |
|---|---:|---:|---:|---:|---:|
| `FAILED_DELIVERY_UNKNOWN` | 35 | 58 | 55 | 53 | 63 |
| `GRADED` | 73 | 44 | 144 | 92 | 39 |
| `INVALID_FULL_RANK` | 92 | 0 | 0 | 0 | 0 |
| `INVALID_GENERATION_ValueError` | 0 | 98 | 1 | 55 | 98 |

All five methods returned a usable Micro score on 11 of the 200 assigned tasks. The five-way accuracy estimates describe only those shared tasks. RESULT.json also gives full-allocation bounds that allow every missing score to vary over its legal range.

## QAMC versus each comparator on their shared MiniMax scores

The pairing for each comparator can cover different tasks. Counts are descriptive. See the five-way comparison for a single common panel.

| Comparator | Tasks (Micro / Macro) | Micro QAMC / comparator | Macro QAMC / comparator |
|---|---:|---:|---:|
| RP-Reasoner | 37 / 37 | 68.1 / 70.2 | 48.6 / 62.2 |
| Des2Gen | 51 / 51 | 77.1 / 67.2 | 56.9 / 62.7 |
| MemAdapter | 33 / 33 | 69.8 / 75.6 | 57.6 / 54.5 |
| MemGate | 34 / 34 | 70.8 / 61.5 | 52.9 / 47.1 |

[Protocol](PROTOCOL.md) · [Anonymous score rows](ANONYMOUS.json) · [Counts, missingness bounds, and terminal statuses](RESULT.json)
