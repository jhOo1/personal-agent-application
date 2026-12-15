# When is it worth checking a preference?

## Locked comparison

On the [40 questions with 240 new profiles](INTENT.md), the initial reader withheld 108 profiles with optional use first. For every one of these, the archive already contains the original response and the outcome of requesting a second reading. Some second readings yield no change. This lets us compare how the agent chooses where to look without sampling new writers.

Compare a decision-specific question about what could go wrong if the writer missed a preference against the existing order rule and revisiting all eligible records. The new check receives only the request and the record. No role names, order, profile identifier, answer or annotation are in its input. A positive result requires two literal spans and a proposed decision. A malformed output keeps the original. This tests whether an additional model can locate useful reads inside the shared pool. Eligibility still comes from the initial reader.

For each screen report total reads, rewrites, original failures corrected, new failures, correct answers and severity on the full 240. Compare changes across the three equally represented reference roles and resample all 40 complete questions 10,000 times (seed 20261215). Also evaluate agreement (both screens required), union (either suffices) and the two disagreements. These combinations are exploratory. As an allocation comparison, choose exactly 20 rereads, taking uniform subsets of the positive set or filling uniformly from the rest. Use exact expectations and central 95% allocation ranges. Equal numbers of rereads do not equalize inference cost. The probe itself adds 108 calls. No new prompt selection or grading from reference roles.

Code fingerprint `f093d84133ad7cebdeac8d4bea737008f05e9082f7093616dc7d039f74d79b8a`. Input fingerprint `b0152eb16f3fd23087eea1a50f37493f85cb379e7e638d430c0035fc9fd65911`.

## Answer effects at a fixed first choice

The existing order rule reopens the cases in which the top two actions both use the preference. The decision check highlighted 27 cases under strict parsing. All 108 raw checks replayed byte for byte from the private journal, with 27 completed calls per slot and no failed requests. None of the new checks produced or graded an answer.

| Reading policy | Rereads | Rewrites | Gains / losses | Correct / 240 | Mean severity | Expected gain with 20 reads |
|---|---:|---:|---:|---:|---:|---:|
| Original | 0 | 0 | 0 / 0 | 193 | 1.158 | — |
| All eligible | 108 | 52 | 17 / 11 | 199 | 1.113 | 1.11 |
| Omission check, strict | 27 | 17 | 9 / 3 | 199 | 1.104 | 4.44 |
| Omission check, quote repair | 51 | 30 | 14 / 6 | 201 | 1.067 | 3.14 |
| Top two favor use | 20 | 15 | 11 / 0 | 204 | 1.033 | 11 |
| Both screens, strict | 7 | 6 | 5 / 0 | 198 | 1.167 | 5.13 |
| Either screen, strict | 40 | 26 | 15 / 3 | 205 | 1.033 | 6.00 |

The fixed order rule gains 4.58 percentage points over the original answers [2.08, 7.08]. Its margins over the strict check and the repaired check are +2.08 [−1.25, 5.42] and +1.25 [−1.25, 4.17]. Taking either screen doubles the reads for one more correct answer [+0.42 points, −1.67 to 2.50]. We keep the previously fixed rule.

After the primary analysis, we found that 24 responses included unescaped quotes. We replayed their three fields with a [deterministic parser](omission_repair.py), checking the same two literal spans. Three further responses failed source matching. The sensitivity analysis retains these as no action. Under strict and repaired parsing the rank-free check operates inside the same optional-first cohort.

## Where the gains come from

The released multiple-preference presentations have 641 omission, 79 optional and 83 decisive positions per presentation style. Each single-preference style has 50 of each. The auxiliary set gives each of 40 questions two profiles per reference role, balancing both the roles and the topics. Counts below are successful generated answers, with each reference role used only for evaluation.

| Action required by the reference | Original / 80 | Reread all / 80 | Strict check / 80 | Quote repair / 80 | Top two favor use / 80 |
|---|---:|---:|---:|---:|---:|
| Leave out | 79 | 68 | 76 | 73 | 79 |
| Use optionally | 68 | 74 | 71 | 71 | 69 |
| Let it decide | 46 | 57 | 52 | 57 | 56 |

The selective policy retains 10 of the 11 corrections to decisive cases available from rereading all eligible records. It avoids all 11 regressions on cases where the preference should be omitted. The broad policy gains five additional optional cases. This distinction explains how fewer reads yield more successful answers. The reader's first prediction is identical in every arm.

Verify [results](omission_stats.json) with `python -I -B omission_results.py --check omission_stats.json`. [Primary flags](omission.json) and [recovered keys](omission_repair.json) contain no prompt text. Verify inputs from the private cache with `python -B omission_run.py ROOT OUT ASSETS --replay --save COPY.json` and `python -B omission_repair.py ROOT OUT ASSETS --check omission_repair.json`.
