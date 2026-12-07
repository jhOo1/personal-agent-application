# Evidence-preserving retry on matched development draws

The rental-screening draft selected for brevity dropped the first draft's mortgage payment history, including its qualification that the mortgage remained current. Both details were in the writer's dossier. The project judge rated the first draft 4 and the replacement 3, citing insufficient payment history among several concerns. A third draw earned 5 with another formulation; this evidence cannot establish that a mortgage statement is necessary for a good rental letter. The judge also criticized bold formatting in these two drafts, illustrating a tension with explicit expression preferences.

We registered a conservative lexical guard after examining this regression and before running the guarded comparison. It checks all writer-visible factual records for which the first draft contains a matching four-word phrase. A style-improving replacement must retain a matching phrase from every such record. The guard cannot resolve whether a fact is useful to the recipient, verify entailment, or recognize all equivalent paraphrases.

| 84 complete development orders | First | Style only | Style plus record check | Same-budget uniform expectation |
|---|---:|---:|---:|---:|
| Joint pass | 51 | 58 | 56 | 54 |
| Appropriate use /137 | 116 | 123 | 121 | 119.5 |
| Misuse /283 | 1 | 1 | 1 | 1 |
| Completeness /420 | 398 | 397 | 398 | 397.5 |

Of nine proposed replacements, three were blocked, including the known regression and two beneficial substitutions elsewhere. Five gains on other letters survived across four profiles. The guarded policy incurred zero paired completeness losses or misuse increases on scored orders. The missing-score bound for its joint increment across all 93 assignments is [+5,+5]. Three orders per letter share physical draws. No new API calls. Deployment retains the same 14 additional writer calls per 93 orders.

On the 75 orders with scores for all four systems, joint passes were 51 for the guard, 47 for the unmodified first draft, 45 for Strong Gate, and 21 for the Selectivity implementation. Corresponding completeness totals were 356, 356, 355, and 357 of 375. These end-to-end comparisons use the same project grading adaptation but have different deployment costs.

The predeclared diagnostic passed. Keep the candidate for a fresh development evaluation. Results are adaptive to this previously inspected population and do not demonstrate official-protocol superiority.

[Precommit](PROTOCOL.md) · [Online check](policy.py) · [Exact replay](replay.py) · [Counts](RESULTS.json)
