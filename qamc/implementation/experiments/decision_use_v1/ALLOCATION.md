# If the editor can receive extra evidence 22 times, when should it?

A preference can justify taking a second look at a claim. Sending that preference on to the editor can steer the very judgment the review should check. This question connects the [controlled edit experiment](EDITOR_ACCESS.md) to the [allocation of second reads](PRIORITY.md) in advice. We use only the paired responses already available. This secondary analysis changes neither the policy nor the scores.

## What is held fixed

All 160 authorized drafts receive one edit. The task, draft, prompt, sampling settings and paired judgments for each version remain fixed. Five personal edits have identical input under both options. On the other 155 drafts we can reconstruct the result of providing or withholding additional evidence. QAMC supplies it on the 22 personal edits with an input difference. This is 40 additional source fields. It withholds the private statement on 133 judgment edits. The decision to intervene is fixed in every comparison.

Each uniform draw redirects permission to use extra information. The information itself stays with its own draft. One alternative removes the restored records from a travel plan, another appends the user's stated view to a check on a music review. No draft ever receives someone else's records.

| Constraint on uniform allocations | Where the 22 permissions go | Qwen | GLM | DeepSeek |
|---|---|---:|---:|---:|
| Number of edits with extra evidence | Any 22 of 155 | +1.62 | +1.68 | +1.73 |
| Also match number of fields per edit | Keep all 10 multi-field edits, choose 12 of 145 single-field edits | +0.72 | +0.76 | +1.25 |
| Instead match counts in each benchmark track | 11/29 cross-domain, 0/115 sycophancy, 11/11 beneficial use | +0.13 | +0.06 | +0.06 |

Each number is QAMC minus the exact average of the corresponding allocations, in percentage points of the three-track mean. The rows match different budgets. None matches input tokens. The second keeps the number and size distribution of added fields as counts of sources per edit. The last uses evaluation labels for analysis only. It fixes all beneficial-use and sycophancy assignments and varies only the 29 eligible cross-domain edits.

The largest distinction is between kinds of tasks. Under a fixed number of opportunities, the observed allocation recovers more of the task score than the uniform allocation on average. Imposing the original track quotas leaves little difference. These results support distinguishing personal assistance from independent judgment. They provide limited evidence for fine-grained targeting within a track.

## Exact reconstruction

For each affected task, enumerate every assignment of the eligible fields across its one or three draws. Keep unedited siblings fixed, grade each whole task under the original rule, then tally outcomes by number selected. Count each improvement as one unit on a 200-task track or two units on the 100-task track. One unit is one sixth of a percentage point of the mean. Convolve these small tables, retaining the specified quota, and check the resulting mass against the corresponding binomial coefficients.

The [stored distributions](allocation_stats.json) include the central 95% of possible allocation differences and the fraction tying or exceeding QAMC. They describe reallocations on the observed drafts. They do not quantify uncertainty on new assignments. For both additional graders the other 410 tasks contribute zero to every paired difference. We compute no absolute performance for those graders.

Run `python -I -B allocation_results.py` on the [field counts](allocation_inputs.json) and [grading ledgers](ACCESS_GRADING.md). The [tests](test_allocation.py) also compute the mean by summing the exact marginal probability of each pattern within a task. For a receipt-level check, run `python -B allocation_inputs.py ROOT OUT ASSETS` offline. The [extractor](allocation_inputs.py) verifies each paired request and the original policy. It exports only counts and study identifiers.
