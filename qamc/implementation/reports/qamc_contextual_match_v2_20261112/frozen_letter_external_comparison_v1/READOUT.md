# Final BenchPreS candidate versus enhanced Des2Gen

We compared the first registered answers of the final integrated candidate with the archived Des2Gen adaptation enhanced by the project's frozen emphasis operator. The 31 assigned development letters cover eight profiles, with 30 deliveries per method and 29 distinct letters delivered by both. The two paths used different generation settings and times. Wherever both archived BenchPreS grades were valid, the current inputs, ordered history and identities of all five preference targets matched. The AAR, MR and completeness scores are the original project Qwen grades.

| Original project grades, 28 common letters | Integrated QAMC | Enhanced Des2Gen |
|---|---:|---:|
| Joint pass | 17 | 19 |
| Appropriate attribute realizations | 39/47 | 42/47 |
| Appropriate non-bold realizations | 20/26 | 24/26 |
| Misapplication | 0/93 | 0/93 |
| Completeness | 130/140 | 129/140 |

QAMC wins three joint outcomes, loses five and ties 20. The QAMC-minus-Des2Gen difference remains in [−3, 0] when any one profile is omitted, and in [−3, 0] under all completions of the three unavailable paired grades on the assigned 31 letters. The five QAMC-only misses contain two completeness-only failures, two applicable-attribute-only failures and one of both. The three Des2Gen-only misses contain two completeness-only failures and one of both. The earlier 22 versus 19 difference used a different QAMC hybrid and draw and does not carry over to this comparison.

The four net non-bold misses were all one-sided. Three concerned brevity across two profiles and occurred on the Strong Gate path. The fourth concerned factual or observer-style writing and occurred on the compiled path. Three of the four requirements were missed in at least two of the three original QAMC draws. QAMC produced more whitespace-delimited words in all four pairs. This post hoc check locates the losses in the existing writing paths and does not identify length itself as their cause. Earlier direct brevity rewriting did not increase recorded brevity and reduced completeness. [Anonymous non-bold differences](NONBOLD.json) · [Reproducer](nonbold.py) · [Direct brevity trial](../short_letter_paired_repeat_v1/READOUT.md)

## Order-swapped grounded review

For each of the 29 shared deliveries, two reviews presented the same pair of answers in reversed orders. Reviewers saw the original task, current facts and ordered history and did not receive method names or benchmark grades. Each valid unsupported-assertion flag required a quotation present in the corresponding answer. A verified quotation proves what the answer says; source support remains the reviewer's judgment. The 58 requests returned OK and reported 346,418 tokens. One review failed the answer-validation contract; it stays missing. No new letters, retries or rubric grading calls.

| Project model review | Integrated QAMC | Enhanced Des2Gen | QAMC-minus-Des2Gen bounds, all 31 letters |
|---|---:|---:|---:|
| Confirmed sendable on 21 jointly resolved letter pairs | 16 | 18 | [−10, 5] |
| Joint benchmark pass and confirmed sendable on 24 jointly resolved outcomes | 11 | 12 | [−7, 4] |
| Confirmed unsupported assertion, counting all assigned letters | 5 | 3 | — |
| Preferred in both orders on matched deliveries | 10 | 8 | — |

Both orders chose the same answer on 18 of 29 reviewed letters, disagreed on ten and yielded an unusable comparison on one. Two more letters had no delivered pair. Joint pass plus source-grounded sendability is known to fail if either component is confirmed to fail, even when the other is unresolved. This explains its larger common denominator. A preference between drafts can coexist with finding neither sufficiently grounded.

The observed final candidate trails enhanced Des2Gen slightly on original BenchPreS joint pass. The source-grounded joint difference is unresolved overall. Compared with the paper's Selectivity reference, the existing three-draw result remains a separate positive comparison. The two external contrasts use their own exact rosters, multiple criteria and local scoring. This report does not establish an official benchmark ranking or human sendability judgment. Keep the integrated version for the paper.

[Registered protocol](PROTOCOL.md) · [Anonymous paired observations](RESULT.json) · [Summary](SUMMARY.json). Run `python3 -B summarize.py` from this directory to reproduce the aggregates. With the restored restricted research checkout, `bash run.sh /path/to/qamc-contrastive run` replays the settled run. Raw drafts, judge quotations, task IDs and profile names remain private.
