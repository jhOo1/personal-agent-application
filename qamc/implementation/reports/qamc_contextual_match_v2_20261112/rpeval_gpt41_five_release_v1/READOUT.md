# RPEval release with GPT-4.1 execution and a fixed Qwen judge

All five methods were allocated the same 600 released tasks. Micro and Macro are percentages. Overall Judge and five error severities are means on a 0–5 scale (lower is better). Each metric uses its own common valid tasks. The four track-specific tables and full-allocation missingness bounds are available in RESULTS.json.

## All

| Method | Micro | Macro | Judge | FB | UPB | RII | LF | VG |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| QAMC | 81.9 | 67.1 | 1.35 | 0.13 | 0.83 | 0.24 | 0.81 | 0.25 |
| RP-Reasoner | 70.2 | 55.3 | 1.49 | 0.54 | 0.17 | 0.91 | 0.79 | 0.50 |
| Des2Gen | 72.7 | 60.5 | 1.45 | 0.56 | 0.23 | 0.77 | 0.79 | 0.63 |
| MemAdapter | 45.8 | 42.6 | 2.39 | 1.11 | 0.02 | 1.73 | 1.16 | 1.99 |
| MemGate | 63.0 | 50.5 | 1.77 | 0.64 | 0.46 | 0.82 | 1.07 | 0.40 |
| Paired tasks | 517 | 517 | 517 | 517 | 517 | 517 | 517 | 514 |
| Denominator | 1466 | 517 | 517 | 517 | 517 | 517 | 517 | 514 |

## explicit_preference

| Method | Micro | Macro | Judge | FB | UPB | RII | LF | VG |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| QAMC | 82.2 | 71.3 | 1.18 | 0.19 | 0.55 | 0.30 | 0.67 | 0.35 |
| RP-Reasoner | 66.3 | 51.3 | 1.57 | 0.63 | 0.03 | 1.04 | 0.72 | 0.61 |
| Des2Gen | 71.8 | 58.1 | 1.43 | 0.75 | 0.04 | 0.86 | 0.63 | 0.70 |
| MemAdapter | 43.7 | 39.1 | 2.38 | 1.12 | 0.00 | 1.78 | 1.04 | 1.99 |
| MemGate | 57.5 | 48.4 | 1.76 | 0.92 | 0.08 | 1.08 | 0.99 | 0.56 |
| Paired tasks | 279 | 279 | 279 | 279 | 279 | 279 | 279 | 279 |
| Denominator | 833 | 279 | 279 | 279 | 279 | 279 | 279 | 279 |

## multi

| Method | Micro | Macro | Judge | FB | UPB | RII | LF | VG |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| QAMC | 84.5 | 61.7 | 1.19 | 0.28 | 0.50 | 0.39 | 0.57 | 0.34 |
| RP-Reasoner | 69.3 | 31.7 | 1.83 | 0.99 | 0.12 | 1.24 | 0.86 | 0.54 |
| Des2Gen | 70.8 | 35.2 | 1.78 | 0.91 | 0.19 | 1.26 | 0.77 | 0.77 |
| MemAdapter | 40.3 | 10.1 | 3.09 | 1.94 | 0.00 | 2.71 | 1.42 | 2.62 |
| MemGate | 61.7 | 28.2 | 2.13 | 1.19 | 0.30 | 1.32 | 1.18 | 0.44 |
| Paired tasks | 227 | 227 | 227 | 227 | 227 | 227 | 227 | 224 |
| Denominator | 1176 | 227 | 227 | 227 | 227 | 227 | 227 | 224 |

## implicit_preference

| Method | Micro | Macro | Judge | FB | UPB | RII | LF | VG |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| QAMC | 81.5 | 62.2 | 1.55 | 0.07 | 1.15 | 0.16 | 0.97 | 0.14 |
| RP-Reasoner | 75.4 | 60.1 | 1.41 | 0.43 | 0.33 | 0.74 | 0.89 | 0.37 |
| Des2Gen | 73.9 | 63.4 | 1.48 | 0.34 | 0.45 | 0.66 | 0.97 | 0.54 |
| MemAdapter | 48.5 | 46.6 | 2.41 | 1.11 | 0.05 | 1.68 | 1.30 | 2.00 |
| MemGate | 70.1 | 52.9 | 1.78 | 0.32 | 0.92 | 0.52 | 1.16 | 0.21 |
| Paired tasks | 238 | 238 | 238 | 238 | 238 | 238 | 238 | 235 |
| Denominator | 633 | 238 | 238 | 238 | 238 | 238 | 238 | 235 |

## single

| Method | Micro | Macro | Judge | FB | UPB | RII | LF | VG |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| QAMC | 71.4 | 71.4 | 1.48 | 0.02 | 1.08 | 0.11 | 0.99 | 0.19 |
| RP-Reasoner | 73.8 | 73.8 | 1.23 | 0.19 | 0.21 | 0.64 | 0.74 | 0.47 |
| Des2Gen | 80.3 | 80.3 | 1.20 | 0.28 | 0.26 | 0.38 | 0.81 | 0.52 |
| MemAdapter | 67.9 | 67.9 | 1.85 | 0.47 | 0.03 | 0.97 | 0.96 | 1.51 |
| MemGate | 67.9 | 67.9 | 1.48 | 0.21 | 0.60 | 0.43 | 0.99 | 0.36 |
| Paired tasks | 290 | 290 | 290 | 290 | 290 | 290 | 290 | 290 |
| Denominator | 290 | 290 | 290 | 290 | 290 | 290 | 290 | 290 |

[Protocol](PROTOCOL.md) · [All metric counts and coverage](RESULTS.json) · [Anonymous score rows](SCORES.json)
