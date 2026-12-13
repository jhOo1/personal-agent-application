# Do both recipients prefer their own draft to the shared alternatives?

The [design](DESIGN.md) and SHA-256 schedule preceded the additional votes. The original three-level scores compare total utility. The direct comparison asks a different question. Both judges must prefer each recipient's own draft over every alternative text in both display orders. Every shared choice then leaves at least one recipient worse off and neither better off. This condition is sufficient. A failed check does not show that shared delivery is preferable.

| Questions | Block 1 | Block 2 |
|---|---:|---:|
| All assignments | 24 | 24 |
| Intended total exceeds the best shared total on the original scale | 5 | 3 |
| Both recipients prefer their own to the other person's draft in the original direct comparisons | 13 | 10 |
| Both prefer their own to every distinct alternative, including Empty | 11 | 8 |
| Most favorable completion of missing votes | 11 | 10 |
| Pass both the total and the direct tests | 5 | 3 |

All eight original wins satisfy the direct comparison. Of the other eleven direct wins, nine were among the 20 tied cases where the total beat the swap but failed to beat sharing. Two did not pass the original swap test. Direct preferences and summed ratings can differ even with the same recipients, questions, drafts and graders. Neither procedure elicits judgments from the recipients in person.

## Coverage

The earlier 360 positions yielded 351 labels. One first-block question already compares both distinct texts because Empty equals one recipient's draft. Its existing result counts once. The other 12 possible questions in each block require 96 new positions per block. The second block includes two with earlier missing votes. In total 191 of 192 new votes parse. Of 96 grader-by-recipient comparisons with Empty, 90 consistently favor the intended draft, five switch with order and one lacks a response. These follow-up comparisons are conditional on the first test. Their acceptance rate does not estimate the preference for personalized over Empty across all 48 questions.

Run `python -B third.py` and `python -B -m unittest test_third` in this directory. With the original data and private receipts, use `python -B compare_empty.py ARCHIVE PRIVATE --replay`. In the original ledger, order zero places recipient zero's draft first. In third.json, order zero places the current recipient's draft first. The public verifier checks both conventions.
