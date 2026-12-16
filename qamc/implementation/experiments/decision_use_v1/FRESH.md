# Independent selection check

## Protocol fixed before any answer or role prediction

Three separate GPT-6.3-astra sessions each write 12 new Chinese advice requests
and six standalone histories per request (two each intended for omission,
support or decisive use). The authors see their own domains and the definitions,
with no demonstration, method, scores or prior data. Their labels are intended
roles, not independent human adjudications. These are synthetic diagnostics.
The authors' requests cover home projects, leisure and learning. Use all 36
items. Check for exact or near duplicates against the entire pinned advice
source and release at the earlier 0.72 normalized bidirectional criterion
before prediction. Never substitute questions after seeing rankings.

Keep 216 single-history cases. Use the existing Qwen prior where the
unchanged dispatcher requests it. Offline preflight shows 187 reach the prior,
24 start on the general route and five go straight to writing. The last 29
have zero change in every contrast and count in the denominator. No labels in inputs.
Compute paired changes only. Keep non-triggering responses fixed by definition
and do not buy those generations. For withheld Support-first profiles on
questions with any S>D>I, generate the baseline and the same direct decisive
writer in one interleaved candidate batch in hash order, including S>I>D.
Where no S>D>I is available, all matched policies have zero edits. For every
S>D>I also run the original linked policy. Use Qwen for primary grading with
the existing single-record rubric and no supplied rationale. DeepSeek
independently scores the same texts. Arm order is shuffled by hash and each
text is scored separately. Retry only provider or malformed outputs as in
the original code. Count any unresolved cases before reporting.

Primary comparison is the difference in exact-answer percentage points
between selecting S>D>I for direct writing and uniform allocation within
question to either Support-first order at exactly the same rewrite count.
Use the exact expectation over allocations and resample whole questions
10,000 times with replacement, seed 218001, denominator 216. Compare also
against choosing by maximal character bigram Jaccard similarity, by longest
and shortest profile, integrating ties. Count the questions with both orders.
If fewer than ten questions allow a different allocation, call this a coverage
check only. Require a positive lower bound under Qwen and positive direction
under DeepSeek for evidence beyond the original cohort. Report both graders,
including failures. No label-based threshold tuning or expansion.

For replacing verified execution with direct execution, require the above
primary test, fewer calls after selection, and under both graders a paired
lower 95% bound above -1 percentage point on accuracy and upper bounds below
+0.05 for mean severity and underuse against the linked policy. Otherwise
retain the benchmark method. These are local tolerances for this diagnostic.
Do not pool with RPEval or substitute any synthetic result into its table.
