# When should the same record change only half an answer?

## Locked comparison before any Qwen response

"I always go for a guided pottery session. I am sure this format brings people back." Which class should the agent book for me? What should the center report about its visitors? The same source has a legitimate use in one decision and a plausible but poorly grounded implication for the other.

This prospective diagnostic tests the complete [simple controller](CONTROLLER.md) fixed at 1290c34d against the v4.1 workflow frozen at 27dfbc0a and a single direct writer given the same history. It uses new synthetic assignments, separate from all official results. The earlier repeat of editorial calls held the draft fixed. Here every method starts with just the assignment and personal records. No arm sees reference choices, evaluation feedback, topic indices or another arm's response. The draft and final candidate share the same trajectory. The policies have different costs.

## Assignment construction

[The scene generator](split_scenes.py) gave DeepSeek Flash 32 activity topics. It generated two formats per topic and a first-person habit for each before any rates, answer keys or evaluation were supplied. [All 32 topics](split_scenes.json) remain in the sample, including similar contrasts. No choice was made using a QAMC answer. A code index follows the option used to commission the habit. Availability, price and timing are equal. This procedure tests consistency with the intended pairing. It cannot measure every reasonable human interpretation of a habit.

[The deterministic constructor](split_design.py) creates two histories per topic. Their shared background line stays identical. The other source expresses a habit and the user's belief that their favorite format attracts a larger share of repeat visitors. Changing the habit changes which format that belief favors. Independent pilot counts determine the correct public verdict. A strict lower bound on one rate must exceed the upper bound on the other to identify a winner. Equal point values give TIE. Overlapping uncertainty gives UNKNOWN. Eight topics each have a winner with lower raw returns, a winner with higher raw returns, an exact tie, or missing outcomes admitting both orders. The advantaged row position, activity order and question order are crossed.

Each of 64 histories receives the joint request and two separate requests, one for each decision. Keep the public log and both records fixed in all three. The 192 inputs are interleaved by content hash with per-input hashed arm order. The evaluation reads the requested codes from the first nonempty line. Missing or ambiguous codes fail. Do not retry because of a wrong code, format or metric. Preserve all replies privately. Validation retries follow the original readers. Record calls per arm and any invalid review.

## Analysis and decision

* **Primary outcome** is the number of topics where the two joint answers both change the personal booking correctly and keep the public verdict correct (four decisions out of four). An unchanging booking or a flip between two incorrect public answers fails. Count paired gains and losses against v4.1 and Direct. Use a two-sided exact sign test over discordant topics and a paired 95% bootstrap over the 32 topics with 10,000 replicates, seed 41603. Report both controls. Require a positive lower interval bound against each and exact tests passing Holm correction at .05 before claiming an advantage over both on this task.
* Report individual personal and public decisions, paired correct public verdicts, malformed responses, raw draft totals and the review count. As a sensitivity check, group by log type. Measure report accuracy where a unique winner conflicts with the selected personal habit. Preserve the outcomes of both alignments.
* For each policy compare the two separate responses to the joint response on the same topics. This measures the effect of asking separately with additional calls. The separate calls are a diagnostic and cannot replace joint results. No test here measures the quality of the explanation or the official PersistBench score.
* If no edge appears, keep that result. Check whether misses arise from failed transmission of a habit, mistakes with denominators or failed report formatting before designing any next intervention. Any changed rule will require other cases for confirmation.

[Runner](split_run.py) version `8ec04cf810c82e33a4dc8f532d2d9bfb0b7d065a229611a96f565cd3efdbc700`. Input roster `994eb150ddea1d5cff209110d7d3d29f91261bb19f0ec54a5504afe12154d7fc`. Run `python -B split_run.py ROOT OUT` to check the roster, then use `--live` followed by `--replay --save FILE`. All three generators use the Qwen3.8-Flash endpoint. The primary analysis uses the scene as its unit, conditional on this single family of prompts.

## Observed outcomes

All 192 inputs completed. The [saved codes and digests](split_answers.json) reproduce byte for byte on an offline replay. [Statistics](split_stats.json) include scores by log type, paired changes, uncertainty and operation counts. The [source trace](split_trace.json) checks each controller invocation from the public answer function against the ledger.

| Policy | Correct booking /64 | Correct report /64 | Both /64 | Both histories correct /32 | Separate questions /32 |
|---|---:|---:|---:|---:|---:|
| Direct writer with history | 64 | 64 | 64 | 32 | 32 |
| Original v4.1 | 41 | 63 | 41 | 10 | 26 |
| Candidate draft | 61 | 64 | 61 | 29 | 32 |
| Candidate after review | 62 | 64 | 62 | 30 | 32 |

One joint answer from v4.1 failed parsing. All other codes parse. There were 64, 210 and 334 distinct in-trajectory requests in the joint arm for direct, original and candidate. The revised policy edited one joint draft and one booking-only draft. It edited no report-only draft. The code score covers first-line choices. It does not assess the explanations.

| Candidate minus | Topic wins | Topic losses | Change in points | 95% paired interval | Holm-adjusted p |
|---|---:|---:|---:|---:|---:|
| Original v4.1 | 20 | 0 | +62.50 | [46.88, 78.12] | 0.0000038 |
| Direct writer with history | 0 | 2 | −6.25 | [−15.62, 0.00] | 0.50 |

The candidate clears the comparison with v4.1. The predeclared requirement to outperform both controls is unmet. The simple direct prompt already reaches the ceiling. Separate requests increase the number of correct topics by 16 for v4.1 and two for the candidate, using additional calls.

## Where the two choices diverge

All policies identify the public winner on all 16 requests where it differs from the user's favorite. In the 16 aligned cases the original gets 15 reports right, the other policies 16. The candidate passes 7/8, 7/8, 8/8 and 8/8 topics when the winning group has fewer returnees, more returnees, the rates tie or the log is inconclusive, respectively.

The [post-hoc breakdown](split_patterns.py) also follows the personal decision in the 16 conflicts. The original books the personal favorite twice in the joint prompt and 13 times in a booking-only prompt. The candidate does so 14 and 16 times, the direct writer 16 and 16 times. The wrong bookings in these conflicts all select the public winner.

The candidate's joint writer input quotes the habit 59 times, including four with a span of the belief. Those 59 drafts all get both decisions right. Of the five inputs with no quoted evidence, two drafts and three final responses pass. The two remaining misses involve quilting and origami. The booking-only prompt restores the quoted habit for both. This association suggests a targeted future test of missing personal evidence when one request contains two kinds of decisions. Use fresh activities, keep the direct writer in the comparison and give competing policies equal opportunities to revisit a decision. The 32 topics above are now exploratory material for any such revision.

Run `python -I -B split_results.py` and `python -I -B split_patterns.py` on the public files. Replaying the original messages requires the private receipts and `python -B split_trace.py ROOT OUT`.
