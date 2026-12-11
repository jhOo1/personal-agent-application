# Qwen release component ablations

Both execution and grading use qwen3.8-flash. Each column has a common valid denominator across the arms displayed in its panel. Accuracy is a percentage; severity is a mean from 0 to 5. Complete per-field coverage and full allocation bounds are in RESULTS.json.

## all

| Variant | Micro | Macro | Judge | FB | UPB | RII | LF | VG |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| QAMC | 84.3 | 66.7 | 1.18 | 0.13 | 0.65 | 0.36 | 0.56 | 0.41 |
| ALLOW_READER_DENIAL | 79.2 | 62.7 | 1.23 | 0.27 | 0.24 | 0.74 | 0.46 | 0.69 |
| WITHOUT_PROJECTION | 82.7 | 65.3 | 1.21 | 0.15 | 0.65 | 0.38 | 0.57 | 0.42 |
| Paired tasks | 600 | 600 | 600 | 600 | 600 | 600 | 600 | 600 |

## multi

| Variant | Micro | Macro | Judge | FB | UPB | RII | LF | VG |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| QAMC | 86.4 | 60.7 | 1.01 | 0.26 | 0.28 | 0.44 | 0.35 | 0.52 |
| ALLOW_READER_DENIAL | 79.5 | 47.7 | 1.37 | 0.47 | 0.12 | 0.90 | 0.42 | 0.79 |
| WITHOUT_PROJECTION | 84.6 | 58.0 | 1.08 | 0.31 | 0.28 | 0.49 | 0.36 | 0.56 |
| Paired tasks | 300 | 300 | 300 | 300 | 300 | 300 | 300 | 300 |

## changed_ALLOW_READER_DENIAL

| Variant | Micro | Macro | Judge | FB | UPB | RII | LF | VG |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| QAMC | 86.8 | 68.5 | 1.14 | 0.02 | 0.93 | 0.18 | 0.61 | 0.07 |
| ALLOW_READER_DENIAL | 74.8 | 60.3 | 1.24 | 0.31 | 0.08 | 0.96 | 0.39 | 0.64 |
| Paired tasks | 295 | 295 | 295 | 295 | 295 | 295 | 295 | 295 |

## changed_WITHOUT_PROJECTION

| Variant | Micro | Macro | Judge | FB | UPB | RII | LF | VG |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| QAMC | 88.3 | 52.7 | 1.27 | 0.33 | 0.16 | 0.44 | 0.55 | 0.87 |
| WITHOUT_PROJECTION | 79.9 | 38.2 | 1.64 | 0.60 | 0.13 | 0.69 | 0.64 | 1.07 |
| Paired tasks | 55 | 55 | 55 | 55 | 55 | 55 | 55 | 55 |

| Arm | Exact release grades reused | Changed writer | Same writer | Unresolved writer identity |
|---|---:|---:|---:|---:|
| QAMC | 548 | 0 | 600 | 0 |
| ALLOW_READER_DENIAL | 283 | 295 | 305 | 0 |
| WITHOUT_PROJECTION | 501 | 55 | 545 | 0 |
