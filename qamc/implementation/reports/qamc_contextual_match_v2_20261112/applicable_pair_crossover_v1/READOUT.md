# Can successful personalized answers serve another applicable history?

Among 54 delivered KEEP answers with author-applicable history in the frozen fixed-writer development experiment, 27 distinct task inputs yielded 37 different-history pairs. Exactly six pairs had two answers that were already perfect on their own history on both grading templates. We crossed all six. They cover four task families; the three Yunnan pairs reuse three histories. The 31 other pairs fail the eligibility condition and are outside the inference here.

| Number of the two answers passing on both histories | Detailed | Figure 14 | Both templates required |
|---|---:|---:|---:|
| Neither | 2 | 1 | 2 |
| Exactly one | 3 | 4 | 3 |
| Both | 1 | 1 | 1 |

In the five pairs outside the discovery sleep family, both templates agreed on every cross-direction pass/fail: one answer covered both histories in three pairs, both answers did in one, and neither did in one. The last was the weekly family menu. The simplicity-oriented menu used readily prepared ingredients and short instructions, but listed generic leafy greens on consecutive days. The variety-oriented answer named different vegetables across days, but its menu and shopping list gave less guidance on minimal preparation. Both graders penalized both transfers. A future candidate could conceivably combine these compatible requirements; failure to exchange the two observed answers does not establish that separate answers are necessary.

Across all six pairs, four have at least one observed answer passing both histories on both grading templates. This supplies a direct counterexample to inferring distinct delivery requirements merely because two histories each contain applicable preferences. The weekly menu supplies the complementary case in which each actual answer was more suitable for its own history. These are selected successes in four exposed families, two templates for the same Qwen model, with own scores reused and answers fixed. No estimate of deployment improvement, population prevalence, or matched official SOTA follows.

Four discovery grades were already settled. Of the twenty remaining logical scoring cells, the dispatcher issued fourteen fresh calls (all OK, 72,221 reported tokens), reused archived results and deduplicated identical requests. Zero new writers, no missing crossed scores. [Scores and dispatch counts](RESULTS.json) · [Frozen protocol](PROTOCOL.md) · [Runner](trial.py)

### Can one delivery cover a whole task family?

The six pairwise comparisons share histories. Counting each distinct history once yields nine histories in four task families. The complete directed score matrices permit choosing one of the observed deliveries for every identical task request. With retrospective knowledge of both grades, the best such choice passes both templates on 3/3, 2/2, 1/2 and 1/2 histories respectively (7/9 overall). In particular, the same Yunnan itinerary passes all three histories. Counting each history's own answer gives 9/9 by enrollment. The resulting two-history difference measures the cost of committing to one of these observed texts per task. It does not establish how to select the shared text online, whether new answers could cover the remaining histories, or how often the trade-off arises. [Exact family reconstruction](family_coverage.py).

### Exact requests and a second grader

Replaying the six pairs with the original fixed drafts shows that one pair renders the same exact grading request under both histories on both templates. This pair accounts for the case in which both drafts pass across histories. For the five pairs whose grading requests actually change, three have one shared draft and two have a strict reversal. [Exact request identity](FRAME_IDENTITY.json)

We checked seven named development archives for exact service-matched GPT-4.1 grading receipts. All nine distinct own-history requests per template have valid position counts. All nine fail the full-Match endpoint on each template. Consequently none of these drafts can be a shared pass under GPT-4.1, and neither Qwen reversal can recur in the original direction. A reverse-direction pattern would require further cross grades. The only exact cross-history hits come from the pair with identical grading requests. Completing the five changed pairs would require nine new distinct GPT-4.1 requests per template. We did not make those requests. Rescoring would add information about the direction of compatibility changes, while the lack of cross-grader replication for shared passes is already settled. All nine drafts qualified with Qwen before enrollment.

[Archive coverage](GPT41_SCORE_CACHE.json) · [Read-only reproduction](frame_identity.py)
