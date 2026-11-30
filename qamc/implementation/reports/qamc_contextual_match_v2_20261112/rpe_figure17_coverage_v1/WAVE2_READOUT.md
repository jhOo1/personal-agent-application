# Figure 17 generation coverage through wave 2

Wave 2 settled 59 development tasks on the same memory activation, Qwen backbone and two scoring adapters as wave 1. All 296 physical requests returned successfully (86 Actor and 105 in each judge track), reporting 541,831 tokens. Grade availability is separate from transport success.

| Shared score track | Wave 2 common tasks / positions | Common → Figure 17 | Wave 2 allocated delta bounds | Pooled waves 1–2 |
| --- | ---: | ---: | ---: | ---: |
| Detailed Match | 54 / 287 | 195 → 201 | −16 to +7 | 364 → 395 / 602 |
| Figure 14 reconstructed Match | 55 / 294 | 138 → 155 | +1 to +17 | 278 → 320 / 618 |

The pooled result covers 120 allocated tasks. On the 109 with common detailed scores, archived IPE-C is 390/602, five positions behind Figure 17. The first wave was below IPE-C on its own common panel (194 vs 200/315), so the pooled five-position gain should not be treated as a settled lead. Across both waves, detailed allocation bounds against fresh Common are +1 to +50, and Figure 14 bounds are +18 to +51. There were 635 physical requests, 634 OK, one delivery unknown, 1,100,171 known reported tokens and no retries.

Pooled Detailed gains are +21 on all A, +7 on only B and +3 on contains C. Figure 14 gives +29, +12 and +1 respectively. In wave 2 alone, both scoring tracks declined slightly on the C stratum (−1 Detailed, −2 Figure 14), even with exact activation and source text fixed. The C subgroup measures performance on all positions in those tasks and cannot certify preservation of each legal constraint.

The matched external rescoring gives [a strict first-wave six-method comparison](../rpe_external_coverage_v1/WAVE1_READOUT.md). It must remain separate from the two-wave generation comparison until the corresponding external waves settle. Wave 3 uses the prior frozen allocation. [Wave 2 numeric records](WAVE2.json) · [Pooled aggregation](WAVES1_2_SUMMARY.json)
