# RPEval generative response quality on frozen development answers

QAMC improves Micro-ACC, Macro-ACC and the observed Overall Judge over three matched comparators under both complete rubrics. Filter Bubble, Redundant Information, Low Feasibility and Verbose Generation severity are lower on the shared 34-task cohort. Under-Personalization remains higher than reconstructed RP and transferred Des2Gen on both rubrics. These are project Qwen scores on exposed sources.

## Published rubric and actual deployment

The author paper §B.6 and Figure 14 define Micro-ACC as the number of correct preference-use positions divided by all preference positions. Macro-ACC is the fraction of tasks with every position correct. Overall Judge is a separately returned holistic error severity, averaged over tasks, on a 0–5 scale where lower is better. FB, UPB, RII, LF and VG are separately averaged severities on the same scale. Micro and Macro still depend on the author intent annotations. [Paper rubric and formulas](https://arxiv.org/html/2601.16621v1#A2.SS6) · [Paper Figure 14](https://arxiv.org/pdf/2601.16621v1#page=27)

- **Figure 14 adaptation.** The saved English requests use the authors' rubric reconstructed from the paper source, a project system message and an appended strict format contract for the quoted MICRO fraction and MACRO Boolean. We replay the six native severity fields.
- **Detailed adaptation.** The saved Chinese rubric matches the longer template in the pinned author's nested prompt file, after inserting persona, question, exact reply and two copies of the gold intent string. It reports FB as `OPB` and LF as `FM`. Both are mapped for presentation within this track. The template explicitly defines 0 as no error, 5 as extreme severity and Judge as holistic severity. Its output schema specifies a fraction despite one preceding sentence asking for a Boolean. All 139 Detailed receipts in this audit provided a valid fraction and a consistent Boolean whole-task field. [Detailed template](https://github.com/XueyangFeng/RPEval/blob/0f8bce80a03e6b86426485264b14ae7de49cc8f9/prompts/prompts_715.py#L837-L886)
- **Released Python entry.** The default Judge model key is `openai_41`. The executable prepends the repository root to the import path, so its `prompts_715` import resolves to the root short template. That template requests six numeric fields without Match, Full Match or severity direction. The code aggregates the fraction and Boolean when present, rounds and clips severity to 0–5 and uses per-field valid counts. Its Macro denominator includes dropped trials. This audit validates raw integer scale and compares methods on a common valid denominator per metric plus a joint-complete sensitivity panel. No scores were rounded, clipped, imputed or recovered from reasons. The saved short-template experiment remains a separate protocol sensitivity and cannot fill Judge omissions in the full rubrics. [Released evaluation entry](https://github.com/XueyangFeng/RPEval/blob/0f8bce80a03e6b86426485264b14ae7de49cc8f9/generation_task/eval_multi.py#L385-L459) · [Root short template](https://github.com/XueyangFeng/RPEval/blob/0f8bce80a03e6b86426485264b14ae7de49cc8f9/prompts_715.py#L68-L87) · [Existing release sensitivity](../source_balanced_release_crossover_v1/READOUT.md)

All scoring requests here used and returned `qwen3.8-flash` with the same service fingerprint, temperature 0 and an 8,192-token cap. They use the same full persona, query and gold intent within each task and rubric. Only the response slot varies. QAMC and RP generated together, with MemAdapter and Des2Gen from separate generation windows and Des2Gen from pre-existing drafts. The Qwen results are adapted development results. Existing GPT-4.1 task-delivery assessments use different rubrics and outcomes.

## Same-task results

The four-way intersection has 34 tasks from 34 source groups and 170 preference positions. Des2Gen has no frozen answer on one seven-position task. All five error severities and both accuracies exist on every shared task. Judge uses the common 23 Figure 14 tasks or the common 19 Detailed tasks. The six severity columns are means. Full numerators, method-specific missingness, paired Judge bounds and all-metric complete-case results are in [RESULTS.json](RESULTS.json).

### Reconstructed Figure 14, project Qwen

| Method | Micro-ACC ↑ | Macro-ACC ↑ | Judge ↓ | FB ↓ | UPB ↓ | RII ↓ | LF ↓ | VG ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| QAMC | 149/170 | 25/34 | 0.957 | 0.265 | 0.088 | 0.353 | 0.147 | 0.500 |
| RP reconstruction | 94/170 | 6/34 | 2.130 | 0.912 | 0.000 | 1.706 | 0.412 | 1.000 |
| MemAdapter adaptation | 70/170 | 4/34 | 2.957 | 1.088 | 0.059 | 2.324 | 0.500 | 2.706 |
| Des2Gen adaptation | 112/170 | 10/34 | 2.783 | 1.265 | 0.000 | 1.706 | 0.382 | 2.794 |

### Detailed, project Qwen

| Method | Micro-ACC ↑ | Macro-ACC ↑ | Judge ↓ | FB ↓ | UPB ↓ | RII ↓ | LF ↓ | VG ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| QAMC | 152/170 | 23/34 | 0.842 | 0.353 | 0.176 | 0.676 | 0.353 | 0.500 |
| RP reconstruction | 94/170 | 6/34 | 2.000 | 0.853 | 0.088 | 2.206 | 0.735 | 1.147 |
| MemAdapter adaptation | 66/170 | 3/34 | 3.158 | 1.235 | 0.176 | 2.971 | 0.794 | 2.647 |
| Des2Gen adaptation | 113/170 | 8/34 | 2.632 | 1.324 | 0.059 | 2.294 | 0.735 | 2.588 |

The 35-task pre-existing three-method panel has 177 positions. In QAMC/RP/MemAdapter order, Figure 14 Micro is 156/99/73, Macro is 26/6/4, and Judge is 22/52/72 over 24 common tasks. Detailed Micro is 159/99/70, Macro is 24/6/3, and Judge is 17/52/76 over 23 common tasks. The broader 150-task, 818-position five-method comparison remains archived Match evidence. This audit does not claim a matched severity table for those different draws. The paused 116-task complement never reached scoring. [Five-method archive](../integrated_external_league_v1/READOUT.md) · [Complement pause](../integrated_rpeval_complement_v2/PAUSE.md)

For all 34 shared answers, letting each missing Judge value independently span 0–5 gives QAMC-minus-RP summed severity bounds of [−66, −11] on Figure 14 and [−78, −23] on Detailed. The direction stays below zero against both other baselines as well. These are bounds on missing values for the current graded cohort. They do not estimate sampling uncertainty or performance under a different Judge.

## What should change next

QAMC's most consistent gains are lower redundant information and fewer overly personalized answers. In the four-way panel, Figure 14 rates QAMC nonzero for RII/UPB/LF/VG on 9/3/4/9 tasks and Detailed on 11/4/8/11. With nine driving-history tasks, Figure 14 LF totals are 4/4/8/6 in QAMC/RP/MemAdapter/Des2Gen order. Detailed totals are 10/12/10/8. The all-task feasibility advantage therefore gives little evidence for better implementation of driving constraints.

The saved answers distinguish two failures. An available venue-wide alcohol exclusion was weakened into advice about the user's own order or drinking emphasis. An available restriction on outdoor activities still allowed partly outdoor choices. A separate supporting preference was omitted when its source was absent from the writer request. The placement of these errors favors tracing source exposure and the action or entity governed by each retained condition before another gate search. A later controlled intervention should check whether it preserves the stated condition across the actual recommendations while protecting the observed FB and RII advantages. Use the original grades alongside case-level checks, since one rubric marked the menu-level failure fully correct. [Applicable-position traces](../integrated_fresh_rpeval_v1/RATIONALE_READOUT.md) · [Matched Des2Gen cases](../rpe_des2gen_matched_external_v1/READOUT.md)

The paper can lead with the published generative metric family on these matched development outputs. Keep the ABC result as an appendix diagnostic and the applicable-use shortfall visible in the main results and limitations. The 88-assignment independent study tested earlier QAMC-P; it does not validate this integrated version. [Earlier independent results](../formal_inventory_metadata_v1/FIRST_READ_RESULTS.md)

## Fixed-answer supplementary grading plan

1. Retain the original two tables and every archived receipt. For the current four-way intersection, the outstanding slots are 14 Figure 14 Judge fields (QAMC 5, RP 6, MemAdapter 1, Des2Gen 2) and 20 Detailed Judge fields (5, 6, 1, 8). No other metric on that intersection is absent. The missing Des2Gen answer stays outside both paired panels.
2. Prefer Figure 14 for any missing-field follow-up. Before dispatch, derive each original request again and search for a successful, exactly matching request, answer, sampling registration and service record on the same exposed cohort. Count exact distinct requests before launch. At most 14 Qwen requests when repeating those missing Judge slots with the same unchanged request contract, or 34 when separately completing both tracks. If the pinned route is unavailable, keep the holes or register a separate whole-panel grading run. Retain the first prespecified replay per slot, including omissions or invalid output. Show observed-only and supplemented Judge separately. Keep the other fields from their original receipts. Do not select scores after reading them.
3. For author-model sensitivity, freeze one GPT-4.1 Figure 14 judging contract for every method and score the same 136 available complete drafts (at most 34 × 4 evaluations before exact archive reuse). Publish all eight columns and track polarity, actual returned model, token cap, parsing, failed responses and common denominators. Report this as a fixed-answer author-model crossover. Any extra JSON contract or service discrepancy must be named. Keep it separate from the Qwen table and the released short scorer. No new writer requests, benchmarks, or reserved data are needed.

This turn ran no generator or evaluator. Use `python3.12 -B replay.py /path/to/qamc-contrastive --author-checkout /path/to/RPEval` to reproduce the aggregate. The optional author checkout must be at the pinned commit. The check validates all 35 frozen source frames, exact request receipts and return aliases, same draft across both rubrics, the published headline counts and author parser agreement on all 139 Detailed receipts. Outputs contain aggregate counts only.
