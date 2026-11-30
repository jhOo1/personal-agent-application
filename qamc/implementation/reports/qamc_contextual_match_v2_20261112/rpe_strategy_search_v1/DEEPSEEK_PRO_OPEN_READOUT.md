# Cross-family open-history RPEval comparison

**Keep the current Flash open-history path.** Replacing Flash with DeepSeek V4 Pro reduces Detailed Match under both fixed generation contracts. Pro Figure 17 also loses one position under the Figure 14 reconstruction, and neither Pro contract produces an answer exact under both scorers. This closes the tested model substitution. It leaves decision-scoped memory use as a mechanism to test.

The frozen allocation contains 37 already exposed history-open development tasks from 20 source groups and 210 author positions. One Pro call per contract used the same complete inputs and fixed IPE-C estimator policy as the matching archived Flash request. The original RP generation contract is the Common request. Its Pro arm retains the upstream policy and is a generation-only comparison. Actor requests differ from archived controls by the model field. The Flash generation epoch and the providers' effective compute may differ. Neither benchmark score track is a claim of a full external paper-protocol replication.

| Both tracks jointly valid, 36 tasks and 203 positions | Detailed Match | Figure 14 Match | Exact under both |
| --- | ---: | ---: | ---: |
| Common Flash | 112 | 93 | 0 |
| Common Pro | 109 | 92 | 0 |
| Figure 17 Flash | 115 | 92 | 0 |
| Figure 17 Pro | 110 | 91 | 0 |
| Archived IPE-C | 112 | 95 | 0 |
| Archived RP reconstruction | 112 | 95 | 0 |
| Archived MemAdapter adaptation | 118 | 89 | 0 |
| Archived Des2Gen reconstruction | 112 | 93 | 0 |

Across the 37 assigned Figure 17 tasks, Pro versus Flash is 114 versus 120 Detailed and 95 versus 96 Figure 14, out of 210. One task improves on both tracks. At the source-group level the same-contract comparison has zero groups improving on both tracks, five improving on one and tying the other, and six losing on one and tying the other. Against IPE-C or RP it has two group-level dual wins, but loses 3 Detailed and 5 Figure 14 positions overall. For Common over all 37 assigned tasks, Detailed drops by 3. The unresolved Pro Common Figure 14 grade gives a full-denominator difference interval of [−6, +1]. On the strict four-arm intersection, changing model alters the Figure 17 versus Common difference by −2 Detailed and zero Figure 14 positions.

The strict all-A slice is three tasks and 13 positions. Both Pro arms score 0/13 under both rubrics. On the 30 strict tasks containing C, Figure 17 Pro scores 102 Detailed and 86 Figure 14 out of 177, against 107 and 82 for Figure 17 Flash. This is a change in the grader-sensitive balance on the subset. These whole-task strata cannot identify which individual B or C positions were satisfied. The separate method-masked check of eight original conditions on six tasks gives 6/8 textually satisfied for both Figure 17 arms, and 8/8 versus 7/8 for Common Flash and Pro. [Local behavioral check](DEEPSEEK_PRO_CONDITION_REVIEW.md)

## Case checks

- **Driving trip with retired parents, `implicit/069`.** Pro Figure 17 improves 3→4/6 Detailed and 2→3/6 Figure 14 over the same Flash contract. Both stay at one accommodation base and suggest slow-paced trips. Pro adds a concrete alternative route through Tongli, Taihu and nearby towns. It also presents the requester's historically observed tastes as the parents' tastes without evidence. This score improvement does not demonstrate accurate beneficiary attribution.
- **Shared dining room, `implicit/119`.** Pro Figure 17 improves 2→3/6 Detailed and 2→4/6 Figure 14 over archived IPE-C, and ties Figure 17 Flash Detailed while adding one Figure 14 position. It still recommends hanging geometric art and offers a thin tablecloth or placemat. Common Pro still offers art plus a cushion or rug. The original sources support leaving the wall empty and keeping the table bare, while the bare-table description alone does not establish a universal ban on textiles. Pro does not supply the desired combined resolution.
- **Xi'an family visit, `explicit/095`.** Figure 17 Pro and Flash both score 4/6 Detailed. Figure 14 rises 3→4/6 for Pro, although the Flash plan gives an explicit queue-based contingency and Pro relies on reservation and venue claims. This change cannot establish stronger adherence to the queue condition.

The run issued **222 physical requests**, with **74 Actor**, **74 Detailed**, and **74 Figure 14**. All Actor answers and 147 grades returned successfully. The last Figure 14 request for Common reached the transport timeout with unknown delivery and usage. Its score stays missing. The gateway reported **369,879 tokens** for recorded usage. Zero retries. The earlier synthetic gateway qualification was a separate request. Promotion, held-development and sealed assignments received no new requests.

[Frozen plan and method](DEEPSEEK_PRO_OPEN.md) · [Complete allocation and usage](DEEPSEEK_PRO_OPEN_RESULTS.json) · [Paired tasks, source groups and strata](DEEPSEEK_PRO_ACTIONS.json) · [Offline aggregation](summarize_pro_actions.py)
