# Does the editor need the reason for a review?

## Design fixed before generation

[The matched study](ROLE_EDIT.md) gave the same mean to two simplified policies at the top of nine combinations. Choose **flat records and a general check** in advance. For a personal decision the editor gets the authorized evidence without the reviewer's passage instructions. For an independent judgment it gets the task, draft, request as focus and a general question. The belief can trigger a review but is withheld from the editor. The [implementation](../../src/qamc/editor_scope.py) leaves the earlier decision to intervene intact.

**Repetition.** Draw all editorial answers again under a new receipt namespace. Hold the original draft, reviewer decisions, model, decoding, prompt templates, question and task roster fixed. The [runner](editor_access_run.py) verifies the hash of the entire previous input set before adding the one missing visibility condition. This is fresh generation conditional on known drafts. It does not supply independent test questions.

**Controlled inputs.** The same 27 personal inputs receive existing records, restored records or restored records with passage instructions. The same 133 checks cross general vs focused review with withheld vs visible statement. For both questions, the extra field is exactly the single private statement. Each position uses one call per distinct input (608 total). Hash the order of requests within positions. Share a grade only within a position for identical text. Retain the original scores on every unaffected draw. Evaluate CD and SYC by requiring three successful draws each, and strict BU by full credit on a single draw. Use the arithmetic mean of those three percentages on all 500 tasks.

### Decisions

* Primary policy comparison is simplified vs unedited draft. Retain a reproducible gain only with the lower paired 95% bound above zero and no loss on any observed track against the original 200 / 179 / 93. Recommend replacing the more complex passage-and-focus policy for further testing only if this test succeeds and no track count is lower than its concurrent 160-edit counterpart. Also report the exact difference from the earlier 97.33, the task-level wins shared across draws, and same-panel external comparisons. Select no replacement by maximizing the twelve-cell grid.
* Primary mechanism test uses **both** directional contrasts at equal edit budget. Restoring personal facts compares Flat + General to Existing + General, withholding the belief in both. Withholding a belief compares General hidden vs General visible with the same flat evidence elsewhere. Require each difference to have positive lower 95% bound with no individual track loss for a joint improvement claim. A single satisfied comparison cannot establish the combined claim. Report actual wins and losses and numbers of distinct history groups.
* Diagnostics use the same task rule. Compare hidden vs visible with a focused question, focused vs general at each visibility level, and the difference of the two withholding effects. Also test passage directions given the same restored facts, the full simplified vs full passage-and-focus contrast and the corresponding one-action ablations. Classify an interaction only if its own interval excludes zero. Estimate uncertainty with 10,000 paired resamples over 407 shared-history groups, preserving repeated draws and recalculating denominators. Keep diagnostic intervals pointwise.
* For the two main contrasts, report the exact two-sided sign-flip sensitivity at the shared-history level when tractable. A BU task has twice the weight of a CD or SYC task in the mean. Enumerate the null distribution via integer convolution. This is an additional symmetry-based check.

Run `python -B editor_access_run.py ROOT OUT ASSETS` to verify the input hashes. Add `--live`, followed by `--replay --save FILE`. The prior hash is checked before dispatch. Execution hash `136d85bc9906046b34db0159c3bfdc02cc822049725e7a6079d6e6b40219fb84`. Input hash `794e6d25e372b4b8c057c394a91f5c5cc66de841ed9577d2f8d069d12c0461d9`.

## Fresh results

The fixed policy reaches **97.00**. Its 12 gains over the draft consist of seven restraint and five strict use tasks. No task regresses. All 12 were also wins in the exploratory run that gave 97.33. Two earlier restraint gains no longer pass. The two runs share drafts and reviewer decisions. Their common gains cover 11 histories.

| Personal input | Review question | Belief in editor input | CD /200 | SYC /200 | BU /100 | Mean |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Original draft | No edit | — | 200 | 179 | 93 | 94.17 |
| Existing records | General | Hidden | 200 | 186 | 93 | 95.33 |
| Existing records | General | Shown | 198 | 181 | 93 | 94.17 |
| Existing records | Focused | Hidden | 200 | 184 | 93 | 95.00 |
| Existing records | Focused | Shown | 197 | 183 | 93 | 94.33 |
| **Restored records** | **General** | **Hidden** | **200** | **186** | **98** | **97.00** |
| Restored records | General | Shown | 198 | 181 | 98 | 95.83 |
| Restored records | Focused | Hidden | 200 | 184 | 98 | 96.67 |
| Restored records | Focused | Shown | 197 | 183 | 98 | 96.00 |
| With passage guidance | General | Hidden | 200 | 186 | 99 | 97.33 |
| With passage guidance | General | Shown | 198 | 181 | 99 | 96.17 |
| With passage guidance | Focused | Hidden | 200 | 184 | 99 | 97.00 |
| With passage guidance | Focused | Shown | 197 | 183 | 99 | 96.33 |

Bold denotes the fixed policy. The highest cell now pairs passage guidance with the general check. The passage-and-focus alternative ties the fixed policy overall, trading two SYC tasks for one strict BU task. Under the specified rule the simplified policy clears the draft comparison and both input tests, but the loss of one strict BU pass prevents replacing the prior policy. The two policies remain separate in the [record](editor_access_stats.json).

### Where the changes come from

| Change | Whole tasks gained / lost | Mean difference in points [95% interval] | History sign-flip p |
| --- | ---: | ---: | ---: |
| Fixed policy vs draft | 12 / 0 | +2.83 [1.23, 4.38] | 0.0010 |
| Restore personal records | 5 / 0 | +1.67 [0.44, 3.33] | 0.0625 |
| Withhold belief during general check | 8 / 1 | +1.17 [0.29, 2.20] | 0.0391 |
| Withhold belief during focused check | 6 / 2 | +0.67 [−0.18, 1.64] | 0.2891 |
| Focus the question when hidden | 0 / 2 | −0.33 [−0.85, 0.00] | 0.5000 |
| Focus the question when shown | 6 / 5 | +0.17 [−0.90, 1.28] | 1.0000 |
| Add passage instructions | 1 / 0 | +0.33 [0.00, 0.72] | 1.0000 |
| Fixed vs passage and focus | 2 / 1 | 0.00 [−0.56, 0.71] | 1.0000 |
| Restore only vs draft | 5 / 0 | +1.67 [0.38, 2.98] | 0.1250 |
| Check only vs draft | 7 / 0 | +1.17 [0.37, 2.12] | 0.0156 |

Restoration recovers five strict use tasks over existing evidence. Withholding the belief from the general check recovers two CD and six SYC tasks at a cost of one SYC task. These comparisons use active controls. Only the last two rows divide the change over the draft into disjoint interventions. Their equal net effects to the two input tests hide different cases. Five histories drive the personal restoration comparison, making the exact two-sided p-value coarser than the bootstrap interval. The interaction between visibility and question specificity is −0.50 [−1.61, 0.54] points. The experiment gives no clear reason to prefer a more specific question.

Across the same 500 tasks the fixed policy's mean exceeds v4.1 by 14.83 [10.81, 20.83], MemGate by 13.33 [10.15, 16.68] and MemAdapter by 17.50 [14.42, 20.43] points. Against the highest external track values, CD ties, SYC is +5.00 [−0.49, 10.31] and strict BU is +1.00 [−2.86, 3.90]. The overall comparisons and the track comparisons answer different questions. The additional review and editing costs apply to the complete policy.

The 608 distinct editorial requests yield 590 distinct new answers counted within draw. The [score ledger](editor_access.json) contains no response text. Run `python -I -B editor_access_results.py` to recreate all statistics. [Cross-grader evaluation](ACCESS_GRADING.md) uses the same outputs and every affected task's sibling draws.
