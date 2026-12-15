# When should the agent revisit a withheld preference?

The advice specialist reuses the intent prior of [RP-Reasoner](https://arxiv.org/pdf/2601.16621). The proposed action is to request a second, decision-specific reading. The first prediction stays fixed. In the experiment files A denotes Ignore, B Support and C Dominate (called Drive in the original diagram). Only a withheld single record with B first and C ahead of A triggers a read. [The controller](../../src/qamc/preference_priority.py) requires a grounded use to change the writing input. The ranking and the released reference roles have different jobs.

## Reader output

On the 300 released single-record presentations the stored intent prior has an order in 202 cases. Its first choice matches the reference in 132 of those 202. The other 98 have no stored ranking. Neither policy trains or changes this reader. This conditional agreement is distinct from running the official discriminative evaluation on all presentations.

## Generated responses

Correct answers under Qwen. The same released preference is compared across policies. The integrated comparison includes the general route.

| Reference role | Frozen compiler, both splits /100 | QAMC, both splits /100 | Des2Gen, explicit /50 | QAMC, explicit /50 |
|---|---:|---:|---:|---:|
| Ignore | 99 | 99 | 40 | 49 |
| Support | 74 | 78 | 43 | 39 |
| Dominate | 54 | 78 | 47 | 39 |
| All | 227 /300 | 255 /300 | 130 /150 | 127 /150 |

Des2Gen has aligned individual scores only on explicit singles and implicit multiples. The latter have several roles per presentation and are outside this table. We do not infer a role-specific comparison with RP-Reasoner from its historical aggregates.

Of 124 withheld singles ranked Support first, the rule reopens 42. There are 34 rewrites. On all 42, 10 correct answers become 32 (23 gains, one loss). The 82 with Ignore second retain their original outcomes. On the full panel, 28 additional correct singles and one fewer correct multi-preference answer give the net 27 used in Table 1.

## Compare second choices on the same requests

We reuse the [additional 240 profiles](INTENT.md). In a separate intervention, every withheld record ranked Support first receives a second read. This allows both orders to be evaluated under the same action, even where QAMC would keep the original draft.

| Second choice | All eligible | Before → after | Same-question subset | Before → after | Gains / losses in subset |
|---|---:|---:|---:|---:|---:|
| Dominate | 20 | 5 → 16 | 20 | 5 → 16 | 11 / 0 |
| Ignore | 88 | 77 → 72 | 51 | 46 → 39 | 2 / 9 |

Seventeen of the 40 questions admit both orders. Within each, take the mean paired change for the first row minus the mean paired change for the second. Giving each question equal weight yields a **68.14 percentage point difference in changes** [42.65, 94.12]. The interval resamples those 17 complete questions 10,000 times. This exploratory comparison describes the value of choosing where to read. The two orders involve different profiles. The result does not estimate what swapping the labels on the same record would do. The full 240-profile comparison remains 193 to 204 correct (+4.58 points). [Matching calls and rewrites](INTENT.md#what-if-the-two-policies-also-spend-the-same-number-of-model-calls) gives an expected gain of 3.35 answers for uniform allocation versus 11 for the policy.

Reproduce all counts with `python -I -B advice_use_results.py PATH_TO_RPEVAL_ARCHIVE --check advice_use.json`. The original archive is verified by its reference-label digest. The answer and within-question comparisons also run without the archive in `test_advice_use.py`. No model calls are required.
