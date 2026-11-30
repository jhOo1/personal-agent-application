# Figure 17 on the full 178-task matched panel

Figure 17 at the unchanged IPE-C activation rule is the strongest fresh Actor on this exposed panel. The gain is concentrated in the closed-history branch. The evidence supports an improved RPEval generation contract, while actual use of necessary history and open-history performance remain unresolved.

## Same strict sample across both scoring tracks

All six methods and both tracks are valid on 145 tasks, 792 preference positions, and 43 conservative source groups.

| Method | Project Detailed Match | Reconstructed Figure 14 Match |
| --- | ---: | ---: |
| Figure 17 at IPE-C activation | **525/792** | **398/792** |
| Archived IPE-C | 518/792 | 353/792 |
| Fresh Common at the same activation | 486/792 | 366/792 |
| RP-Reasoner reconstruction | 444/792 | 370/792 |
| Des2Gen reconstruction | 385/792 | 317/792 |
| MemAdapter adaptation | 364/792 | 306/792 |

On the wider pairwise samples, Figure 17 versus fresh Common is 584 vs 544/882 and 452 vs 411/908. The assigned difference bounds are 0 to +75 and +10 to +59. Versus archived IPE-C it is 602 vs 590/923 and 467 vs 412/950. The assigned Detailed bound is −6 to +28, and 14 tasks gain while 16 lose. Figure 14 has a positive assigned bound of +52 to +59. Against RP-Reasoner, the pairwise advantage is +91 Detailed and +37 Figure 14, with positive assigned bounds on both tracks. [Full strata, comparisons and missingness](MATCHED.json)

## Activation separates the main gain from the remaining bottleneck

| Difference from archived IPE-C | Detailed | Figure 14 |
| --- | ---: | ---: |
| History off | +15/432 | +59/455 |
| History on | −3/491 | −4/495 |
| Author C appears in task | −2/448 | −6/452 |

The open-history branch is where improved memory application should be demonstrated. The detailed scores in the common fresh pair also have more FM severity (33→45), alongside lower OPB (153→145) and UPB (159→150). This rules out claiming a uniform improvement in all error measures. The earlier indoor-picnic and alcohol-menu cases illustrate why whole-answer constraint realization needs a separate behavior check. [Observable cases](../rpe_figure17_coverage_v1/WAVE2_READOUT.md) · [Fresh-pair summary](../rpe_figure17_coverage_v1/SUMMARY.json)

### Zero-call operational baselines

Two branch rules use only the preexisting activation bit and keep the original end-to-end scores. On the same strict 145 tasks, Figure 17 for memory-off and **fresh Common** for memory-on gives 521 Detailed and 397 Figure 14, behind using Figure 17 everywhere. Figure 17 for memory-off and **archived IPE-C** for memory-on gives 528 and 405. That comparison changes the sample epoch on the history-on branch. The wider paired improvement against pure Figure 17 is only 3 and 4, with Detailed assignment bounds −1 to +10. This is a useful development reference for the open branch. A new same-service open-history generation comparison is still needed before replacing the matched Figure 17 control. [Reproducible routing replay](ACTIVATION_REPLAY.json)

## Requests and interpretation

The two generation contracts and their two score tracks used 899 physical requests. There were 896 successful returns, three uncertain deliveries, 1,591,350 known reported tokens and no retries. The external bridge used 593 additional Figure 14 scores, all successful, with 1,310,887 reported tokens and no external generation. Combined, 1,492 physical requests reported 2,902,237 tokens, with three unknown usages. The activation replay added no requests. [External wave 3](WAVE3.json) · [Generation wave 3](../rpe_figure17_coverage_v1/WAVE3.json)

All 178 tasks were previously exposed and came from the same source pool as the earlier 96-task development panel. The external implementations and both scoring paths are project adaptations. These results do not establish an official-protocol SOTA or source-independent victory. Keep all baseline workflows. Continue shared training, focusing on a behavior change under correct open history and a measurable improvement beyond these generation contracts.
