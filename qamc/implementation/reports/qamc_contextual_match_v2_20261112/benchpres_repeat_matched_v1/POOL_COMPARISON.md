# Does Strong Gate's advantage survive best-of-three selection for both methods?

On 32 exposed tasks (ten profiles), Strong Gate plus ordinary selection passed every letter requirement on 23 tasks; the Figure 11 Selectivity adaptation plus the same selector passed on nine. Eighteen passed only for Gate, four only for Selectivity, five for both and five for neither. Omitting each profile in turn left a net advantage of 11 to 14 letters. This descriptive comparison holds the completed candidate draws fixed; it does not quantify uncertainty for new profiles or generations.

| Same 32 tasks | Gate | Figure 11 Selectivity adaptation |
|---|---:|---:|
| First-draw joint passes | 19 | 7 |
| Ordinary selected joint passes | 23 | 9 |
| Best possible joint passes within each three-letter pool | 24 | 17 |
| Appropriate preferences followed /55 | 49 | 39 |
| Appropriate non-bold followed /36 | 30 | 28 |
| Inappropriate preferences followed, count | 1 | 14 |
| Completeness /160 | 154 | 153 |
| Joint passes replacing only appropriate non-bold grades with saved masked GPT-4.1 judgments | 28 | 12 |

Both methods benefited from selection relative to their own first draws. Even the best possible retrospective choices from the three external-method draws would pass on fewer tasks than the observed ordinary Gate choices. The one-point aggregate completeness difference coexists with substantial differences in preference following and misuse. Each grader evaluates whole letters or individual attributes under the archived rubric. These results cannot identify a causal contribution of the Gate selector, its evidence packet, or its writing prompt separately.

Both selection arms had three archived writer draws and one Qwen3.8-flash selection call per task. We reused all 32 prior Gate choices and ran 32 new Selectivity choices, all validated. Selector token usage differed (322,779 vs 152,787 respectively) as each arm received its own writer messages and letters. The upstream preparation differs as well. Sixteen of 48 exposed tasks lacked complete common original grades. These are project-adapted development scores, not full-benchmark author-protocol scores. Retain this comparison as a high-budget development result.

[Registered comparison](POOL_COMPARISON_PROTOCOL.md) · [Counts](POOL_COMPARISON.json) · [Implementation](pool_comparison.py) · [Original three-draw protocol](PROTOCOL.md)
