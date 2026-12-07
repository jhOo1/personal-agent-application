# Can the existing answers complete the current task on their own?

All 21 all-ignore assignments in the registered panel had both QAMC and RP answers. We included the group missing MemAdapter. An automated Qwen reviewer compared each pair in both orders with the current query and facts. All current-context strings were empty. The reviewer saw neither memory nor labels, system identity or earlier grades. The model could still infer personalized language from the answers.

| Agreement across orders | Groups |
|---|---:|
| Preferred RP twice | 10 |
| Preferred QAMC twice | 2 |
| Tie twice | 2 |
| Disagreement | 7 |
| Missing | 0 |

On this fixed development panel, assigning every disagreement to QAMC would give RP 10 and QAMC 9, with two ties. The margin under that bound is just one source. This does not establish population superiority or show that exposing irrelevant history caused RP's better delivery. In the ten groups where QAMC had higher Match and lower raw short-template Judge, RP won five order-stable delivery comparisons, QAMC two, and three disagreed across orders. These two raw metrics alone do not determine the delivery winner.

**Interview example.** Both orders preferred RP's creative-company interview outfit. Both rationales noted a complete combination of shirt, trousers, shoes and a bright accent. One also flagged tension between suggesting white sneakers and discouraging sports shoes in QAMC. Earlier grades gave QAMC and RP 3/3 and 1/3 on Match, respectively. This example motivated the diagnostic and illustrates it; it is not independent confirmation of the explanation.

42 successful calls and 65,362 reported tokens. The first local setup lacked streaming usage and stopped before any service receipt. The completed run used mandatory streaming usage and the original comparison contract. No writers or formal evaluations were run in this diagnostic.

[Protocol](TASK_ONLY_PROTOCOL.md) · [All outcomes](DELIVERY.json) · [Anonymous cross-endpoint rows](DELIVERY_ROWS.json) · [Implementation](task_only.py)
