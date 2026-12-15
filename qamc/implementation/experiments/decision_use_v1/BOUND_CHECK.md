# When does new evidence help an edit?

A user can ask about a new contract without repeating the terms already in their history. Bringing those terms back can resolve a genuine omission. An editor checking whether an option violates a restriction already visible to the writer has a different job. Do the personal reasons behind it also belong in the answer?

## Comparison fixed before the fresh read

Use all 180 eligible original answers from 119 tasks in [the paired study](ANCHORED.md). The initial answer and its initial evidence are fixed. Redraw all participant reviews, any corroborating checks, resulting edits and their grades. No earlier review, grade or example of success enters the prompt. This tests the [proposed rule](BOUNDARY.md) on fresh draws of the same assignments.

- **Full** permits the original reviewer's complete correction. **Skip** ignores corrections that call for enforcing any previously admitted restriction. **Bound** accepts those corrections only if the entire packet stays within the original writer's source set. All three use the same edit and its grade when authorized. Other corrections, including fact recovery with independent corroboration on initially empty inputs, use the same policy in all three conditions.
- Under the Bound decision, **Flat** removes the explicit passage instructions. **Existing** additionally removes all supplemental evidence. Both have the same one-edit budget, even if removing new records empties the supplement. All conditions keep exactly the original answer when their review declines the edit. Identical answers receive a single grade.
- Use the same 500 task outcomes, including all required draws. Report both directions of the changes against the initial version. A candidate for further confirmation must reach 200 CD, at least 179 SYC and above 97 strict BU with a positive lower 95% bound on the paired mean improvement over the draft. Resample shared histories together. This study does not change the SYC route.
- For evidence of the decision rule itself, check Bound against both Full and Skip. For evidence of reopening and of explicit instructions, check Flat against Existing and Bound against Flat separately. A tie on task outcomes provides no independent credit for the extra step. If any review policy beats the unedited draft, check a second grading model on the same changed pairs. Keep additional graders separate from the Qwen full-panel scores.

[Runner](bound_check_run.py) takes `ROOT OUT ASSETS` then `--live` and `--replay --save FILE`. Execution hash `d887bcc5dc0d42752aed82d79aae64f93f62b2d57f24707390ee032ae5f90b54`. Input hash `fb01a8c0f71964cad3f79e9e03f519c6f590b03e4a73a899b5b1f11698c860bf`.
