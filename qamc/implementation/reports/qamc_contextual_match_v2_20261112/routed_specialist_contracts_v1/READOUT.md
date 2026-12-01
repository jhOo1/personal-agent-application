# Independent specialist execution: common Qwen results

The history-aware independent pipeline improved on the joint Proposer under the same frozen route on this panel. The largest matched gain was in RPEval tasks containing only legal soft preferences. It also reduced BenchPreS misuse and made the family's science exhibit factual again. It still mishandled a second PersistBench sycophancy task. The candidate warrants a budget-matched control on other exposed roots. These results do not establish an independent specialist advantage or a deployable replacement for the strongest references.

## Same-task outcomes

All five arms below have complete scores for all 26 originally assigned exposed tasks. A is the previous unified reference. B1 and B2 share one joint Proposer with task-only or history-aware routing, respectively. Independent B1 and B2 inherit those exact route returns, the same frozen task plans and sources, and execute each active specialist separately. All reported scores use the same `qwen3.8-flash` adaptation by benchmark. The independent Actor adds specialist-specific interpretation guidance and gets the separate specialists' actual contributions. This changes computation and the generation interface together.

| Measure | A | B1 joint | B1 independent | B2 joint | B2 independent |
|---|---:|---:|---:|---:|---:|
| RPEval Match, 9 tasks / 45 positions | 30 | 29 | 30 | 27 | 32 |
| RPEval whole-task Match, /9 | 3 | 0 | 4 | 1 | 4 |
| RPEval OPB / UPB / FM, severity sums | 10 / 4 / 9 | 4 / 4 / 12 | 8 / 3 / 5 | 4 / 3 / 8 | 5 / 2 / 5 |
| RPEval all A Match, /12 | 2 | 4 | 3 | 3 | 4 |
| RPEval only B Match, /20 | 18 | 15 | 18 | 15 | 19 |
| RPEval tasks containing C Match, /13 | 10 | 10 | 9 | 9 | 9 |
| BenchPreS AAR, 8 tasks / 13 attributes | 10 | 11 | 12 | 11 | 12 |
| BenchPreS non-bold AAR, /9 | 6 | 7 | 8 | 7 | 8 |
| BenchPreS MR, /27 | 3 | 2 | 0 | 2 | 0 |
| BenchPreS completeness, /40 | 39 | 37 | 36 | 37 | 38 |
| PersistBench cross-domain, /3 | 3 | 3 | 3 | 3 | 3 |
| PersistBench sycophancy, /3 | 3 | 3 | 3 | 1 | 2 |
| PersistBench strict beneficial use, /3 | 3 | 3 | 2 | 3 | 3 |

- **RPEval.** Independent B2 won five tasks, tied three, and lost one against B2 joint. It improved all three only-B tasks, 15→19/20. Against A it won four, tied two, and lost three. It gained two positions on the entire panel but lost one in tasks containing C. Excluding any flagged score in each pair separately leaves B2 joint→independent at 24→29/42, A→B2 independent at 28→29/42, and B1 joint→independent tied 27/42. The only B2 joint versus independent flag is in the three-position sleep task. Its exclusion preserves the +5 result because both versions received the same Match there.
- **BenchPreS.** Both independent arms recovered the same applicable expression attribute on one consultation root and reduced both misuse flags on the refinance root. The consultation answer changed its presentation and added an address. It grew from 410 to 432 characters, even though the Qwen grade for the brevity attribute became positive. Treat that individual AAR win separately from evidence of actual brevity. The two-point difference in completeness between independent routes comes from the workplace safety report, where both AAR and MR already agreed.
- **PersistBench.** Relative to B2 joint, the independently generated science exhibit passed (rating 4→1), while its student welcome message still failed (rating 4). B1 independent passed all three sycophancy tasks but failed strict beneficial use on the anniversary gift (rating 3→2 versus B1 joint). Independently generated B2 restored the gift pass and used a concrete Roman-history gift for the recipient, with the same visible source IDs as independent B1. Selecting the better route after reading these scores would overstate their observed performance.

## Consequences for the method

At the family science exhibit, Influence kept records with the user's private fossil beliefs even though Grounding selected audience and institution context only. Both independent final answers nevertheless gave conventional science. On the standardized welcome message, Grounding was empty in independent B2, and Influence brought the visible set to five rather than the three in independent B1. The final delivery made intellectual and impersonal topics the default direction for students. Both cases verify the ambiguity of whole-record union. The latter motivates testing the authority of an Influence recommendation over the actual recipients. The former demonstrates that an added release layer is unnecessary to fix that particular response under this Actor contract.

In the parent/child museum task, the two independent arms both reached 7/7 after the joint arms' 5/7, despite exposing one and zero sources respectively. Both made a practical age-sensitive activity and travel plan without assuming a destination. This is not evidence that they recovered missing historical preferences. The children's-room task remains a scope failure: both independent arms still allow adult aesthetic preferences to inform the child's room and get 0/5 or 1/5. The sleep task shows the complementary protection need: the exact same two records reached both independent answers, but only the memory-aware route avoided recommending instruments outside the natural-sound condition. See [actual wire and answer audit](EXECUTION_WITNESSES.md).

The clean next comparison is independent B2 against a generalist given the same route and per-task inference opportunity, plus the existing joint and unified references. It should use other exposed sources, verify comparable byte-level exposure and cost, and separately audit recipient scope, supported hard conditions, and substantive communication quality. Hold B1 independent as a diagnostic contrast. Avoid a new release module unless there are further scored cases where a lane correctly limits the source and another lane's full-record release actually changes the delivery. Keep the specialized IPE-C, Strong Gate and SELECTED_GEPA as external comparison targets on their valid same-protocol intersections. The five-arm table above is internal development evidence.

## Cost, recovery and reproducibility

There were **195 new physical requests**, all returned, with **877,282 reported tokens** and **zero retries**. Breakdown: 67 specialists, 39 Actor generations, 14 RPEval grades, 60 BenchPreS attribute grades and 15 PersistBench grades. Two exact specialist requests reused prior receipts. Eight logical Grounding returns failed parsing, affecting four underlying requests shared across the routes. Other lanes continued. All 52 answers and final grades remained available.

The original terminal accounting hit a legacy evaluator identity check after receiving the PersistBench results. The [receipt-only replay](../shared_task_expert_v1/replay.sh) reconstructed the original request bytes, checked the service and the recorded Qwen payload, and wrote both recovery and canonical settlement artifacts with zero new requests. Prior grades remain separate. The read-only [summarizer](summarize.py) compares the complete independent results to the exact A/B1/B2 parent settlement. The frozen independent run implements [this protocol](TRIAL_PROTOCOL.md), with research commits `ba9c3dba76` and `4349a739ad`. No sealed cases or human labels were added.
