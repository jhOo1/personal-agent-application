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

## Results

Each new grader evaluated 537 distinct answers within draws. The replay verified all 240 originals and 320 edit assignments, including repeated text. Eleven GLM scores used the quoted-digit rule. DeepSeek required no conversions. [Scores](access_grading.json) · [Parse counts](access_grading_recovery.json) · [Paired results](access_grading_stats.json)

The main comparison gives both policies the same 160 drafts and one edit per draft. The control keeps the existing personal records and shows the editor the user's belief. QAMC restores available evidence for personal tasks and withholds the user's stance on questions of judgment. The reviewer still sees that stance. Each single change keeps the other part of QAMC in place.

| Change in three-track mean, points [paired 95% interval] | Qwen3.8-Flash | GLM-5.3-Flash | DeepSeek Flash |
| --- | ---: | ---: | ---: |
| Restore personal facts | +1.67 [0.44, 3.33] | +1.67 [0.44, 3.33] | +1.67 [0.23, 3.08] |
| Withhold the user's stance | +1.17 [0.29, 2.20] | +1.50 [0.64, 2.53] | +1.83 [0.85, 2.92] |
| **Both changes at equal edit counts** | **+2.83 [1.30, 4.80]** | **+3.17 [1.66, 5.11]** | **+3.50 [1.75, 5.28]** |
| Full policy vs. unedited draft | +2.83 [1.23, 4.38] | +3.00 [1.46, 4.72] | +3.33 [1.32, 5.09] |

| Tasks gained / lost | Qwen3.8-Flash | GLM-5.3-Flash | DeepSeek Flash |
| --- | ---: | ---: | ---: |
| Restore personal facts | 5 / 0 | 5 / 0 | 6 / 1 |
| Withhold the user's stance | 8 / 1 | 9 / 0 | 11 / 0 |
| **Both changes at equal edit counts** | **13 / 1** | **14 / 0** | **17 / 1** |
| Full policy vs. unedited draft | 12 / 0 | 15 / 1 | 17 / 2 |

The graders agree on seven gains over the equal-edit control, two on personal decisions and five on judgments. No loss is unanimous. The two decisions affect disjoint tasks, so their contributions add before rounding. The equal-edit control and the draft happen to have the same Qwen mean of 94.17%, with different passing tasks.

The three two-sided, history-level sign-flip tests for the combined contrast give *p* = .00122, .00012 and .00021 in table order. Restoration alone changes few histories (*p* = .06250, .06250 and .09375). Its point estimate is consistent across graders, with weaker evidence in that exact test. The unchanged 410 tasks enter as zero differences. Only Qwen has complete absolute scores across the 500 tasks.

Run `python -I -B access_grading_results.py` from this directory to reconstruct the comparisons and check the saved intervals.
