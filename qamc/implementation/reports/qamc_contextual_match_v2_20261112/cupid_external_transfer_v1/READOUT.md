# CUPID Contrastive transfer of the frozen QAMC system

**The preregistered positive result did not pass.** On jointly scored personas, the frozen system improved on the author-prompt empty-history run. It did not improve on the author-prompt full-history run. QAMC generated 21 of 30 assigned answers, compared with 30 for full history and 25 for empty history. The finite bounds over all assigned personas include zero for both native alignment contrasts. [Frozen protocol](PROTOCOL.md) · [Aggregate settlement](RESULT.json)

## System comparisons

We froze one English task per persona and excluded previously examined sources and exact matches to them. All three arms use the same served Qwen3.8-Flash alias. The two controls use the released generation prompt, with its full eight-session history or its empty log. QAMC receives the same eight dialogues as source records and uses its frozen serving entry. All 30 tasks take the general Advice route. The Chinese advice specialization and late evidence projection are outside this evaluation.

Native alignment is the author's 1–10 score using the published prompt and the served `gpt-4o-2024-11-20` alias. The joint behavioral measure requires all applicable checklist items, full task delivery and no applied conflicting preference. It comes from a separate model rubric with exact answer-span validation. Each table entry uses the intersection for that contrast and endpoint.

| QAMC versus control | Native pairs | Native mean, QAMC / control | Paired difference, bootstrap 95% interval | All-assigned native mean difference bounds | Joint success, QAMC / control | Behavior pairs with complete task delivery, QAMC / control |
| --- | ---: | ---: | --- | --- | --- | --- |
| Full history | 16 | 8.13 / 8.31 | −0.19 [−1.44, +1.13] | [−3.67, +1.43] | 8/10 / 8/10 | 10/10 / 10/10 |
| Empty history | 15 | 8.00 / 5.60 | +2.40 [+1.07, +3.87] | [−2.10, +4.20] | 7/7 / 3/7 | 7/7 / 7/7 |

Joint win/tie/loss is 1/8/1 against full history and 4/3/0 against empty history. No conflicting use was validated on those common behavioral pairs in any arm. Assigned joint-success differences are bounded by [−16, +6] against full history and [−14, +21] against empty history. The intervals on observed pairs do not adjust for missingness. Neither comparator meets all four registered conditions.

## Conditional writer interventions

Seventeen assigned personas have a comparable deployed writer request with structured history and uses. Nine have no comparable delivered answer and four completed through unsupported payloads. The comparison keeps the exact writer and non-history request state. The full-exposure variant adds the other source records and retains the existing use instructions. The withdrawal variant removes all source records and associated uses while preserving any upstream state already present.

| QAMC compiled input versus control | Native pairs | Paired difference, bootstrap 95% interval | Difference sum bounds over all 17 eligible personas |
| --- | ---: | --- | --- |
| Same writer with all source records | 10 | +0.10 [−1.30, +1.90] | [−28, +44] |
| Same writer with source records and uses withdrawn | 12 | +2.08 [+0.42, +3.92] | [−1, +53] |

The withdrawal contrast suggests value from the compiled evidence on the observed pairs. Its assigned bound includes zero. The full-exposure contrast does not establish a benefit from narrowing the record set. This panel tests a transfer of the general advice system. It does not test the final policy on independent RPEval Support/Drive tasks or estimate how often a single answer suits multiple histories.

## Missingness and cost

QAMC had six writer length failures, two local capacity failures before packet preparation, and one writer stream failure. The empty-history control had five length failures. Each conditional writer control had one length failure in its 17 eligible assignments. The native scorer had two unknown transport deliveries and 13 invalid grades. The separate behavior rubric rejected 25 returned grades because a cited span was empty or non-verbatim (QAMC 9, full history 4, empty history 12). The primary analysis retains these omissions. No scorer outputs were repaired or retried.

The frozen test attempted 405 distinct persona/request pairs, with 388 successful transport replies, 13 known length failures and four unknown deliveries. Provider-reported usage totals 3,908,225 tokens, with four requests without reported usage. The prior endpoint availability probe is outside these counts. The two wrapper amendments reused all existing receipts and preserved the original model, capacity, requests, enrollment and metrics. [Transport amendment](IMPLEMENTATION_AMENDMENT.json) · [Capacity amendment](CAPACITY_AMENDMENT.json) · [Reproduction](REPRODUCE.md)
