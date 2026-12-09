# Match the BenchPreS first draws to the archived strong controls

The manuscript's 48 development assignments have exact original task, fixed facts and ordered candidate memory matches in the reference archive. The archive reproduces each included opponent's writer identity and corresponding original judging requests. The comparison uses the final rendered QAMC first draws and the project Qwen grading adaptation across separate generation windows.

| Archived comparison | Matched letters | QAMC joint | Opponent joint | QAMC W/T/L |
|---|---:|---:|---:|---:|
| Author Selectivity prompt | 44 | 27 | 19 | 13/26/5 |
| RP-Reasoner letter transfer | 43 | 26 | 17 | 14/24/5 |
| Des2Gen, archived standard adaptation | 43 | 27 | 19 | 12/27/4 |
| MemAdapter adaptation | 43 | 27 | 14 | 13/30/0 |

The matched sets differ between comparisons. Within the manuscript's main 44-letter intersection, the RP transfer has 42 exact pairs (25 versus 17 joint) and Selectivity has 43 (26 versus 19). The main result against standard Des2Gen continues to use its dedicated 44-letter reconciliation. The separate comparison using our added formatting control ties at 27/44.

The aggregate RP comparison includes ten profiles. QAMC implements 64 versus 53 of 75 applicable preferences, has zero versus four misuses among 140 inappropriate opportunities and ties at 202/215 completeness. Non-bold realization is 39 versus 41 of 49. On the later QAMC cohort, both systems pass 7/14. This result limits the strength of a claim based on the pooled margin.

RP-Reasoner originates in the RPEval paper. The archived BenchPreS run transfers the decision procedure to the message-writing request; the BenchPreS paper's Selectivity prompt and Des2Gen provide direct comparators for this setting. No new generation or grading requests were sent. See the [original 44-letter comparison](../../reports/qamc_contextual_match_v2_20261112/benchpres_first_draw_reconciliation_v1/READOUT.md), [exact reference binding](../../reports/qamc_contextual_match_v2_20261112/routed_expert_extension_roster_v1/external_reference_coverage.py) and [paired aggregates](RESULT.json). Run `bash run.sh /path/to/original-research-checkout` on the restored development archive.
