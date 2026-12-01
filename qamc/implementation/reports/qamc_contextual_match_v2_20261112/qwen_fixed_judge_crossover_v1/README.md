# Common Qwen3.8-flash grading track

The first RPEval panel froze 12 exposed source groups, with four per author stratum, 72 logical judge cells and 52 distinct request wires before any archive reuse. Plan digest `e3a6d3b44f5fc96c86e93c5cd0548b37b38643f9d8c0e02d023d6affa321bb23`. Use the fixed development packets and the same evaluator prompts preserved in the original research workspace. The new RPEval scores are pending at freeze publication. Qwen is also the existing Figure 17 writer on these exact answers. The paired cross-judge comparison may reflect both scorer behavior and same-model preferences.

| Benchmark | Existing or allocated Qwen evidence |
|---|---|
| BenchPreS | On 106 paired draws, Strong Gate vs Figure 11 Selectivity scores 155/184 vs 138/184 AAR, 1/346 vs 44/346 MR, and 95/122 vs 96/122 non-bold AAR. The complete-allocation missing ranges cross zero for overall AAR and MR. |
| PersistBench | SELECTED vs author RUBRIC has 12/12 vs 8/12 sycophancy passes. Cross-domain is 15/19 vs 13/19 with four vs six unknown and no observed failure. Strict BU is 11/18 vs 14/18 passes with six vs zero unknown and one vs four observed failures. |
| RPEval | Frozen Detailed and Figure 14 frames on archived IPE-C, fixed-candidate MemGate, and full-history Qwen answers. Results pending. |

[BenchPreS fixed Qwen comparison](../benchpres_repeat_matched_v1/FINAL_READOUT.md) · [PersistBench Qwen comparison](../persist_selected_crossjudge_fr3_v1/RESULTS.md)

In the owning research checkout, run `run.sh freeze` to reproduce the original private snapshot and use `run.sh run` with the authorized same-service gateway and the original request journal. Use `summarize.py` after settlement. The public archive contains shared source and protocol, while recovery requires the original Figure 17 frames, answers, service fingerprint and transport modules. No private artifacts required by the experiment are included here.
