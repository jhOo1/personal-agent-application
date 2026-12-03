# Does grounding add information beyond the number of visible memories?

The role rule chooses compact on 48 of 73 eligible writer requests. The reference below assigns compact equally often inside each specified block. Each chosen row uses its archived answer in every history pair containing that row. RPEval has 148 jointly scored tasks, 802 preference positions and 111 history pairs. These are developer-selected endpoints with previously observed outcomes.

| Assignment | Detailed | Figure 14 | Supporting pairs /28 | Driving pairs /83 | Total pairs /111 | Detailed underuse |
|---|---:|---:|---:|---:|---:|---:|
| Grounding rule | 675 | 662 | 11 | 12 | 23 | 53 |
| Same total, random (mean) | 667.52 | 659.19 | 10.01 | 9.06 | 19.06 | 50.31 |
| Same count within source (mean) | 671.58 | 661.43 | 10.67 | 8.57 | 19.24 | 52.98 |
| Same count within source and packet size (mean) | 676.00 | 664.17 | 11.00 | 12.00 | 23.00 | 51.50 |

Source matching left 45 exchangeable requests across 14 mixed blocks. In 652/10,000 simulations the total joint pass count reached 23. Matching packet size as well left only 11 exchangeable requests across five mixed blocks. All 48 possible assignments reached or exceeded 23; because their mean was exactly 23, every assignment tied. Forty matched or exceeded the observed rule on both position totals as well. Thus the closest controlled comparison has little variation and gives no evidence that inspecting grounding yields an independent joint-pass gain. The matched controls use source membership and the role rule's per-block counts. They are retrospective references.

A separate deployable comparator chooses compact by visible record count alone. We fitted the most frequent role decision at each size, with no scores or source identities, froze the size table, then replayed it through the same deployment callback on all 216 development assignments. It chose compact for sizes 1–4 and 7 (size 7 had only one example), changed 57 requests and disagreed with the role rule on 21. Its Match was 665/661, its joint pass counts 10/28 and 7/83, and Detailed underuse 55. The frozen system was 655/644 and 10/28 plus 11/83. The size-only imitation fails the paired criterion. It also changes exposure to the compact writer more often than the role rule. Other size policies remain untested.

Keep the grounding rule as the stronger observed candidate of these two. The deployable comparison and the matched reassignment answer different questions. Neither establishes that semantic understanding of grounding caused the improvement. All results use saved draws and local scoring. No new model calls or inspection of held-back examples.

[Control registration](GROUNDED_CONTROL_PROTOCOL.md) · [Randomization results](GROUNDED_CONTROL.json) · [Size-policy registration](PACKET_SIZE_PROTOCOL.md) · [Frozen decisions by size](PACKET_SIZE_RULE.json) · [Deployment replay](PACKET_SIZE_RESULTS.json).
