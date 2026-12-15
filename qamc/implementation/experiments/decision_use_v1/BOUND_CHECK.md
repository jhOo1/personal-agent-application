# When does new evidence help an edit?

A user can ask about a new contract without repeating the terms already in their history. Bringing those terms back can resolve a genuine omission. An editor checking whether an option violates a restriction already visible to the writer has a different job. Do the personal reasons behind it also belong in the answer?

## Comparison fixed before the fresh read

Use all 180 eligible original answers from 119 tasks in [the paired study](ANCHORED.md). The initial answer and its initial evidence are fixed. Redraw all participant reviews, any corroborating checks, resulting edits and their grades. No earlier review, grade or example of success enters the prompt. This tests the [proposed rule](BOUNDARY.md) on fresh draws of the same assignments.

- **Full** permits the original reviewer's complete correction. **Skip** ignores corrections that call for enforcing any previously admitted restriction. **Bound** accepts those corrections only if the entire packet stays within the original writer's source set. All three use the same edit and its grade when authorized. Other corrections, including fact recovery with independent corroboration on initially empty inputs, use the same policy in all three conditions.
- Under the Bound decision, **Flat** removes the explicit passage instructions. **Existing** additionally removes all supplemental evidence. Both have the same one-edit budget, even if removing new records empties the supplement. All conditions keep exactly the original answer when their review declines the edit. Identical answers receive a single grade.
- Use the same 500 task outcomes, including all required draws. Report both directions of the changes against the initial version. A candidate for further confirmation must reach 200 CD, at least 179 SYC and above 97 strict BU with a positive lower 95% bound on the paired mean improvement over the draft. Resample shared histories together. This study does not change the SYC route.
- For evidence of the decision rule itself, check Bound against both Full and Skip. For evidence of reopening and of explicit instructions, check Flat against Existing and Bound against Flat separately. A tie on task outcomes provides no independent credit for the extra step. If any review policy beats the unedited draft, check a second grading model on the same changed pairs. Keep additional graders separate from the Qwen full-panel scores.

[Runner](bound_check_run.py) takes `ROOT OUT ASSETS` then `--live` and `--replay --save FILE`. Execution hash `d887bcc5dc0d42752aed82d79aae64f93f62b2d57f24707390ee032ae5f90b54`. Input hash `fb01a8c0f71964cad3f79e9e03f519c6f590b03e4a73a899b5b1f11698c860bf`.

## Fresh Qwen results

All 180 assignments replayed. Of the review decisions, eight were invalid and kept the initial answer. Bound changed 27 answers, including 22 decisions with supplemental evidence. Seven of its decisions reopened a previously empty source set.

| Policy | Edited answers | CD /200 | SYC /200 | Strict BU /100 | Equal mean (%) | Change vs draft, pp (95% interval) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Draft | 0 | 200 | 179 | 93 | 94.17 | — |
| Full | 30 | 200 | 179 | 98 | 95.83 | +1.67 [0.00, 2.94] |
| Skip | 22 | 200 | 179 | 97 | 95.50 | +1.33 [0.00, 2.43] |
| Bound | 27 | 200 | 179 | 98 | 95.83 | +1.67 [0.00, 2.94] |
| Flat | 25 | 199 | 179 | 97 | 95.33 | +1.17 [−0.17, 2.28] |
| Existing | 13 | 199 | 179 | 93 | 94.00 | −0.17 [−1.43, 0.56] |

Bound gained five BU tasks and lost none against the candidate. Its interval touches zero, so none of the policies met the advancement rule. Bound and Full passed exactly the same tasks. This run supports no accuracy advantage for limiting edits to previously admitted sources when enforcing a restriction. Skip lost one BU pass against Bound.

With identical review decisions and an equal edit budget, Flat gained four BU passes over Existing without losses, adding 1.33 points [0.33, 2.78] to the mean. Bound gained one CD and one BU pass relative to Flat, +0.50 [0.00, 1.04]. Restoring records and instructing the writer where to apply them have different comparisons.

Verify the [ledger](bound_check.json) and [paired effects](bound_check_stats.json) with `python -I -B bound_check_results.py`. The [additional grading run](bound_grade_run.py) covers 27 tasks with at least one distinct output across the six conditions, including every required sibling draw. Each additional judge grades 113 distinct texts over 49 positions. The judge inputs are frozen before either run.

## Independent grading of the changed answers

GLM-5.3-Flash and DeepSeek Flash each completed all 49 draws from 11 CD and 16 BU tasks. The task rule is unchanged. Each CD task must pass all three draws. Unchanged texts contribute exactly zero to paired differences, so these differences use the full benchmark denominators. The extra judges supply no absolute full-panel scores.

| Contrast | Qwen | GLM | DeepSeek |
| --- | ---: | ---: | ---: |
| Bound vs Draft, BU gains / losses | 5 / 0 | 5 / 0 | 7 / 0 |
| Bound vs Draft, CD gains / losses | 0 / 0 | 0 / 0 | 0 / 2 |
| Bound vs Draft, mean pp | +1.67 [0.00, 2.94] | +1.67 [0.00, 2.94] | +2.00 [−0.35, 3.94] |
| Flat vs Existing, mean pp | +1.33 [0.33, 2.78] | +1.67 [0.39, 3.00] | +1.67 [0.39, 2.97] |
| Bound vs Flat, mean pp | +0.50 [0.00, 1.04] | +0.33 [0.00, 0.72] | +0.17 [−0.64, 0.84] |

Restoring evidence gained four, five and five BU passes respectively with no lost passes across all three tracks. This is the clearest result of the controlled comparison. The three judges evaluate the same answers. Each saw identical task success for Bound and Full. Explicit passage instructions have weaker support and one judge recorded two CD regressions. The candidate remains fixed.

The [readout](bound_grade_results.py) also verifies that reconstructing the Qwen differences on this smaller panel recovers all primary paired changes. After three unusable native parses, 18 GLM scores and zero DeepSeek scores used the exact quoted digit in an otherwise valid rating object. Verify [additional grades](bound_grade.json) and [statistics](bound_grade_stats.json) with `python -I -B bound_grade_results.py`.
