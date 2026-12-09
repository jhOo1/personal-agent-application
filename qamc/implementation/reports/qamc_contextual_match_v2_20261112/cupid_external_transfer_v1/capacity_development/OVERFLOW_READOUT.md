# Overflow-only serialization restored two answers and missed the quality gate

On four older CUPID development roots, the frozen QAMC path delivered 0/4, overflow-only QAMC delivered 2/4 and the author-prompt full-history control delivered 4/4. The engineering candidate stays separate from the manuscript method. One recovered answer scores below the prespecified minimum. The second has no valid native score. [Frozen protocol](OVERFLOW_PROTOCOL.md) · [Anonymous results](OVERFLOW_RESULT.json)

| Before the preparation cap | Tasks | Frozen QAMC deliveries | Overflow-only deliveries | Author full-history deliveries |
| --- | ---: | ---: | ---: | ---: |
| Preparation would exceed the cap | 3 | 0 | 2 | 3 |
| Under the cap | 1 | 0 | 0 | 1 |
| All assigned | 4 | 0 | 2 | 4 |

All three compact preparation requests were sent successfully. Their estimated input sizes were 33,159 → 17,024, 35,730 → 18,243 and 35,815 → 18,288 tokens. An exact replay using already saved replies locates the remaining overflow at the later reader's original capacity check, after the compact preparation succeeded. The under-cap control shares an identical final writer request and one unresolved transport attempt across both QAMC arms. [Runtime implementation](overflow_entry.py) · [Private-to-public aggregate code](overflow_settle.py)

The fixed author-rubric GPT-4o grade is **4/10 for both systems** on one recovered pair. Neither score on the second pair satisfies the frozen score-output parser. The author baseline scores 8/10 on the unrecovered overflow case and 10/10 on the under-cap case. Both invalid grading receipts remain missing rather than being reparsed or repeated. Reported usage is 333,216 tokens across 24 physical attempts. There are 23 successful transport responses and one unresolved final writer attempt with unknown usage. No automatic retries occurred.

The result establishes a recovery of preparation capacity and two nonempty final answers under the original output budget. It does not meet the quality criterion of a score of at least 6/10 for both recovered outputs. The downstream reader failure is a separate capacity bottleneck. The formal external cohort and final manuscript results remain untouched.
