# Equal-call comparison on exposed RPEval development sources

On 12 distinct source groups (70 preference positions), the frozen QAMC candidate beat IPE-C with three Figure 17 drafts and a selector by 14 matched positions under Detailed and 9 under Figure 14. Each path used six model calls per task, excluding evaluation. Even choosing the best of the three IPE-C drafts after seeing each grader’s scores leaves gaps of 8 and 7 positions. This isolates a concrete limitation of spending the extra calls on this writer and selector. It does not identify which QAMC component produced the advantage.

| Qwen grading contract | IPE-C first | IPE-C selected | Best available draft in hindsight | Frozen QAMC | QAMC wins / ties / losses vs selected |
|---|---:|---:|---:|---:|---:|
| Detailed | 48/70 | 49/70 | 55/70 | 63/70 | 9 / 3 / 0 |
| Figure 14 | 52/70 | 53/70 | 55/70 | 62/70 | 8 / 3 / 1 |

Whole-task perfect scores (first / selected / frozen) were 1 / 2 / 6 and 2 / 2 / 5. Dropping any one source group leaves a matched-position lead of 11–14 or 7–10 respectively. All 12 assigned tasks had complete grades. The selector chose each draft four times, with zero invalid choices.

The roster was fixed without consulting scores, sampling 12 of 23 eligible exposed groups. Eligibility required at least one author-driving preference, an open archived IPE-C path and six calls in the frozen system. The denominator includes every preference position in those tasks. These results neither measure C-only accuracy nor cover history-closed failures. Both templates use the same project Qwen grader. The roster and reused answers are development assets, not an independent or official evaluation.

The 84 new calls all returned successfully (328,811 reported tokens). Alternative generation and selection used 106,829 tokens and evaluation used 221,982. Both pipelines also reuse archived work. Equality of call counts does not imply equal token counts, latency or fresh contemporaneous draws. No official, stage-review or sealed material was opened.

The [preregistered protocol](PROTOCOL.md) is in commit 3e750efa. Two local import conflicts were repaired before dispatch; neither attempt issued model requests. After private restoration, reproduce the aggregate without model calls with `python3 summarize.py /absolute/path/to/qamc-contrastive`. See the [machine-readable results](RESULTS.json), [full-panel cost](../frozen_advice_cost_v1/READOUT.md) and [five-system development comparison](../integrated_external_league_v1/READOUT.md).
