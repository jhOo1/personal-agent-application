# Does a second choice identify an omitted preference on new requests?

## Design frozen before the first response

Keep [the ranking rule](PRIORITY.md) at a3f0ea0d fixed. If v4.1 withheld a single record, a B > C > A ranking triggers a check for a grounded use. B indicates support, C indicates a decisive preference and A leaves the record unused. Only a grounded use can change the answer. No new feature, rule or threshold is fitted on this panel.

Draw 40 questions with two explicit records per role, each presented separately. The 240 assignments come from the public construction pool in the pinned RPEval archive. This is an additional diagnostic with author-generated roles, distinct from the 600 released evaluation assignments. Exclude the public test questions, the three earlier smoke questions, 20 profile substitutions and both 24-question history studies. Exclude near duplicate questions and records using the previous bidirectional 0.72 similarity rule on normalized characters, including within the new sample. Select by SHA-256 order. A single response never has access to other profiles, role labels or grading instructions.

Use Qwen for writing and the original single-preference grading template. The source pool provides the intended role but lacks an item-level explanation. Set this grading field to “未提供” (unavailable) uniformly. Grade after all responses for a presentation are fixed. For a withheld B-first record, evaluate the first-choice policy. On every validated rewrite also give the writer the same outline with either no evidence or the uncompiled record as a separate field. Share identical generation requests. For all non-triggering cases retain the control exactly. For the strict controls switch only on the strict rule's triggers, keeping the plan, writing prompt and call budget fixed. The broad policy on B > A > C serves as a secondary diagnostic.

Use whole-answer correctness as the primary endpoint. Average within question and resample 40 complete question groups with replacement, 10,000 draws using seed 20261215. Advance the strict rule if the lower paired 95% bound against v4.1 exceeds zero, mean overall severity and underuse do not increase, and net correct on the 80 Ignore cases decreases by at most two. Otherwise keep the incumbent. Estimate differences against flat records and the outline alone separately. Claim an advantage from structuring the record only with a positive lower bound over flat. Report changes by role, compare correct and incorrect transitions across the two B-first orders, and check how a policy favoring longer records would allocate the same number of rewrites. A switch's value and the value of its representation are distinct questions.

Use the original cap recovery and replay policy. Every valid response is immutable. No outcome-based replacement, new sampling or additional question after the trial starts. Account for any unrecoverable case before interpreting the results.

- Frozen run fingerprint `2875c6e76eaddb1ba62251d71a1420eb48513490c6c05aa987e3f57fa044edb7`
- Public roster fingerprint `a8c577ef1bf0792590bb5ad920a6f5ec546f82bca1d8449c60107ab57a997f13`
- Run `python -B intent_run.py ROOT OUT ASSETS --live` followed by `--replay --save FILE` for receipt verification.

## Length control

The longer-first check above was planned before generation. We also inspected source lengths and introduced the reverse direction during collection, before examining new scores. On the released explicit split, median lengths in Unicode characters are 22 for Drive, 46.5 for Support and 46 for Ignore. Here they are 61.5, 49.5 and 45 respectively. A rule that happens to prioritize short records faces a different ordering in this panel.

Within each presentation style, draw the same number of records from the withheld B-first pool as the ranking rule, sorted by ascending or descending length with label as a fixed tie breaker. Repeat within the pool that has grounded uses, matching the number of rewrites. In this second comparison every policy pays for all B-first reads. These checks use the same answer for each selected profile. They do not estimate token cost.

## Results

All 240 presentations replayed from the original requests and responses. The strict rule met all four advancement criteria. The source-pool experiment uses single records throughout, so the exact response and position hit rates coincide. Results below use Qwen as both writer and grader.

| Input policy | Reads | Rewrites | Ignore /80 | Support /80 | Drive /80 | Correct /240 | Accuracy | Severity | Underuse |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v4.1 | 0 | 0 | 79 | 68 | 46 | 193 | 80.42% | 1.158 | 0.833 |
| B first | 108 | 52 | 68 | 74 | 57 | 199 | 82.92% | 1.113 | 0.504 |
| B > C > A, plan alone | 20 | 15 | 79 | 69 | 48 | 196 | 81.67% | 1.154 | 0.821 |
| B > C > A, flat record | 20 | 15 | 79 | 69 | 54 | 202 | 84.17% | 1.046 | 0.658 |
| B > C > A, compiled | 20 | 15 | 79 | 69 | 56 | 204 | 85.00% | 1.033 | 0.638 |

**When the agent considers two uses more appropriate than abstention, a local second read can recover an overlooked requirement.** Among the B-first denials, a decisive preference occurs in 15/20 when C ranks second and 3/88 when A ranks second. Reopening the first group yields 11 gains and no losses in 15 changes across 13 questions. Reopening the second yields six gains and 11 losses in 37 changes. The first group accounts for ten additional correct Drive answers and one additional Support answer. No Ignore answer changes under the strict rule.

Against v4.1, the strict policy gains 4.58 points [2.08, 7.08]. Against Plan it gains 3.33 [1.25, 5.83]. Simply supplying the record explains much of this difference. The remaining 0.83-point margin over Flat [0.00, 2.08] misses the separate criterion for attributing an advantage to structured evidence. The margin over B first is 2.08 [−0.83, 5.00]. Intervals resample the 40 question groups.

The length check also separates the two sources. On the prior 600 inputs, favoring shorter grounded records produced 19 net gains against 22 with the order rule. On the new panel, matching 15 rewrites produces four net gains for shorter records and two for longer records, against 11 from the order. Matching 20 reads instead gives one, two and 11 net gains respectively.

Use `python -I -B intent_results.py intent.json --check intent_stats.json` to check the [paired results](intent_stats.json) from [individual scores](intent.json). Use `python -I -B length_probe.py --aux intent.json --check length_probe.json` for the [length comparison](length_probe.json). Both accept `--archive ASSETS/rp.zip` to repeat the corresponding input checks against the source archive.

## Secondary grader check

After the original analysis, fix the four drafts (v4.1, outline, flat and compiled) for each of the 15 strict rewrites. Verify their hashes by replaying the writer inputs before grading. Use GLM-5.3-Flash and DeepSeek Flash with the same single-record template, labels and missing explanation field. Retain every affected case, including ties under Qwen. Report scores on those 15 and the full-panel paired differences with question-level intervals. The 225 unchanged pairs have exactly the same response within a pair, hence zero difference under shared grading. The extra graders cannot estimate absolute accuracy over the 240 cases. Check agreement against Qwen over these 60 response slots only. Freeze grading fingerprint `f45fc74a76fff766fec5f4d0da819437ce1326b7090fd28dd8786ac9a4e22d02`.

### Grading the same answers

The four middle columns give exact successes out of 15. The rightmost column gives the change from v4.1 over 240 cases, in percentage points with 95% intervals clustered by source question.

| Judge | v4.1 | Plan | Flat | Compiled | Paired change |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qwen3.8-Flash | 4 | 7 | 13 | 15 | +4.58 [2.08, 7.08] |
| GLM-5.3-Flash | 5 | 6 | 14 | 15 | +4.17 [1.67, 6.67] |
| DeepSeek Flash | 4 | 4 | 12 | 13 | +3.75 [1.67, 5.83] |

All three judges saw improvement on the same seven cases. None marked a v4.1 success as a failure under the strict policy. Across 60 response slots, GLM agreed with Qwen on 57 exact pass/fail decisions and DeepSeek on 52. All three judges saw only one or two additional successes over giving the writer the raw record. The strongest evidence is for deciding when to restore access to a preference.

Run `python -I -B intent_grading_results.py intent_grading.json --check intent_grading_stats.json` to reproduce the [paired differences](intent_grading_stats.json) from the [fixed-answer ratings](intent_grading.json) and the original [Qwen ratings](intent.json).

## One question, two reasons to personalize

[Standalone vector figure](output/pdf/second_choice.pdf) · [Plot source](preference_figure.py). Run `python -B preference_figure.py` with ReportLab to check and render the counts.

**Suggested caption.** The second choice distinguishes two preferences ranked as optional support. (A) One anniversary request with two alternative profiles, translated and paraphrased from the auxiliary RPEval sample. (B) Changes after a second read on the 71 profiles whose questions admit both orders. (C) Net change in correct answers across 240 profiles. Each control allocates the same number of reads or rewrites per question uniformly. Whiskers show the central 95% of all such allocations.

Consider a request for a romantic anniversary dinner at home. One cook accepts only uncomplicated recipes, even on special occasions. Another often enjoys spicy food. Both records rank first as Support and both initially stay out of the response. In the first case the reader ranks Drive second. A second look yields a menu built around short preparation times, correcting a missed requirement. In the other case the reader ranks Ignore second. Restoring the record brings a taste for spicy food into a menu that previously passed, and the reference calls for leaving this preference unused. The strict policy preserves the original response. These are two separate profiles on source question 6, with anonymous keys `ddb15bc35fe5ddbb` and `629a23b92ea77169`. We chose the example after grading.

In the 17 questions with both rankings, rereading the 20 B > C > A cases gains 11 correct answers and loses none. Rereading the 51 B > A > C cases gains two and loses nine. The question and the first choice both stay fixed within each group.

### Can the rule win just by spending more reads on easier questions?

In this retrospective analysis, keep the exact number of reads within each question. Use every size-matched subset of that question's withheld B-first profiles with equal weight. The broader policy already generated all necessary outcomes. A second check authorizes all 108 reads and fixes only the number of rewrites among the 52 grounded uses, again separately for each question.

| Fixed budget per question | Net correct, ranking | Expected net, uniform | Central 95% of allocations | Ranking minus expectation, points [95% CI] |
| --- | ---: | ---: | ---: | ---: |
| 20 reads in total | 11 | 1.62 | [−3, 6] | +3.91 [1.86, 6.17] |
| 15 rewrites in total | 11 | 3.33 | [−1, 8] | +3.19 [1.32, 5.35] |

The allocation ranges are exact conditional counts on the observed responses. The last column resamples all 40 question groups 10,000 times and measures accuracy over all 240 presentations. Both controls condition on the question-level budgets of the ranking policy. This isolates the choice of which profile to reconsider within each question. The comparison holds counts fixed, with no matching on token usage.

Recompute the [allocation results](within_question.json) using `python -I -B within_question.py --check within_question.json`.

### What if the two policies also spend the same number of model calls?

Reconsidering a profile can require more than one model call. We replayed the private requests for all 240 presentations. The original answers took 624 distinct generation requests. Reconsidering all 108 withheld Support-first profiles takes another 464 reader calls and 52 rewrites, adding six correct answers on net. Selecting the 20 profiles with Drive second takes 92 reader calls and 15 rewrites, adding 11.

Starting from the per-question read quotas above, we counted every subset combination that also uses exactly 107 extra model requests. There are 459,006,952 such allocations. Conditioning further on exactly 15 writer calls leaves 150,923,618 allocations. Under a uniform draw from this last set, the expected net improvement is **3.35 answers**, with the central 95% of allocations between −1 and +8. The ranking policy gains 11. This is a retrospective comparison. The costs and results for all alternatives are known from the first-choice study. A live agent would not know how many calls an untried read will take.

Calls count distinct request and slot pairs within each presentation, including format retries. Grade requests and transport retries are excluded. Token lengths can vary. Verify the [request counts](matched_calls.json) and [conditional distribution](matched_calls_stats.json) with `python -I -B matched_calls.py matched_calls.json --check matched_calls_stats.json`. To reconstruct calls from private receipts, omit `-I` and add `--recover ROOT OUT ASSETS`.
