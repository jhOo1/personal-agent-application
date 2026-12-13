# Do the same graders still see a tie?

The follow-up specified in 609ad507 reused all 95 available Compiled drafts. Two pairs were identical and one draft was missing. Each of 45 distinct pairs was assessed twice in opposite orders for each recipient by each grader. The judges returned a grade in 351 of 360 requests. They picked A 193 times and B 158 times. Neither selected a tie or insufficient information. All nine unparsed responses were from GLM.

## Tracking the original rating ties

In each block, ten questions had a strict advantage over swapping but a tied individual score under at least one grader. Each entry below traces the same recipient and grader who originally scored both drafts equally. Reversing the order checks one comparison. It does not add an independent observation.

| Block | Original ties | Intended draft | Other draft | Still tied | Order-sensitive | Incomplete |
|---|---:|---:|---:|---:|---:|---:|
| First | 14 | 11 | 1 | 0 | 1 | 1 |
| Second | 16 | 6 | 5 | 0 | 4 | 1 |

Of the 20 questions, both graders preferred the intended draft for both people under both orders on seven in the first block and three in the second. Even favorable completion of all missing judgments could raise these counts only to seven and four.

## Questions across both blocks

| Block | Assigned | Distinct drafts | Both favor intended | At least one favors other | Stable tie and no reversal | Uncertain | Identical | Missing draft |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| First | 24 | 22 | 13 | 1 | 0 | 8 | 2 | 0 |
| Second | 24 | 23 | 10 | 5 | 0 | 8 | 0 | 1 |

All five and three questions on which the intended pair had outscored every shared draft passed the new two-answer comparison. Favorable completion of the nine missing responses permits at most 13 and 12 wins among distinct pairs in the full blocks. The same two judges made both types of assessments. The paired task changes how they express preferences and leaves out the memory-free reference. It cannot establish which of three drafts a human would accept.

## Reproduction and resources

Run `python -B duels.py` and `python -B -m unittest test_duels` offline. The comparison order in duels.json is block, question, recipient, grader and order, using zero-based indices. Each grader sees only one history, in a fresh context. The first and second letters refer to display order. Judge index 0 is GLM and 1 is DeepSeek. The exact prompt is in prefer.py. Only labels and eligibility leave the private archive.

The existing three-key queue was exclusive. There were 378 transport attempts over 700.79 seconds, with 351 valid responses, 25 empty responses under HTTP 200, two 429s and zero timeouts. The mean rate was 30.05 usable judgments per minute. Successful latency was 6.59 s at the median and 28.27 s at the 95th percentile. The configured cap was 45 simultaneous calls with 20 starts per minute per key. The highest observed overlap was 20 overall. The per-key peaks of 7, 8 and 6 occurred at different times. No rolling minute exceeded 20 starts per key or 59 in total.
