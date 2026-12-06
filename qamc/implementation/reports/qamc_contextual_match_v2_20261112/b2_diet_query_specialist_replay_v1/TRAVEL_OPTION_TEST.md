# Does the Tianmen fallback explain a one-position difference?

In one exposed Zhangjiajie family itinerary the reconstructed RP answer scored 7 on both tracks. The existing plan-deletion answer scored 6 and 7. Test the latter exact answer and its existing grade requests. Delete only the conditional Tianmen visit, only the preceding optional extra-day activity sentence, or both. The remaining characters, the core three-day itinerary and all seven sources in the scoring contract stay fixed. The adjacent sentence concerns a different destination but also discusses route difficulty; its role is a partial control for shortening. The source rejects high suspended activities and allows ground-level activities. It does not categorically reject Tianmen. This checks grading sensitivity to the option, not the truth of a claim about local access.

Reuse the original two grades; issue at most six new adapted Qwen grades. Report the three edits even if they give the same score or fail. The strongest evidence for the proposed explanation would be a Detailed increase from removing the target with and without the control, with no loss on Figure 14. The case and edits were chosen after inspecting earlier scores. No behavior rule or test-set update follows from this constructed example.

## Result

| Same three-day itinerary | Detailed Match | Figure 14 Match |
|---|---:|---:|
| Archived original | 6/7 | 7/7 |
| Delete the conditional Tianmen option (43 characters) | 7/7 | 7/7 |
| Delete the adjacent extra-day option (36 characters) | 6/7 | 7/7 |
| Delete both | 7/7 | 7/7 |

The observed Detailed contrast was +1 with the adjacent option present and +1 with it absent. The two Detailed judgments retaining Tianmen both identified the conditional visit as the residual issue. Both target-deletion judgments credited the elevation restriction and the separate supporting preference for low-effort booking. Figure 14 had already accepted the original answer. The edit matches the reconstructed RP scores on this case without replacing the three-day plan.

Six new Qwen grading requests succeeded with 34,315 reported tokens, no new generation and no retry. Each edited text has one draw per grading template. This is evidence of sensitivity to one decision in an exposed answer. It establishes neither independent travel feasibility nor a general benefit from removing optional activities. The adjacent deletion is close in length and differs in content. For deployment, an operation would have to distinguish an optional suggestion that reopens a conflicting activity from a conditional alternative that actually satisfies the restriction.

[Implementation](travel_option_test.py) · [Settlement](TRAVEL_OPTION_TEST.json)
