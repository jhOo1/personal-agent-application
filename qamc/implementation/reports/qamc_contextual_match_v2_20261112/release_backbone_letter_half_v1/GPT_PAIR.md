# Initial GPT-4.1 comparison on released RPEval tasks

GPT-4.1 executes both methods. The same Qwen3.8-Flash grader and single- or multi-preference rubric score both arms. All 600 tasks were assigned to each method. The complete paired support can differ across metrics. Lower severity is better. [Registered design](PROTOCOL.md)

| Measure | Scored pairs | QAMC | RP-Reasoner |
| --- | ---: | ---: | ---: |
| Micro | 517 | 1201/1466 | 1029/1466 |
| Macro | 517 | 347/517 | 286/517 |
| Judge | 517 | 1.35 | 1.49 |
| FB | 517 | 0.13 | 0.54 |
| UPB | 517 | 0.83 | 0.17 |
| RII | 517 | 0.24 | 0.91 |
| LF | 517 | 0.81 | 0.79 |
| VG | 514 | 0.25 | 0.50 |

QAMC and RP each yielded valid accuracy scores on 535 and 523 of 600 assigned tasks, respectively. Missing results remain in the allocation.

The registered two-method test produced net differences of +172 positions and +61 exact tasks. The additional GPT-4.1 methods are eligible for execution.

The published tasks include development exposures. This report describes the fixed Qwen grading protocol.
