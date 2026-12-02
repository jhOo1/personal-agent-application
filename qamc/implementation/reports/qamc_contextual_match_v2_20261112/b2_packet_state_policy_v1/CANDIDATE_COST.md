# Generation cost on the same tasks as the scores

The nominated candidate adds two full-memory readers on eligible packets. Earlier cost measurements of the four-call General-One parent do not include these calls. We matched the current generator's actual stage requests to the original first-draw receipts and charged each receipt once per task and stage for independent service. The comparator must have a graded answer on the identical task under both project Qwen templates. Each row below has complete generation usage. Scores count matched preference positions.

| Matched RPEval development panel | Method | Detailed | Figure 14 | Generation calls | Reported tokens |
|---|---|---:|---:|---:|---:|
| 148 tasks, 35 groups, 804 positions | QAMC candidate | 655 | 644 | 766 | 4,382,252 |
| Same 148 | Released MemAdapter adaptation | 345 | 396 | 444 | 4,231,119 |
| 132 tasks, 30 groups, 721 positions | QAMC candidate | 581 | 575 | 678 | 3,893,614 |
| Same 132 | RP-Reasoner reconstruction | 478 | 483 | 396 | 2,672,587 |

The candidate used 3.57% more reported tokens than MemAdapter and 45.69% more than reconstructed RP on their respective panels. The candidate and MemAdapter requests have the same frozen service reference. The historical RP generation requests name the same model alias but have a different service-configuration digest. Their answers were graded using the common Qwen evaluation protocol. A model alias and two configuration hashes alone cannot identify differences in the served weights. These comparisons measure whole systems at their observed inference budgets. They do not isolate the effect of routing at equal cost.

**Coverage.** All 148 jointly scored MemAdapter cases have complete cost traces. Of 149 jointly scored RP cases, 132 have all three RP stage origins verified in the formal generation archive. The remaining 17 lack a local IPE and MLE origin; 14 also lack a local Actor origin. These include histories of reuse. Their scores remain in the main 149-case comparison. We assign no costs to unverified origins. The two panels should not be pooled.

**Full QAMC assignment.** RPEval used 781 logical calls for 151 tasks, with 4,493,879 known tokens and one unknown usage. BenchPreS used 126 calls and 592,171 tokens on 31 letters. PersistBench used 172 calls and 917,082 tokens on 34 tasks. These are generation-side counts. The aggregate file also separates logical assignments from distinct physical receipts and reports input and output tokens per stage. Neither the assigned logical totals nor historical physical counts are a new bill. This replay used zero network calls.

[Aggregate counts](CANDIDATE_COST.json) · [Recompute from the restored private research checkout](candidate_cost.py) · [Original four-call parent comparison](../b2_rpe_released_memadapter_v1/INFERENCE_COST.md) · [Scores on the maximum paired panels](EXTERNAL.json)
