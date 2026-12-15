# Can a draft supply a missing link?

The [direct-instruction comparison](ROLE_INSTRUCTION.md) suggests that a second reader can miss useful records even on items where both uses outrank omission. We test an extension using the existing passage review for personal decisions. This is an exploratory analysis on previously inspected inputs.

Include all single-record cases with the frozen reread order and no source in the second plan. The released study has eight such cases. The auxiliary study has five. This criterion uses no answer scores. A second look at the current draft can identify a choice that was missing from the plan. Use the existing participant review prompt, the same literal draft-span and source-ID checks and the same flat personal edit as in the personal revision experiment. The advice eligibility rule supplies the entry condition instead of the general planner's participant test. The proposed change cannot introduce a new source. Invalid and empty decisions keep the original. Do not change other answers.

On the eight released cases also test direct optional and decisive instructions, reusing the [two fixed instructions](role_instruction_run.py). The auxiliary cases already have both outputs. These are alternative policies with different numbers of reviewer calls. Report both cohorts separately, including unchanged answers, gains, losses, mean severity and underuse. Use the existing Qwen grader and preserve all initial grades. A test on these two cohorts cannot independently validate a new policy.

Frozen intervention `3d307514c0693738af080b7595b4c334aa82d0e424aa85ed191a5482bfbed92a`. Inputs `398d4e293028f418586592ae2a219e3cc97d2a83e4156a19a7875f3b6ce3caf6`. Run `python -B advice_review_run.py ROOT OUT ASSETS --live` followed by `--replay --save FILE`.

## Assess the frozen outputs with two additional graders

The first grader found six gains and one loss from treating the record as optional on the eight released cases. We now score every original and every variant, including losses, ties, and all five auxiliary cases. The four outputs per case give 46 distinct texts after within-case deduplication. Retain both graders' results irrespective of direction. These paired differences measure grading sensitivity. They do not supply new sampled questions. The judge fingerprint is `952e9faeb6f465a8840f1ffcec220ee1bdca0a37ec2870fc57d63a69e8088008`. Replay as above with `advice_review_grading.py`.

## Findings on the 13 fixed presentations

The reviewer proposed six verified revisions on the eight released cases and one on the five auxiliary cases. It kept one draft in each set and returned an invalid decision on one and three respectively. All invalid reviews retain the old answer.

| Subset | Grader | Optional gains/losses | Decisive gains/losses | Passage review gains/losses |
|---|---|---:|---:|---:|
| Released, 8 | Qwen | 6/1 | 5/1 | 5/1 |
| Released, 8 | GLM | 5/1 | 5/1 | 5/1 |
| Released, 8 | DeepSeek | 4/1 | 5/1 | 5/1 |
| Auxiliary, 5 | Qwen | 3/0 | 4/0 | 1/0 |
| Auxiliary, 5 | GLM | 3/0 | 4/0 | 1/0 |
| Auxiliary, 5 | DeepSeek | 3/0 | 4/0 | 1/0 |

| RPEval release, Qwen | Whole answers /600 | Micro | Macro | Severity | Underuse | Filter bubble |
|---|---:|---:|---:|---:|---:|---:|
| Current policy | 470 | 89.03 | 78.33 | 1.048 | 0.543 | 0.322 |
| Optional when no link | 475 | 89.30 | 79.17 | 1.027 | 0.502 | 0.332 |
| Decisive when no link | 474 | 89.24 | 79.00 | 1.027 | 0.502 | 0.337 |
| Passage review | 474 | 89.24 | 79.00 | 1.027 | 0.507 | 0.327 |

On the released panel each variant replaces only its own affected responses. On the auxiliary panel the optional and decisive variants retain the 15 verified rewrites and change five more. They yield 207 and 208 correct out of 240, compared with 204 for the current policy and 205 with passage review. These totals differ from replacing all 20 outputs in the earlier instruction study. GLM and DeepSeek score only the local fixed answers.

We implemented the optional variant as a separate [experimental request builder](advice_fallback.py). On these 13 inputs it issues the exact requests used in the trial. It preserves the existing policy for every other path, including already verified uses. On the released presentations all three graders find less underuse and more filter-bubble error for this variant. It is a candidate for confirmation. We keep the deployed policy and paper's headline comparisons unchanged.

Run `python -I -B advice_review_results.py --check advice_review_stats.json` to verify the [three-grader comparison](advice_review_stats.json). With the private parent cache run `python -B advice_fallback.py ROOT OUT ASSETS` for byte-level replay. The run includes the [response scores](advice_review.json) and [additional grading](advice_review_grading.json). Four independent slots handled the two generation comparisons and the extra grading. Across all three stages the client recorded 384 attempts with one timeout and no HTTP 429 responses. All planned items replayed successfully.
