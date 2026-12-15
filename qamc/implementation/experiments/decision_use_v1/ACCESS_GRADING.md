# Does the evidence contrast survive a change of grader?

## Fixed scope

Start with the [fresh editorial panel](EDITOR_ACCESS.md). Preserve all drafts, review decisions, new answers, prompt templates for grading and the pass rule. Use the operational GLM-5.3-Flash and DeepSeek Flash graders. Neither grader gets an arm name or another grader's assessment. Present one answer per call. Within each draw, use the same judgment for identical text.

Take **all 90 tasks with an authorized edit** (20 CD, 55 SYC, 15 BU) independently of score transitions. They span 83 histories. Score all 240 initial answers, including 80 unedited siblings, and the two edited conditions for each of the 160 authorized draws. A task with a restraint requirement passes only if all three answers pass, under the same judge. A strict use task must earn full credit. The remaining 410 tasks are unmodified in all comparisons. Their contribution to each paired difference is identically zero.

## Predictions before additional grading

1. The prespecified simplified edit improves on the same drafts.
2. For personal decisions, restored records improve on existing records. For judgments, withholding the belief improves on forwarding it during the same general check. Each control holds the other path fixed.
3. A single policy using both actions outperforms the policy using neither information change, with identical reviewer decisions and edit counts.

Use the 500-task denominators for *differences*, with the two restraint rates each computed over 200 tasks and strict use over 100. Report actual gains and losses on the 90-task subset. Compute 10,000 paired bootstrap intervals sampling all 407 histories, keeping tasks and siblings together. Do not estimate new graders' absolute scores over the full panel. Count a direction as consistent if all three point estimates are positive. Report which intervals also exclude zero. Treat these as matched sensitivity checks. Fresh tasks and a new generation pipeline would test separate questions.

[Runner](access_grading_run.py) uses `python -B access_grading_run.py ROOT OUT ASSETS`, then `--live` followed by `--replay --save FILE`.

## Locked inputs and replay

The panel has 240 original outputs, 80 of them on unedited sibling draws, and 320 edit assignments. There are 537 distinct texts counted within draw. Execution hash `1b5d0a31328d9fac180052a7acfd7f2edf20389e945884b20a7292af50ee4d10`. Input hash `a1ec31080b5cdbf12af6eefe1fc4856e86005b7520d5ce6340d255830a2fc807`.

Some GLM responses place a single score digit inside JSON quotes. [The resume command](access_grading_resume.py) uses the same [existing parser](veto_resume.py) as the personal review experiment. Preserve every successful native parse. Only after three unsuccessful parses, try those same receipts in order with an unambiguous quoted digit converted to an integer. The benchmark parser checks the result. Reject duplicate keys and ambiguous strings. Use the resume entry point with the same arguments for a complete replay. The [analysis](access_grading_results.py) checks each sibling, each control and each reused judgment before computing differences.
