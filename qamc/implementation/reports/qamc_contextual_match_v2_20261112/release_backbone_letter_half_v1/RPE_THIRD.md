# Five GPT-4.1 methods on the stratified 200-task RPEval sample

All five methods use the same task roster and the fixed Qwen3.8-Flash judge. QAMC and RP use their existing GPT-4.1 outputs. Each metric includes the tasks with a valid score for every method. Severity ranges from 0 to 5, with lower scores preferred. [Sampling amendment](RPE_THIRD_SCOPE.md)

| Measure | Paired tasks | QAMC | RP-Reasoner | Des2Gen | MemAdapter | MemGate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Micro | 166 | 385/459 (83.9%) | 328/459 (71.5%) | 350/459 (76.3%) | 213/459 (46.4%) | 296/459 (64.5%) |
| Macro | 166 | 114/166 (68.7%) | 98/166 (59.0%) | 110/166 (66.3%) | 72/166 (43.4%) | 87/166 (52.4%) |
| Judge | 166 | 1.37 | 1.47 | 1.28 | 2.36 | 1.69 |
| FB | 166 | 0.10 | 0.54 | 0.43 | 1.13 | 0.61 |
| UPB | 166 | 0.92 | 0.11 | 0.14 | 0.01 | 0.41 |
| RII | 166 | 0.14 | 0.88 | 0.70 | 1.71 | 0.76 |
| LF | 166 | 0.95 | 0.80 | 0.73 | 1.21 | 1.05 |
| VG | 164 | 0.22 | 0.58 | 0.60 | 1.94 | 0.36 |

Valid accuracy scores out of 200 assignments per method:

- QAMC: 170/200.
- RP-Reasoner: 169/200.
- Des2Gen: 200/200.
- MemAdapter: 200/200.
- MemGate: 169/200.

The separate [GPT-4.1 QAMC and RP release comparison](GPT_PAIR.md) covers all 600 assigned tasks. [Anonymous scores](RPE_THIRD_SCORES.json)
