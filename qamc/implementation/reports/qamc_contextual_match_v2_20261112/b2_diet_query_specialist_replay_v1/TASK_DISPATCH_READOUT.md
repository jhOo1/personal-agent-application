# A recommendation-request dispatcher recovers the specialist scores

On the original 216 exposed tasks the registered predicate sent 145/151 RPEval tasks to the specialist and none of 31 BenchPreS or 34 PersistBench tasks. The other six RPEval tasks kept grounding-conditioned QAMC. On this inventory the predicate therefore almost separates the benchmarks. Retain it as a deployable architecture with injected services and a performance comparator. This result gives weak evidence for task adaptation within a benchmark.

| RPEval method, same 145 scored tasks | Detailed /787 | Figure 14 /787 | Both histories pass, supporting /28 | Both histories pass, driving /78 |
|---|---:|---:|---:|---:|
| Registered dispatch | 672 | 671 | 16 | 19 |
| Always use specialist | 672 | 671 | 16 | 19 |
| Grounding-conditioned QAMC | 668 | 655 | 11 | 10 |
| Query only | 659 | 655 | 17 | 4 |
| Reconstructed RP-Reasoner | 524 | 528 | 3 | 5 |
| Released MemAdapter implementation | 340 | 391 | 2 | 1 |

Selection uses current task text and fields, then validated IPE ranks. Of the 145 routed assignments, 76 used the task-only writer, five fell back to native open-history generation, 55 used compact generation on a nonempty packet without deletion, and nine used count-matched deletion. The 145 tasks routed and the 145 jointly scored are separately defined denominators. The two unaltered benchmark paths reuse their previous answers and scoring. No new model requests.

The integration rebuilds the exact Qwen writer request from a prepared packet. It matched all 67 archived nonempty specialist requests, including those outside the top-level route. The comparison replay injects archived rankings and prepared packets and substitutes branch markers for delivered text when checking the schedule. It then reuses the selected endpoint's existing grades. It has not replayed the entire cold pipeline with a fresh service draw or demonstrated equality of every final text across methods. The component callbacks for native generation, evidence preparation and unified generation must be supplied by the caller. No sealed or reserved assignments were used.

[Registered design](TASK_DISPATCH_PROTOCOL.md) · [Dispatcher and writer](task_dispatch.py) · [Replay](task_dispatch_replay.py) · [Complete aggregates](TASK_DISPATCH_RESULTS.json).
