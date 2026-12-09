# Exposure gains and fixed-draft compatibility

The fixed-writer RPEval study paired a history with a driving preference and an all-ignore history for the same request. The exposure contrast changes the memory seen by the applicable-side writer. It compares KEEP and EMPTY under the applicable history. The compatibility contrast holds each delivered draft fixed and tests it under the ignore partner as well. Each pass requires full Match under both project Qwen templates.

| Development slice | Paired histories | KEEP-only own-history passes | Own-history KEEP wins with a shared draft | Pairs with all four verdicts |
| --- | ---: | ---: | ---: | ---: |
| Discovery | 15 | 15 | 11 | 0 |
| Same discovery sources | 27 | 0 | 0 | 3 |
| Other sources | 44 | 1 | 1 | 1 |
| Total | 86 | 16 | 12 | 4 |

Among the 16 own-history KEEP wins, 12 KEEP drafts also passed the ignore partner and four failed it. The cross-grading plan resolves the shared-answer endpoint efficiently. An own-history failure suffices to rule out a shared answer. A missing cross grade remains unknown when asking whether a draft passes on that history alone. Of 86 pairs, the KEEP cross verdict is known on 20 and the EMPTY cross verdict on four. These counts include exact draft reuse with matching grade evidence. In three of the four complete pairs the arms used the same delivery.

A strict preference-fit reversal means one answer passes alone under one history and the other passes alone under the second history. The fixed-writer exposure archive permits zero to five such reversals. Four depend on whether a sampled EMPTY draft with a known own-history failure would pass the ignore history; the fifth also has an unresolved KEEP delivery. These are logical limits on the archived pair count. The development pairs reuse task and history assignments.

A separate archived crossover holds Qwen writer and task family fixed and pairs two histories with applicable preferences. Both own-history drafts passed by enrollment and all cross grades are available. One of six eligible pairs renders the same exact grading requests for each fixed answer under both histories. Among the five eligible pairs with changed grading requests on both templates, three have a shared draft and two exhibit a strict reversal. The weekly family menu is one of the reversal cases: the simplicity- and variety-oriented answers each satisfy their own history and each miss an applicable consideration under the other. This selected check establishes that both patterns can occur under applicable histories. Their rates on a new cohort remain unknown.

No additional generation or grading was needed for this analysis. The anonymous replay checks both archive linkage and the prior joint-endpoint verdicts. The independent travel-opponent check uses different writers and remains separate.

[Recompute the archive cross-coverage](crossed_exposure.py) · [Machine-readable counts](CROSSED_EXPOSURE.json) · [Existing shared-answer analysis](ALL_PAIR_TRANSFER.md) · [Complete crossover for applicable histories](../applicable_pair_crossover_v1/READOUT.md) · [Travel-opponent comparison](../travel_opponent_trace_v1/CROSSED.json)

[Exact grade-request identity audit for the six applicable pairs](../applicable_pair_crossover_v1/FRAME_IDENTITY.json) · [Offline reproduction](../applicable_pair_crossover_v1/frame_identity.py)
