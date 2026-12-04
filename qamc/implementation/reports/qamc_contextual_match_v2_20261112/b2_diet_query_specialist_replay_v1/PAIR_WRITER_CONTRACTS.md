# Which writer produced the gains on the same-task history pairs?

RPEval entries below describe the historical mixed-grader archive. For the corrected Qwen comparison and its scope see the [scoring correction](JUDGE_IDENTITY_CORRECTION.md).

On the frozen 151-task RPEval development roster, we reconstructed the terminal model request by running the deployed QAMC-P entry with its archived upstream responses. We matched the entire native empty request, including prompt, decoding and token budget. For packet writers we decoded the actual user message and checked for nonempty history. We then joined these observations to the [original pair outcomes](ANCHOR_HISTORY_PAIRS.md). Every pair requires the same task, facts and current context, different histories, and perfect Match for both histories on both scoring tracks. No new generation or scoring.

| Applicable-side history | Writer on ignore side / applicable side | Pairs | QAMC-P passes | Empty Figure 17 passes |
|---|---|---:|---:|---:|
| Supporting only | Native empty / native empty | 24 | 14 | 14 |
| Supporting only | Native empty / other native | 1 | 0 | 0 |
| Supporting only | Native empty / packet with history | 3 | 2 | 3 |
| Contains driving | Native empty / native empty | 8 | 2 | 2 |
| Contains driving | Native empty / other native | 5 | 0 | 0 |
| Contains driving | Native empty / packet with history | 66 | 18 | 2 |
| Contains driving | Packet with history / packet with history | 7 | 0 | 0 |

All 16 extra successes fall in the same transition: the Figure 17 task-only request on the ignore side and a different writer consuming a structured history packet on the applicable side. The empty comparator passed the ignore side in every extra success. The 66 pairs include 50 ties, and the gains cover 12 distinct applicable tasks. The only loss on supporting-only histories came from the same transition. These groups are defined by observed route execution, so direct comparisons between rows are descriptive. A packet's presence records exposure; only final grades establish a scored outcome.

The strongest supported claim is a benefit of the deployed **joint change of writer and supplied evidence** on these exposed tasks. The present pairs do not identify how much comes from the task plan, the new writing instructions, history admission or a new generation. A targeted control would hold the packet writer, query, task-only plan, decoding and role structure fixed while withholding its historical text and all history-derived instructions. Eligibility should cover the entire packet-exposed paired roster, including ties and losses. Both arms should receive comparable new draws, and both grading tracks should retain original denominators and missing observations. This is a prospective control, not a measured effect.

[Receipt replay](pair_writer_contracts.py) · [Aggregate counts](PAIR_WRITER_CONTRACTS.json)
