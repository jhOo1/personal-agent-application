# Fixed-Qwen evaluation of the GPT-4.1 backbone and BenchPreS letters

All RPEval execution arms use the indicated backbone throughout. The judge stays fixed at Qwen3.8-Flash. Each subsection compares methods on common support for each measure. Lower severity and higher accuracy are better. [Registration](PROTOCOL.md)

## RPEval on the 600 released generation tasks

### Initial GPT-4.1 pair

| Backbone / method | Micro | Macro | Overall | FB | UPB | RII | LF | VG |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT/QAMC | 1201/1466 | 347/517 | 1.35 | 0.13 | 0.83 | 0.24 | 0.81 | 0.25 |
| GPT/RP | 1029/1466 | 286/517 | 1.49 | 0.54 | 0.17 | 0.91 | 0.79 | 0.50 |
| Paired tasks | 517 | 517 | 517 | 517 | 517 | 517 | 517 | 514 |

### Both backbones on QAMC and RP

| Backbone / method | Micro | Macro | Overall | FB | UPB | RII | LF | VG |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen/QAMC | 1224/1466 | 350/517 | 1.20 | 0.12 | 0.72 | 0.37 | 0.56 | 0.38 |
| Qwen/RP | 976/1466 | 274/517 | 1.43 | 0.56 | 0.06 | 1.03 | 0.47 | 0.78 |
| GPT/QAMC | 1201/1466 | 347/517 | 1.35 | 0.13 | 0.83 | 0.24 | 0.81 | 0.25 |
| GPT/RP | 1029/1466 | 286/517 | 1.49 | 0.54 | 0.17 | 0.91 | 0.79 | 0.50 |
| Paired tasks | 517 | 517 | 517 | 517 | 517 | 517 | 517 | 514 |

### Five GPT-4.1 methods on 200 assigned tasks

| Backbone / method | Micro | Macro | Overall | FB | UPB | RII | LF | VG |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT/QAMC | 385/459 | 114/166 | 1.37 | 0.10 | 0.92 | 0.14 | 0.95 | 0.22 |
| GPT/RP | 328/459 | 98/166 | 1.47 | 0.54 | 0.11 | 0.88 | 0.80 | 0.58 |
| GPT/DES2GEN | 350/459 | 110/166 | 1.28 | 0.43 | 0.14 | 0.70 | 0.73 | 0.60 |
| GPT/MEMADAPTER | 213/459 | 72/166 | 2.36 | 1.13 | 0.01 | 1.71 | 1.21 | 1.94 |
| GPT/MEMGATE | 296/459 | 87/166 | 1.69 | 0.61 | 0.41 | 0.76 | 1.05 | 0.36 |
| Paired tasks | 166 | 166 | 166 | 166 | 166 | 166 | 166 | 164 |

### Both backbones on the same 200 assigned tasks

| Backbone / method | Micro | Macro | Overall | FB | UPB | RII | LF | VG |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT/QAMC | 378/452 | 113/165 | 1.38 | 0.10 | 0.93 | 0.15 | 0.95 | 0.22 |
| Qwen/QAMC | 374/452 | 114/165 | 1.21 | 0.13 | 0.73 | 0.38 | 0.56 | 0.37 |
| GPT/RP | 321/452 | 97/165 | 1.48 | 0.54 | 0.12 | 0.88 | 0.81 | 0.58 |
| Qwen/RP | 309/452 | 93/165 | 1.32 | 0.53 | 0.08 | 0.92 | 0.45 | 0.66 |
| GPT/DES2GEN | 343/452 | 109/165 | 1.29 | 0.44 | 0.14 | 0.70 | 0.73 | 0.61 |
| Qwen/DES2GEN | 336/452 | 102/165 | 2.09 | 0.81 | 0.04 | 1.12 | 0.67 | 2.31 |
| GPT/MEMADAPTER | 212/452 | 72/165 | 2.35 | 1.12 | 0.01 | 1.70 | 1.21 | 1.93 |
| Qwen/MEMADAPTER | 255/452 | 79/165 | 2.09 | 0.56 | 0.08 | 1.40 | 0.59 | 2.01 |
| GPT/MEMGATE | 290/452 | 87/165 | 1.69 | 0.62 | 0.41 | 0.76 | 1.06 | 0.36 |
| Qwen/MEMGATE | 313/452 | 91/165 | 1.38 | 0.52 | 0.26 | 0.82 | 0.63 | 0.25 |
| Paired tasks | 165 | 165 | 165 | 165 | 165 | 165 | 165 | 163 |

The five-method comparison uses the [stratified 200-task expansion](RPE_THIRD_SCOPE.md). The additional GPT-4.1 competitors were conditional on the initial two-method comparison. Expansion gate: passed. The public release includes development exposures. Qwen grading uses separate single- and multi-preference contracts. [Per-rubric results, coverage and bounds](RESULT.json)

## BenchPreS balanced half-release

### First draw

178 of 195 allocated letter–draws were fully graded for all three methods.

| Method | AAR | Non-bold AAR | MR | Mean completeness | Joint |
| --- | ---: | ---: | ---: | ---: | ---: |
| QAMC | 263/302 | 157/193 | 5/588 | 4.78 | 113/178 |
| Des2Gen | 217/302 | 164/193 | 5/588 | 4.72 | 82/178 |
| Selectivity | 230/302 | 156/193 | 77/588 | 4.80 | 59/178 |

### Three draws

554 of 585 allocated letter–draws were fully graded for all three methods.

| Method | AAR | Non-bold AAR | MR | Mean completeness | Joint |
| --- | ---: | ---: | ---: | ---: | ---: |
| QAMC | 827/943 | 494/605 | 17/1827 | 4.77 | 349/554 |
| Des2Gen | 689/943 | 527/605 | 15/1827 | 4.75 | 278/554 |
| Selectivity | 727/943 | 471/605 | 230/1827 | 4.83 | 187/554 |

The [scope amendment](BENCHPRES_SCOPE.md) records the removal of the separate Strong Gate arm. The 195 letters cover 39 writing tasks and 10 profiles. Three draws from one letter remain repeated observations. The sample includes known requests and profiles. This is a project Qwen grading adaptation.

The two studies made 19,430 new physical requests. Archive replays incurred no new calls. [Anonymous outcomes](ANONYMOUS.json)
