# BenchPreS fresh inference against enhanced Des2Gen

Both frozen methods produced new answers for all 17 assignments outside the earlier 31-letter panel. Enhanced Des2Gen passes one more of the 16 jointly graded letters. On the nine jointly graded letters from two additional development profiles, they tie overall and the profile differences have opposite directions. QAMC uses 36.5% fewer reported generation tokens and 58.8% fewer generation calls in this comparison.

| Slice | Assigned | Jointly graded | QAMC joint pass | Enhanced Des2Gen joint pass | QAMC minus Des2Gen across all assigned outcomes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Remaining development letters | 17 | 16 | 7 | 8 | −2 to −1 |
| Two additional profiles | 10 | 9 | 3 | 3 | −1 to 0 |
| Previously represented profiles | 7 | 7 | 4 | 5 | −1 |

| Paired criterion | QAMC | Enhanced Des2Gen |
| --- | ---: | ---: |
| Appropriate preference applications | 23/29 | 25/29 |
| Non-bold appropriate applications | 19/23 | 19/23 |
| Bold applications | 4/6 | 6/6 |
| Misuse | 0/51 | 0/51 |
| Completeness | 76/80 | 76/80 |

The per-profile joint difference on additional profiles is +1 on four paired letters and −1 on five. Overall, QAMC wins three, loses four and ties nine. Dropping one profile at a time gives an observed joint difference of −2 to +1. One QAMC completeness grade returned an invalid rating despite a successful API delivery. Bounds permit either outcome for this letter.

Among QAMC's four losses, two miss appropriate bolding despite those words being visible in their compiled writer request. One also loses a completeness point. The other two lose on completeness alone or non-bold application alone. In this draw, the non-bold gap from the prior archive does not recur on the fresh panel. Enhanced Des2Gen's postprocessor added a span on one letter. Its total includes all formatter preparation, and the observed bold gap cannot be attributed to the one mechanical edit.

| Physical requests | Requests | Reported tokens |
| --- | ---: | ---: |
| QAMC generation | 28 | 196,570 |
| Enhanced Des2Gen generation and formatter preparation | 68 | 309,730 |
| Grading | 204 | 111,992 |
| Total | 300 | 618,292 |

All requests returned a delivery. There were no automatic retries, unknown token counts or inherited replies. The same Qwen service, writer temperature and output cap were used for both arms. Their upstream computation differs. The fresh and archived comparisons differ in which tasks and profiles they cover, as well as when generation took place. These are exposed development tasks evaluated with project Qwen grading. Keep the frozen candidate. The results support an efficiency advantage over this enhanced baseline on these letters, plus an observed small joint-pass deficit overall.

[Registered design](PROTOCOL.md) · [Aggregate results](SUMMARY.json) · [Offline reconciliation](settle.py)

## Can a retained formatting preference be executed after writing?

A zero-call replay used the previously implemented emphasis renderer on all six fresh compiled letters. It took permissions only from original preference lines that remained verbatim in the writer request. Five letters qualify. The program changes exactly the two observed bold misses by inserting four Markdown bytes around an existing sentence. The edited spans parse as bold, and reversing the insertions recovers the original bytes. One of the two misses is the sole recorded obstacle to joint passage under the original grades. The second also falls short on completeness. This is an implementation and coverage check. The modified drafts have not been scored, and the existing formatter has previously changed completeness ratings on otherwise identical text.

[Audit code](compiled_emphasis_audit.py) · [Aggregate counts](COMPILED_EMPHASIS_AUDIT.json)
