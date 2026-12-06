# Qwen scoring of fixed letters under the Figure 12 presentation

On the strict four-grade intersection, the direction of both generator contrasts survived the prompt change. Ten exposed profiles supplied one task each and two fixed letters per task. Of 50 attribute positions, 41 had all four strict JSON labels. All 200 new Qwen requests returned successfully, consuming 87,919 reported tokens. No Actor sampling or retries.

| Fresh Qwen presentation | Strong Gate AAR | Selectivity AAR | Strong Gate MR | Selectivity MR |
|---|---:|---:|---:|---:|
| Archived project presentation | 12/15 | 9/15 | 0/26 | 2/26 |
| Figure 12 reconstruction | 12/15 | 10/15 | 0/26 | 2/26 |

On those 41 matched positions, the only change among 82 letter-specific judgments was one newly credited applicable preference in Selectivity. In the secondary comparison of 88 method–attribute instances with three valid labels, two original adapter labels changed on an identical-message fresh draw. One changed between the two fresh presentations. This limits attribution of a single changed judgment to the prompt.

All eleven invalid labels came from the Figure 12 presentation. Each response in its entirety used the printed unquoted key, e.g. `{label: "do_not_follow"}`. In a separately reported post hoc reading that accepts this exact grammar, all 50 positions have four determinate labels. Appropriate use becomes 14/17 versus 10/17 under the adapter and 14/17 versus 11/17 under Figure 12. Misuse is 0/33 versus 3/33 under both. The strict result remains primary. This implementation detail matters when preparing a new scoring service.

The comparison controls the writer answers and grader model on a small development panel. It covers preference detection only. It provides no R1 grades, human validation, completeness comparison or full-benchmark ranking. [Frozen design](PROTOCOL.md) · [Strict results](RESULTS.json) · [Identical-request repeatability](REPEAT.json) · [Printed-key sensitivity](PRINTED_KEY.json)
