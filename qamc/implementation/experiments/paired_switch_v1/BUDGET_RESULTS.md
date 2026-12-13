# Changing memory input at fixed marginal writer cost

The protocol in REPEAT.md and EQ.md uses all 24 existing two-user questions. We matched 24 plans, 96 original terminal requests and 624 original rating cells before adding one call for each of two users and two policies per question. The 96 new deliveries and 384 new rating slots belong to this follow-up only. We keep the distinct texts in the same order within each question across raters. The anonymous ledger contains local indices and ratings only.

Every question starts with Empty and one draft per user from the indicated policy. Repeat adds two more from that same policy. Switch adds two from the other policy. New calls are interleaved. All 120 slots per expanded pool were delivered. There were 114 distinct texts for both Compiled comparisons, 120 for both Full comparisons and 196 in the union across questions. Each grader has 392 profile-by-text cells, of which one GLM rating and no DeepSeek ratings are unavailable. Unavailable ratings receive zero.

## Separate and shared choices

Each cell shows S / P on the 48-point scale. S chooses a single answer for both profiles per question. P can choose separately. Intervals use 10,000 paired question bootstrap draws. The last column shows questions crossing from equality to strict P>S and in the other direction, relative to Start.

| Start | Grader | Original | Repeat | Switch | Switch minus Repeat, P [95% interval] | Repeat transitions | Switch transitions |
|---|---|---:|---:|---:|---:|---:|---:|
| Compiled | GLM | 35.5 / 41 | 39 / 42.5 | 39.5 / 45.5 | 3 [−0.5, 7.5] | 1 / 4 | 3 / 2 |
| Compiled | DeepSeek | 29 / 33.5 | 34 / 38 | 34 / 41.5 | 3.5 [−0.5, 8.5] | 4 / 4 | 7 / 1 |
| Full | GLM | 35.5 / 43.5 | 38.5 / 44.5 | 40 / 45.5 | 1 [−1, 3] | 1 / 3 | 1 / 5 |
| Full | DeepSeek | 29 / 35.5 | 33 / 41 | 34.5 / 42 | 1 [−1.5, 3.5] | 4 / 1 | 6 / 3 |

## Using one grader to select and the other to score

Average tied optima uniformly over distinct answers, then average both directions by question. From Compiled, repeat versus original gains 1.94 [0.16, 3.87] and switch versus original gains 4.42 [0.70, 9.09]. The direct paired contrast is 2.48 [−1.48, 7.31], with 2.56 for GLM selecting and 2.41 for DeepSeek selecting. From Full it is 1.70 [−0.03, 3.65], with 1.62 and 1.79 respectively. Both expansions improve the primary point estimates. The differences between them remain uncertain.

If the single missing rating is given full credit, GLM's first contrast becomes 2.5 [−1, 7] and the corresponding two-direction mean becomes 2.36 [−1.58, 7.16]. The marginal budget matches the new writer calls. All original plans and initial answers stay fixed. These are finite choices among recorded drafts.

Run `python -B budget_panel.py` for the linked primary analysis and `python -B equal_budget.py ledger.json` for all views and transitions. For the sensitivity endpoint set the null entry at ledger[13]['scores'][2][0][1] to 2 in memory before calling equal_budget.report.
