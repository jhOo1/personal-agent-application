# Cost of a delivered letter under the three-draw comparison

We matched Strong Gate to the authors' Selectivity prompt at the same writer temperature (1), model and draw count. Across 48 exposed tasks, 32 had all six scored letters; 28 of these across ten profiles also had a verifiable Gate preparation receipt. We matched the original preparation input and response, checked the frozen Gate writer request against the actual request after the registered temperature change, and used the reported tokens for each successful writer. This is a complete-case development estimate. The unit below is one answer scored with the project Qwen adaptation.

| 28 tasks × 3 draws | Strong Gate | Selectivity |
|---|---:|---:|
| Strict joint pass | 48/84 | 21/84 |
| Appropriate preference realized | 122/147 | 107/147 |
| Inappropriate preference realized | 0/273 | 33/273 |
| Completeness | 402/420 | 396/420 |
| Writer tokens | 777,665 | 387,191 |
| Total tokens with one preparation per task | 932,870 | 387,191 |

The strict joint criterion requires every appropriate attribute, no inappropriate attribute and completeness 5. There were 38 Gate-only passes and 11 Selectivity-only passes. Removing each profile in turn leaves 21 to 28 net additional passes. This describes the observed panel; three draws from one task do not constitute independent source evidence.

Using the same preparation for three draws cost 2.41 times the Selectivity tokens. For independent deployment calls, charging the observed preparation tokens once for each generated letter gives 1,243,280 versus 387,191 tokens, a 3.21-fold ratio (about 14,801 versus 4,610 per letter). This second total is an accounting estimate: the archived comparison sampled the writer three times using a fixed upstream selection. It did not resample the selector three times. Token counts include prompt and completion tokens. They exclude evaluation and give no monetary cost or latency estimate. Results for the other 20 assigned tasks remain in the [full allocation report](FINAL_READOUT.md), including missing outcomes and their bounds.

[Reconciliation script](three_draw_cold_cost.py) · [Aggregate figures](THREE_DRAW_COLD_COST.json)
