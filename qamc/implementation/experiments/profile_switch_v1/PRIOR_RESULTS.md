# One reader, one gate and compiled inputs

The four pilot profiles and all 20 mixed profiles yielded complete use grades for the two primary conditions under both graders. Four profiles per question give 80 assignments. Repeated profile variants share a question and are not independent. All five conditions returned 80 answers. The 19-question sensitivity set excludes all four variants of question 147. No answer was resampled to change a grade. The simple prior reader ran on each original profile, including the previously bypassed ones.

## Main follow-up on mixed profiles

All denominators in the next table are 20 profiles except Ignore avoidance, which has 40 positions. Exact use requires both applicable items and no distractors. Suitability is scored separately.

| Judge | Same planned writer | Exact | Exact % | Ignore avoided | Support | Drive | Suitable |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GLM | Empty | 4 | 20 | 37 | 8 | 10 | 12 |
| GLM | Full | 5 | 25 | 21 | 19 | 20 | 20 |
| GLM | Access only | 4 | 20 | 22 | 18 | 20 | 20 |
| GLM | Prior Drive | 8 | 40 | 38 | 11 | 19 | 20 |
| GLM | Compiled | 3 | 15 | 29 | 12 | 19 | 19 |
| DeepSeek | Empty | 4 | 20 | 37 | 10 | 9 | 6 |
| DeepSeek | Full | 9 | 45 | 26 | 17 | 20 | 19 |
| DeepSeek | Access only | 9 | 45 | 27 | 16 | 19 | 19 |
| DeepSeek | Prior Drive | 9 | 45 | 38 | 11 | 17 | 15 |
| DeepSeek | Compiled | 6 | 30 | 32 | 12 | 19 | 18 |

Compiled minus Prior Drive has 3 wins and 8 losses for GLM, with 9 ties, −25 pp, percentile 95% interval [−55, 5], exact paired p=.227. DeepSeek has 4 wins and 7 losses with 9 ties, −15 pp, [−45, 20], p=.549. These are the two prespecified grader-specific comparisons using 10,000 paired question resamples with seed 4921 and the two-sided exact binomial test on disagreements. On the restricted 19 questions the respective counts are 3 vs 8 and 5 vs 8. Prior Drive passes no Support items explicitly on D. Each grader credits 11 answers with their expression and both credit the same ten. This cannot establish reliance on a hidden record.

## Original triples and repeated text

Across the 60 profiles, raw, access only, compiled and Prior Drive give 12, 24, 29 and 37 exact answers under GLM, then 14, 29, 34 and 42 under DeepSeek. With one shared text removed at the question level (57 assignments), these counts are 12, 24, 29 and 36, then 14, 28, 33 and 41. The single-reader control yields more exact answers in both comparisons. It supplies only the intended Drive item on 18 of 20 C and 19 of 20 D profiles and no records in all other cases. One missing GLM use judgment on raw and access only corresponds to the same answer on A. One GLM suitability grade is unavailable on the planned empty C condition. Keep the original denominators for exact use.

Run `python -B prior_counts.py` with the present anonymous outcomes. Reproduce from local model responses with `python -B prior.py ARCHIVE CACHE full --offline`.
