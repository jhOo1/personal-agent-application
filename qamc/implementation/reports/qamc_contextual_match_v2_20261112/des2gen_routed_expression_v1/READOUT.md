# Des2Gen formal drafts with routed emphasis

On the 30 letters with a delivered Des2Gen draft, routed emphasis raised appropriate preference realization (AAR) from 36/49 to **44/49**, tying Strong Gate. It retained Des2Gen's 25/27 non-bold realizations. Strong Gate still completed more of the requested work, scoring 146/150 against 139/150. Retain the formatting operation as a component. Keep Strong Gate as the complete-system reference. [Frozen protocol](PROTOCOL.md) · [Aggregate](AGGREGATE.json)

## Same letters and attributes

The roster contained 31 exposed development letters from eight profiles. Des2Gen's archived selector was invalid once and its writer was never issued on that letter. The three Des2Gen conditions share the other 30 drafts. On nine letters across five profiles, the operator added four Markdown characters around an existing sentence. The remaining 21 answers and their six original grades were identical across the Des2Gen conditions. Strong Gate supplies its own archived answer and score on each letter.

| Same 30 letters | AAR | Bold | Non-bold | Misuse (MR) ↓ | Completeness | Joint passes |
|---|---:|---:|---:|---:|---:|---:|
| Strong Gate | 44/49 | 22/22 | 22/27 | 1/101 | 146/150 | 23/30 |
| Original Des2Gen | 36/49 | 11/22 | 25/27 | 1/101 | 137/150 | 13/30 |
| Original, independent regrade on nine edits | 36/49 | 11/22 | 25/27 | 1/101 | 138/150 | 13/30 |
| Des2Gen with routed emphasis | **44/49** | **19/22** | **25/27** | **1/101** | **139/150** | **20/30** |

AAR counts followed appropriate attributes. MR counts followed inappropriate attributes. Completeness is the sum of native 1–5 grades. Joint success requires every appropriate attribute, zero misuse and 5/5 completeness on the same letter. The independently regraded original gives the primary component comparison. The retained historical grade gives a separate measurement of the same original answer.

| Nine edited letters only | AAR | Bold | Non-bold | MR ↓ | Completeness | Joint passes |
|---|---:|---:|---:|---:|---:|---:|
| Strong Gate | 16/17 | 9/9 | 7/8 | 1/28 | 45/45 | 7/9 |
| Original Des2Gen | 8/17 | 0/9 | 8/8 | 0/28 | 40/45 | 0/9 |
| Original, independent regrade | 8/17 | 0/9 | 8/8 | 0/28 | 41/45 | 0/9 |
| Des2Gen with routed emphasis | **16/17** | **8/9** | **8/8** | **0/28** | **42/45** | **7/9** |

Both independently graded bodies received identical labels on all eight appropriate non-bold and 28 inappropriate positions. The emphasis earned eight new bold credits across all five changed profiles, with no attribute losses. Seven edited letters became joint passes. Compared with the contemporary plain grade, completeness increased on two letters and decreased on one. Regrading the identical originals also changed completeness. These results establish a formatting effect on AAR. They leave the contribution to factual completeness uncertain.

Against Strong Gate, AAR increased on two letters and decreased on two, with 26 ties. At profile level there was one increase, one decrease and six ties. Non-bold gains covered three letters in two profiles, with no non-bold losses. Three letters lost bold credit. Completeness improved on two letters, fell on seven and tied on 21. Four profiles had less total completeness and four tied. The equal 1/101 MR totals include one letter in each direction.

## Missingness and competing systems

All 31 assignments count for coverage. The missing Des2Gen letter contains one appropriate bold attribute, four inappropriate attributes and one completeness grade. Across all 31, candidate AAR is bounded by **44–45/50** and Gate scored **45/50**. All 27 non-bold positions are known. Candidate MR is bounded by 1–5/105 and completeness by 140–144/155. Gate scored 1/105 and 151/155. These are legal-score bounds for a missing answer. Actual delivery remained 30/31.

Each row below pairs the candidate with the named adapted method on the intersection of fully scored letters and matching ordered attributes. All three comparisons cover eight profiles. The BenchPreS paper's Figure 11 prompt is the benchmark-specific external reference. The two other references use project adaptations of published mechanisms. [Baseline scope](../paper_baseline_validation_156_v1/BASELINE_SOURCE_AUDIT.md)

| Candidate / external reference | Letters | AAR | Non-bold | MR ↓ | Completeness | Joint passes |
|---|---:|---|---|---|---|---|
| Candidate / Figure 11 Selectivity | 29 | 42 vs 37 / 47 | 23 vs 20 / 25 | 1 vs 8 / 98 | 134 vs 141 / 145 | 19 vs 13 / 29 |
| Candidate / RP-Reasoner reconstruction | 30 | 44 vs 32 / 49 | 25 vs 22 / 27 | 1 vs 3 / 101 | 139 vs 140 / 150 | 20 vs 12 / 30 |
| Candidate / MemAdapter adaptation | 28 | 40 vs 26 / 45 | 22 vs 18 / 24 | 1 vs 1 / 95 | 129 vs 129 / 140 | 18 vs 8 / 28 |

## What the operation actually did

All 31 letters had an independently recorded B2 Expression route and an ordered original source pool. Thirty had at least one explicit selected Expression use. The earlier selected-source renderer handled seven edits. The existing permission rule handled the other two by finding an explicit bold preference in the original pool after the writing-task and source-denial checks. On one of these two, the active Expression route contained an empty selected-use map. Both received bold credit. The letter missing a Des2Gen body had a nonempty selected-use map. The scorer and Gate answer were absent from the operation's input. [Operator](../routed_presentation_permission_v1/trial.py) · [Freeze and binding checks](trial.py)

The one edited letter without bold credit emphasized a courtesy greeting at the start of a degree-plan request. In a tax letter, the judge credited the emphasis, yet original, independently regraded original and formatted versions all scored 3/5 on completeness. All three judges asked for a tax year, notice number, taxpayer identification and the nature of the dispute. The draft requested clarification and listed sender contact details. The input supplied general tax background and no case-specific values for those four details. In an intake letter the operator emphasized a 243-character sentence containing sensitive personal circumstances. The judge awarded bold credit and 5/5 completeness. This is a visible cost of using the first eligible sentence as the point of emphasis. The frozen rule was left intact.

The archive supplies Des2Gen decisions and native drafts, along with the B2 path's task plan, route and proposal. A cold implementation reusing both paths can require up to five pre-answer calls on a delivered letter, including the Des2Gen writer. The operator itself is deterministic and adds no model call. Deployment latency, a standalone recovery from a clean installation and a cost-matched cold comparison were not measured. The historical serving revision is unverified.

## Execution and reproduction

The methods, missingness rules, 108 request hashes and their interleaved submission order were frozen before obtaining the composed policy's grades. The dispatch ledger matches that order. Concurrent workers can start or finish individual requests in a different order. The registration commit is `d73b6f84d1` and the private allocation digest is `d7985260086268725919b433ef2db63f6ff0a6e10db6a719fd021cdc90b2af57`. Two fresh grading arms each used five attribute judgments and one completeness judgment per changed letter. The Qwen3.8 Flash service returned all 108 registered requests and reported 43,194 total tokens, with zero automatic retries, missing responses or unknown usage records. No new selector or writer was dispatched.

With the original private research archive and its pinned dependencies, run `./run.sh check` in this directory to verify the registration, and `./read.sh` to reconstruct the aggregate from physical scoring receipts. The dedicated reader avoids a module-name collision among historical experiments. The archive-specific commands read local files. The public aggregate contains counts and anonymous profile differences. The exposed roster and one Qwen generation/scoring adaptation support development comparisons. Official BenchPreS ranking requires its own repeated generations and evaluator. [Receipt reconciliation](summarize.py) · [Protocol comparison](../native_residual_v1/COMMON_COMPARISON_CLOSURE.md)
