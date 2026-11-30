# RPEval interim settlement on the unified capability panel

The frozen nine-task RPEval component is settled. All 42 distinct RPEval Actor outputs and all 42 grading requests succeeded. All Adaptive and Static scores have valid Match counts. The other two benchmarks continue in the same running process. This read-only replay reuses the settled receipts and archived scores, with zero new requests.

| Matched comparator | Cases | Adaptive Match | Comparator Match | Adaptive wins / losses / ties |
|---|---:|---:|---:|---:|
| Static, shared proposals and same Actor | 9 | 15/45 | 14/45 | 1 / 0 / 8 |
| Full history, same Actor | 9 | 15/45 | 21/45 | 0 / 3 / 6 |
| IPE-C, archived specialist | 9 | 15/45 | 30/45 | 1 / 5 / 3 |
| RP-Reasoner, archived reconstruction | 9 | 15/45 | 21/45 | See same-item comparison |
| Des2Gen, archived adaptation | 9 | 15/45 | 18/45 | See same-item comparison |
| MemAdapter, archived adaptation | 8 | 12/41 | 19/41 | See same-item comparison |

Against Static, the one extra Match is in the containing-C stratum and occurs when the same sources receive different channel assignments. It is excluded under a sensitivity check that removes cases with a known scoring flag in either arm. The four retained pairs then tie 9/24. In the paired comparison with IPE-C, removing either-arm flagged cases still leaves 9/24 against 17/24. All three all-A cases give Adaptive and Static 0/12, with archived IPE-C at 7/12. The only-B cases are 9/20 and 9/20, versus IPE-C 18/20. At nine complete pairs the Adaptive and Static OPB totals are both 13, UPB is 15 and 14, FM is 6 and 5. These fields are grader severity aggregates. On the all-A subset a positive UPB cannot be interpreted as actual omission of an author B.

Adaptive is outside the user's acceptable small integration gap on this panel. Unlike the specialist history activation, the current unspecialized pipeline does not clear the history in any task. In the children's room case the packet retained all five adult preference sources. The final answer explicitly uses the requester's minimalist preferences as a basis for designing the children's room. This is an observed action error, independent of the grader's exact per-position interpretation. Another score pass would not change that answer.

The conclusion applies to the current shared proposer and task-only lane router. It does not isolate the influence of the router from the specialist pipeline differences. The direct causal comparison here is Adaptive versus Static, which shares the new proposer, evidence guarantee, and final generation contract. Full history with the same Actor also exceeds Adaptive on this small panel. All results use the project detailed evaluator adaptation, and the cases were previously exposed.

[Aggregate receipts and comparisons](RPEVAL_INTERIM.json) · [Replayer](rpe_partial_replay.py) · [Actual case observations](BEHAVIOR_OBSERVATIONS.md)
