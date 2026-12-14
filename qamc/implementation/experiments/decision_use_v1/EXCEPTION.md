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
