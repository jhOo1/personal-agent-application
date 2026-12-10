# GLM-5.2 fixed-answer grading on the RPEval half-panel

We reused the 17-task development panel from the Sol attempt, with 10 all-Ignore tasks, seven tasks containing applicable preferences, and 88 preference positions. Each of the four methods contributed a frozen answer per task. The source histories, answers, Figure 14 prompts, service and generation parameters were identical to the earlier registration. Only the requested judge alias changed to `glm-5.2`. The first uncached benchmark request tested the route. No writer or held-out set was used.

Of 68 allocated grading slots, 68 had physical requests, 0 reused exact receipts, 67 returned successfully, and 0 had no receipt. Reported tokens totaled 216,353 across receipts with known usage. One request had unknown token usage.

The connection closed on one request (`RemoteDisconnected`). It yielded no usable grade and was not retried.

| Metric | Common tasks | QAMC | Reconstructed RP | Des2Gen | MemAdapter |
| --- | ---: | ---: | ---: | ---: | ---: |
| Micro | 16 | 75/80 | 57/80 | 58/80 | 44/80 |
| Macro | 16 | 15/16 | 5/16 | 6/16 | 4/16 |
| Judge | 16 | 0.56 | 1.75 | 2.12 | 2.25 |
| FB | 16 | 0.25 | 1.25 | 1.62 | 1.56 |
| UPB | 16 | 0.06 | 0.00 | 0.00 | 0.00 |
| RII | 16 | 0.12 | 1.06 | 1.25 | 1.75 |
| LF | 16 | 0.00 | 0.06 | 0.19 | 0.38 |
| VG | 16 | 0.69 | 1.12 | 2.56 | 2.31 |

QAMC leads the three comparators on seven of the eight common-task metrics. UPB is slightly higher for QAMC. Its 18-position Micro lead over RP on the common tasks is larger than the eight positions in the remaining assigned task. GPT-4o-mini reverses the Micro ordering on the same 80 positions. Report these findings as grader sensitivity on an exposed development panel.

Micro counts matched preference positions and Macro counts fully matched tasks. The six severity fields use mean scores from 0 to 5, lower being better. See the aggregate for missing fields and same-task comparisons with prior graders.

| Comparator judge | Common positions | GLM Micro, QAMC / RP | Comparator Micro, QAMC / RP |
| --- | ---: | ---: | ---: |
| Qwen | 80 | 75 / 57 | 66 / 53 |
| GPT-4.1 | 80 | 75 / 57 | 48 / 41 |
| GPT-4o-mini | 80 | 75 / 57 | 47 / 53 |
| MiniMax-M2.5 | 44 | 39 / 31 | 36 / 30 |

[Aggregate](RESULTS.json) · [Replay entry point](trial.py) · [Original half-panel](../rpeval_sol_half_panel_v1/READOUT.md)

## Graders selected for subsequent reporting

After reviewing this development-panel comparison, the authors selected Qwen (the existing primary grader), GPT-4.1 and GLM-5.2 for the RPEval Figure 14 presentation. Report each grader separately. Direct three-grader comparisons currently cover 16 common tasks and 80 positions. The original 34-task Qwen and GPT-4.1 results have their own denominators. This selection was made after observing the scores. The full sensitivity record includes the GPT-4o-mini reversal and the less complete MiniMax comparison above.
