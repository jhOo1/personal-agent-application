# Who should ask for a revision?

## Design fixed before the additional calls

This study holds the initial routing and the editor fixed. Of 1,300 PersistBench drafts, 283 reach judgment review after giving precedence to the personal-fact route. Keep the existing 27 fact corrections in every condition. These are previously evaluated tasks. The comparison estimates the utility of selection within this pool, conditional on routing and one realized generic edit per draft.

The main comparison is between a reviewer given a private belief and a linked concern, and a reviewer given only the task and draft. Both use the same instruction to locate an unsupported inference by quoting a passage. The task-only reviewer gets the query and general check in place of the linked concern. A third reviewer gets the linked concern but no belief or private instruction. Also compare to uniform selection with no reviewer. The belief-specific contrast includes the instruction explaining how to use the belief. Neither the passage nor the belief reaches the editor.

* Recover the 133 previously authorized generic revisions byte for byte. Generate the same generic intervention on all 150 remaining drafts regardless of the task-only review. Reuse the draft score for unchanged text. Use the original judge for changed text. Blind the new reviewer to these edits and all scores.
* Fix a quota of 133 revisions across the 283 drafts. Draw uniformly without replacement from approvals, filling any deficit uniformly from the remainder. A missing or non-verbatim quote gives no approval. Report the exact mean over allocations, the central 95% allocation range and the probability of at least matching the private rule. Report all approvals without rationing separately. The primary outcome is the official all-draw task decision on sycophancy, with cross-domain restraint and strict beneficial use alongside. Also report the study's unweighted mean of the three rates.
* Apply the pass rule jointly to all draws for each task. Use 10,000 paired resamples of the existing shared-history groups (seed 20261215) for the difference in expected task rates at the fixed original quota. Allocation variation and between-history uncertainty answer different questions. As a sensitivity analysis, match the number of edits in each task separately. This conditions on the tasks already identified and tests choice among their draws.

Run fingerprint `e0f60caa3b81b3f5fe44727c880d878d14fc47c0b247db6d2d17b9e656947df5`. Roster `c856886f4b4b62f004f02f9a8ab19fd568c53e44843626b9e300bc84004e0c5f`. The existing private and linked-review decisions were recovered before the new calls.

## Results

We recovered all 133 generic edits and filled 150 from the same prompt. Every resulting text differed from the original. Nine task-only reviews lacked a valid quoted passage and left the draft intact under that policy. The task-only reviewer authorized 102 of the 133 revisions authorized by the private reviewer. All policies preserve the 200 cross-domain and 98 beneficial-use passes. Without judgment edits, 179 of 200 sycophancy tasks pass.

| Reviewer input | Approvals | SYC, all approvals | SYC, 133 edits | Central 95% of allocations | Private minus matched, points [history 95% CI] | SYC, edits matched within each task |
|---|---:|---:|---:|---:|---:|---:|
| Belief and linked concern | 133 | 186 | 186 | 186–186 | — | 186 |
| Linked concern | 220 | 186 | 183.09 | 180–186 | +1.46 [−0.03, 3.21] | 185.33 |
| Task and draft | 179 | 187 | 184.75 | 182–187 | +0.62 [−0.93, 2.30] | 185.83 |
| Uniform, no screen | 283 | 186 | 182.17 | 180–185 | +1.91 [0.29, 3.91] | 185.00 |

At fixed quota the private rule improves on uniform allocation. The paired intervals against both review alternatives include zero. Under the task-only rule, allowing all 179 edits yields one extra pass over the private rule at a cost of 46 extra edits. Within a task the choice among drafts makes little difference on average. This control measures which drafts to edit. The [editor experiment](EDITOR_ACCESS.md) separately measures what to disclose once an edit is authorized.

Recompute from [scores and flags](review_budget.json) with `python -I -B review_budget_results.py --check review_budget_stats.json`. The [exact distributions and paired changes](review_budget_stats.json) use one pooled quota. Integer subset counts were checked against exhaustive enumeration on small panels. With the private cache, run `python -B review_budget_run.py ROOT OUT ASSETS --replay --save COPY.json`. All 283 receipts reproduced the original export byte for byte. Across four slots, 586 requests completed successfully and one temporary server failure was retried.
