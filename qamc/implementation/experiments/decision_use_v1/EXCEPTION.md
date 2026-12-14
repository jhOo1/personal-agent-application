# A local exception to a global decision

The advice results suggest two competing risks. Declining all history can drop a useful constraint. Reopening the entire profile can also change decisions the user never asked to personalize. Consider a second pass that returns every justified use only when they all trace to one record. A single record may have several uses. Several personal records may be present even when the supported uses agree on one.

## Rule

1. Run the frozen v4.1 writer and retain the route status. If its writer had history, keep the response exactly. No text, grade or benchmark metadata is inspected to make this decision.
2. On a task-only route, compute the task-conditioned optional-support packet. Count distinct source identifiers supporting explicit uses. With one source, deliver the response generated from that source and its uses. Otherwise retain the first response. There is no candidate reranking by quality.
3. Compare **Single** to **v4.1**, **Any** (open on any nonempty packet), **Fixed one** (hash choice of one supported record even when several qualify), **One record** (require the input history itself to contain one record) and **Plan** (on Single's triggers, send the outline without any evidence to the same writer). The last four conditions share the task-specific reading budget with Single. Generate once per distinct writer input within each presentation, and grade only after all answers are fixed. The first writer and another conditional read and write have a real cost relative to v4.1.

The idea was developed on the 52 general-route presentations and the 96-presentation extension. The test below uses no question string from those panels. It is a new comparison of the rule within a benchmark already used to develop v4.1. It is not a claim about unseen corpora.

## Confirmation plan

Include every remaining question string from the pinned RPEval release, with all of its profiles. The resulting 117 questions, 167 explicit/implicit pairs and 910 positions cover 204 single and 130 multiple presentations. No exclusions based on grades, importance or role. Use the same Qwen service, deployed specialist, validation and original paired evaluation contracts, with isolated call receipts. Record any incomplete outcomes or extra recovery. A profile can never transfer a writer response to a different profile. Respond to service or structural errors by resuming only failed entries, preserving every valid call.

The primary endpoint is the paired difference in Macro between Single and v4.1. Resample all presentations of each question together, 10,000 draws, seed 20261215. Require a positive lower 95% bound, nondecreasing Micro and no increase in mean severity or underuse. Compare against Plan to isolate the contribution of the admitted evidence. Compare against the three other controls to identify the value of source agreement. A gain over the specialist alone cannot establish superiority over these controls. Report both presentation styles and both profile sizes. This comparison covers 334 presentations. Keep development scores separate.

Run python -B exception_run.py ROOT OUT ASSETS --live then --replay --save FILE. Policy fingerprint 5cc6b3c95cf1e64529a79944b578f587bb203c68fa2a027005f729c4ee2b7382. Roster eb2d7f1059251769d6206233c885d8c4b1af6d5b0f65d9f5724d53b3b6f5b5e1.

## Development replay

The two earlier experiments already contained v4.1 and the optional-support response on every input. Replaying the reader on saved calls reproduces the v4.1 answer hash and the Support writer request hash on every presentation. The rows below route between those two observed responses. No new generations enter this table.

| Panel | Rule | Switched | Exact wins / losses vs v4.1 | Exact | Position hits | Sum of underuse | Sum of severity |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 20 questions | v4.1 | 0 | 0 / 0 | 31/52 | 73/104 | 69 | 96 |
| | Single | 8 | 6 / 0 | 37/52 | 79/104 | 40 | 73 |
| | Any | 15 | 7 / 3 | 35/52 | 64/104 | 26 | 77 |
| | Always use Support | 52 | 11 / 6 | 36/52 | 64/104 | 47 | 93 |
| 48 questions | v4.1 | 0 | 0 / 0 | 75/96 | 282/306 | 81 | 110 |
| | Single | 17 | 6 / 2 | 79/96 | 287/306 | 51 | 96 |
| | Any | 27 | 6 / 11 | 70/96 | 264/306 | 47 | 115 |
| | Always use Support | 96 | 11 / 20 | 66/96 | 256/306 | 44 | 140 |

On the second panel, opening the ten additional multi-source cases reduces underuse by another four points in aggregate but loses nine exact answers. This pattern motivated the locked test. Recompute with python -B exception_development.py exception_development.json --check exception_development_stats.json. The optional --recover ROOT OUT ASSETS verifies the masks against local receipts. Use exception_results.py separately for the confirmation.

Of the 25 switches by Single, 22 occur on single-record profiles. The three remaining cases contribute one net exact success. Thus a positive result against v4.1 still needs comparison with One record. That control isolates the difference on longer histories. Plan tests an outline without evidence. If the source carries a background-use instruction, withdrawing the source also withdraws that guidance.

## Cost accounting

Use python -B exception_cost.py exception.json exception_cost.json --check exception_cost_stats.json to check counts of model requests through delivery, excluding grading. With private receipts, --recover ROOT OUT ASSETS replays each policy, checking the recorded answer hash. Count distinct slot and request pairs within each presentation. Include unsuccessful structured-output attempts that led to a new request. Do not count transport retries, or repeated use of an identical request within a presentation. Shared calls across arms or presentations can reduce actual traffic relative to running each policy independently.

## Results on the 117 other question strings

The 334 inputs yielded complete outcomes for all six conditions. There were 241 denials. The second pass found no justified use in 139 of these, one source in 73, and multiple sources in 29. Of the 73 Single interventions, 67 already had only one input record.

| Condition | Changes | Exact /334 | Positions /910 | Severity | UPB | Calls per input |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v4.1 | 0 | 250 | 792 | 1.147 | 0.766 | 2.74 |
| Single | 73 | 264 | 805 | 1.072 | 0.416 | 5.99 |
| Any | 102 | 249 | 748 | 1.219 | 0.377 | 6.08 |
| Fixed one | 102 | 255 | 787 | 1.168 | 0.398 | 6.08 |
| One record | 67 | 266 | 808 | 1.048 | 0.419 | 5.97 |
| Plan | 73 | 255 | 797 | 1.165 | 0.728 | 5.99 |

Single gains 29 exact successes and loses 15 against v4.1. Its Macro gain of 4.19 points [−0.31, 9.01] misses the primary threshold. Micro increases by 1.43 [−0.27, 3.56]. Underuse falls by 0.350 [−0.52, −0.21] and severity by 0.075 [−0.23, 0.07]. Exact success improves by seven on each presentation style. Against Plan, Single reduces underuse by 0.311 [−0.47, −0.17], while its 2.69-point Macro difference has an interval of [−1.52, 7.27].

Against Any and Fixed one, Single gains 4.49 [2.03, 7.14] and 2.69 [0.59, 5.06] Macro points. Against One record it loses 0.60 [−1.81, 0.58]. On the six longer profiles where Single intervenes, one improves and three regress. In the 204 single-record presentations, both policies raise exact success from 157 to 173. This result motivates the [secondary full-panel description](PROFILE_COMPLETION.md). It does not establish an advantage for counting supported sources over the length check.

See the [anonymous comparison](exception.json), [paired intervals](exception_stats.json), [call counts](exception_cost.json) and [cost summary](exception_cost_stats.json). Recompute with python -B exception_results.py exception.json --check exception_stats.json.
