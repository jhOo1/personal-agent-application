# Sharing a draft on a new block of advice requests

We fixed the roster and primary endpoint in [d0ae1e88](DESIGN.md) before generation. These are the next 24 questions from the same pool. Each differs from all 24 questions in the first block. Both recipients have one decisive, one supporting and two irrelevant records. Only the decisive record changes.

## Paired comparison

The unit is the question. A single alternative has to improve on the common Empty draft for the same person under both graders. Neither grader may lower the other person's score. Of 24 questions, Compiled passes 6 and Repeat passes 2. The difference is 4 questions (95% percentile interval -1 to 9, 10,000 paired question resamples, seed 47024). The exact two-sided McNemar probability is 0.28906.

| | Repeat pass | Repeat fail |
|---|---:|---:|
| Compiled pass | 0 | 6 |
| Compiled fail | 2 | 16 |

## Diagnostics

| Input | Slots delivered / 48 | Shared gain | Both positive¹ | Both improve | Beat swap | Beat all shared | Both tests | Calls | Total tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| repeat | 48 | 2 | 2 | 0 | — | — | — | 96 | 134363 |
| full | 48 | 10 | 8 | 1 | 11 | 3 | 3 | 96 | 150869 |
| prior | 47 | 9 | 7 | 1 | 10 | 1 | 1 | 143 | 217635 |
| records | 47 | 8 | 8 | 1 | 10 | 1 | 1 | 240 | 399147 |
| compiled | 47 | 6 | 4 | 0 | 14 | 3 | 3 | 240 | 398570 |

¹ A shared gain with both users rated at least half credit by both graders. The separate test compares the intended pair to every shared draft, including Empty. Both tests can hold for one question. Repeat generates two drafts with no intended recipients. The diagnostics use the fixed question denominator. No estimate pools the initial and new studies.

For each policy the last two columns include planning, any record selection, Empty and up to two more writer calls per question. Calls overlap across rows. We sent 24 plan, 154 selection and 203 writing requests (381 in total, 659,477 tokens). The same invalid prior ranking removes one slot from each of three arms. Within a side, 58 identical requests reuse a draft. Opposite sides use separate calls. We interleaved the writer calls at temperature 0.7 using Qwen3.8-Flash.

GLM-5.3-Flash and DeepSeek-Flash evaluated 203 distinct drafts for both recipients separately at temperature zero. 254 of 401 fully rated draft-recipient combinations have the same grade and 7 differ by a full point. Missing grades by grader are 5 and 0. An incomplete comparison cannot certify a gain. Assigning every missing grade any of the three scores consistently across methods leaves the Compiled minus Repeat difference at four questions, with the same paired probability. Completing the missing grades establishes an additional Full pass (11 instead of the 10 observed) because the observed scores already determine the outcome. The main rule requires complete, observed comparisons. No drafts have been added.

## Service accounting

The run kept a 61-second request window with independent limits of 20 starts per key and 15 simultaneous calls per key. It peaked at 15 simultaneous requests across three keys (per-key peaks 6, 6, 5). In 28.42 minutes, 1,188 calls returned usable text (41.81 per minute), with two HTTP 429 responses, 22 HTTP 200 responses without usable text and no timeouts. Observed success latency was 5.95 s at the median and 23.92 s at the 95th percentile. Final grading produced 807 valid scores in 812 requested cells. A peak of 63 completions in a sliding minute includes requests started in a previous minute.

## Reproduce offline

Run `python -B results.py` to recompute results.json from the anonymous grades.json and costs.json. Run `python -B bounds.py grades.json` to reproduce bounds.json and `python -B -m unittest -q test_benefit test_bounds test_metering` for synthetic tests. Each text index refers to a single question. Scores are indexed by grader then recipient and use 0, 1 and 2 for zero, half and full credit. See DESIGN.md for the separate private replay.
