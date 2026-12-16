# Does the second rank help even a one-call writer?

After the initial comparison, keep the original 40 questions and 240
profiles fixed. Among the 108 withheld optional-first profiles, 20 put
decisive use second and 88 put omission second. Reuse all 20 no-plan
direct answers without any filtering. Complete only the remaining 88
under the same prompt, writer and grading procedure in selected_direct.
The request contains no ranking, gold role or link result. This is a
secondary analysis of the balanced study, not a new population.

The primary comparison matches the one-call rewrite count *on each
question*. For each question with n candidates and k selected, compare
the actual net correct count of the k with the expected net correct
count from k uniform draws without replacement, k/n times the sum of
all n changes. When k is zero, both increments are zero. Sum over all
40 questions and divide by 240. Resample the 40 questions with all
their profiles together 10,000 times (seed 20261216), reporting the
percentile interval. This evaluates the order conditional on the
observed assignment budget, given the same top role and writer.

Also report both order groups, the whole 240 if every optional-first
record gets one direct call, and the number of gains and losses. Report
the result regardless of sign. Retain the current main scores. No
threshold fitting, score-based retries or additional prompt variants.
The two groups were collected in consecutive batches.

Policy 191bfac7b071deb09ed8b0351d70e025f96c94e8c5901d96871ff87dd57a7ff9
and assignment c7316a1872ee11dc1779f7e9ff87aab78297161f7ef196bded0a292a54ea2a33.
Replay the 88 with python -B direct_allocation.py ROOT OUT ASSETS --replay --save direct_allocation.json.

## Outcome

All 88 responses and grades replayed. The 20 previously scored calls
are unchanged. All other assignments use the original response. The
secondary comparison below shares the initial 193 correct out of 240.

| One-call writer allocation | Rewrites | Gains | Losses | Correct |
| --- | ---: | ---: | ---: | ---: |
| Decisive second | 20 | 14 | 0 | 207 |
| Omission second | 88 | 10 | 40 | 163 |
| Either order | 108 | 24 | 40 | 177 |

For 20 rewrites uniformly allocated within each question at the same
per-question counts, the expected score is 191.65. The paired difference
is +6.40 points [3.64, 9.48]. The selected set beats the within-question
expectation on all 17 questions where both orders occur. The remaining
23 have no alternative allocation. This compares choices among known
profiles with the same first role. The direct writer receives no plan,
link or role order. The 207 count is an alternative to the main algorithm's
204, not a change to the primary experiment.

Recompute with python -I -B study/package_selection.py. The anonymous
release includes the same 240 rows in selection.json and a standalone
replay_selection.py. Checks enumerate every k-subset within each question.
