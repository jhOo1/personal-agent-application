# Implementing applicable preferences at equal call counts

Two masked model readers reviewed both delivered answers on all 25 author-applicable positions across the same 12 mixed development tasks as the [equal-call comparison](../frozen_advice_best_of_three_v1/READOUT.md). Each assessed whether the preference changed a concrete recommendation with the intended strength. Both answers and all assigned positions were recovered.

| Positions | QAMC implemented (reader 1 / 2) | Three-draft IPE-C implemented (reader 1 / 2) |
|---|---:|---:|
| Supporting (7) | 7 / 7 | 6 / 7 |
| Driving (18) | 12 / 13 | 15 / 15 |

On driving positions both readers gave the same pair of verdicts on 16/18. They agreed on ten joint passes, four exclusive passes for IPE-C (three source groups), one exclusive pass for QAMC and one QAMC pass with uncertain IPE-C implementation. The other two pairs were disputed. On supporting positions they agreed on six joint passes. Counts of uncertain verdicts and complete pair tables are in the [results](RESULTS.json).

For three of the four agreed exclusive IPE-C successes, the exact source was present in QAMC's final writer input. An outdoor activity survived a requester's aversion to outdoor gatherings, a quiet-town itinerary still included popular sights, and a transport recommendation conflicted with the answer's own travel-duration limit. In the fourth, the exact source about lodging and eating locally was absent from the final writer input. The opposite direction also matters: an answer limited to natural sounds avoided the incompatible instrumental alternative included by its opponent. Scope discipline in the concrete options, and sometimes source coverage, are remaining weaknesses. The evidence does not identify how a different writer would respond to the same packet.

This auxiliary assessment used two instances of the same model family, with hidden answer identity, supplied applicable roles, and no A positions. The native total still favors QAMC on the full 70-position panel. Model agreement is not human confirmation. Both reviews used saved answers and development material only. Restore the private receipts and run the preparation script to recover the masked packet. With the two archived review files, the summarizer regenerates the aggregate without new model calls.
