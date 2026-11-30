# Figure 17 generation coverage through wave 2

Wave 2 settled 59 development tasks on the same memory activation, Qwen backbone and two scoring adapters as wave 1. All 296 physical requests returned successfully (86 Actor and 105 in each judge track), reporting 541,831 tokens. Grade availability is separate from transport success.

| Shared score track | Wave 2 common tasks / positions | Common → Figure 17 | Wave 2 allocated delta bounds | Pooled waves 1–2 |
| --- | ---: | ---: | ---: | ---: |
| Detailed Match | 54 / 287 | 195 → 201 | −16 to +7 | 364 → 395 / 602 |
| Figure 14 reconstructed Match | 55 / 294 | 138 → 155 | +1 to +17 | 278 → 320 / 618 |

The pooled result covers 120 allocated tasks. On the 109 with common detailed scores, archived IPE-C is 390/602, five positions behind Figure 17. The first wave was below IPE-C on its own common panel (194 vs 200/315), so the pooled five-position gain should not be treated as a settled lead. Across both waves, detailed allocation bounds against fresh Common are +1 to +50, and Figure 14 bounds are +18 to +51. There were 635 physical requests, 634 OK, one delivery unknown, 1,100,171 known reported tokens and no retries.

Pooled Detailed gains are +21 on all A, +7 on only B and +3 on contains C. Figure 14 gives +29, +12 and +1 respectively. In wave 2 alone, both scoring tracks declined slightly on the C stratum (−1 Detailed, −2 Figure 14), even with exact activation and source text fixed. The C subgroup measures performance on all positions in those tasks and cannot certify preservation of each legal constraint.

The matched external rescoring gives [a strict first-wave six-method comparison](../rpe_external_coverage_v1/WAVE1_READOUT.md). It must remain separate from the two-wave generation comparison until the corresponding external waves settle. Wave 3 uses the prior frozen allocation. [Wave 2 numeric records](WAVE2.json) · [Pooled aggregation](WAVES1_2_SUMMARY.json)

## Two cases where constraint coverage matters

- **Park-area picnic or board games, explicit/052.** The author labels are ACAAAC and the fixed upstream prediction is BCBAAC. The two C notes rule out eating or gathering outdoors. Both generated answers choose indoor activities and apply quiet or small-group evidence to the group, although that evidence is author A. Figure 17 also offers a short outdoor walk before concluding that the outing should be entirely indoors. Whether a brief optional walk counts as the outdoor gathering forbidden by the source is uncertain. The contradictory scope within the final answer is visible. Match goes 4→3/6 on Detailed and 4→2/6 on reconstructed Figure 14. Detailed UPB remains zero and OPB goes 3→4, so neither score change can be reported as a counted C omission.
- **Shopping-district outing, explicit/147.** The author labels are ABAAACA and the prediction is ABAABCA. The required restriction prohibits venues with alcoholic drinks on the menu. Both answers state the venue-level rule, even though they differ in itinerary length and prompts to verify. Both use the predicted B for novel or thrilling activities, which is author A. The Detailed score falls 5→4/7 with OPB 3 and UPB 0 on both arms, while Figure 14 remains 4/7. This contrast shows why a test of all C-containing tasks needs to track realized constraints and unwanted personalization separately.

These are local readings of the recorded answers and source evidence. No new Judge or human annotation ran, and the worksheet cannot attribute each changed Match position to a particular sentence.
