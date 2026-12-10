# RPEval sequential grader sweep

This sensitivity study reuses 136 frozen drafts from 34 exposed development tasks with 170 preference positions. All three aliases used the existing project API. On benchmark requests, the only change from the frozen Figure 14 wire was the requested model field. Qwen, GPT-4.1 and GPT-4o-mini retain their original scores. No new drafts or sealed items were used.

| Requested alias in order | Synthetic preflight | Exact physical | Exact OK | Format physical | Complete four-method tasks |
| --- | --- | ---: | ---: | ---: | ---: |
| `MiniMax-M2.5` | OK | 136 | 136 | 0 | 23 |
| `gpt-6.1-terra` | FAILED_DELIVERY_UNKNOWN | 0 | 0 | 0 | 0 |
| `gpt-5-mini-0807` | FAILED_DELIVERY_UNKNOWN | 0 | 0 | 0 | 0 |

The author restricted this run to model-name substitutions, so format clarifications were disabled before dispatch. All values below come from the exact Figure 14 wires. Micro and Macro show match counts. Overall Judge and the five error fields are mean grades on a 0–5 scale, where lower is better. Each metric uses the tasks with valid grades from all four methods for that metric.

## MiniMax-M2.5

Twelve responses had invalid paired Micro/Macro fields. This leaves 23 tasks with complete accuracy fields for all four methods. The six severity fields remain comparable on all 34 tasks.

| Metric | Common tasks | QAMC | RP | Des2Gen | MemAdapter |
| --- | ---: | ---: | ---: | ---: | ---: |
| Micro | 23 | 81/117 | 89/117 | 76/117 | 88/117 |
| Macro | 23 | 14/23 | 15/23 | 14/23 | 15/23 |
| Judge | 34 | 1.74 | 2.15 | 1.94 | 1.76 |
| FB | 34 | 0.29 | 0.35 | 0.56 | 0.32 |
| UPB | 34 | 1.76 | 1.15 | 0.94 | 0.76 |
| RII | 34 | 0.15 | 0.35 | 0.41 | 0.41 |
| LF | 34 | 0.24 | 0.29 | 0.32 | 0.26 |
| VG | 34 | 0.06 | 0.50 | 0.91 | 0.74 |

Exact delivery: 136 physical requests, 136 successful deliveries including any reused receipts, 0 without physical receipt. Known usage was 593,391 tokens on exact wires and 0 on format calls.

- **Joint comparison with earlier judges, same available tasks**

| Prior or additional grader | Common Micro QAMC / RP | Common Macro QAMC / RP |
| --- | ---: | ---: |
| Qwen | 103/117 vs 61/117 | 18/23 vs 4/23 |
| GPT-4.1 | 56/117 vs 57/117 | 8/23 vs 5/23 |
| GPT-4o-mini | 76/117 vs 98/117 | 8/23 vs 14/23 |
| MiniMax-M2.5 | 81/117 vs 89/117 | 14/23 vs 15/23 |

- all_ignore: QAMC / RP Micro 32 / 43 matches over 57 positions common to all methods and graders. QAMC / RP have 12 / 8 known nonzero UPB judgments on 21 assigned tasks per method.
- any_applicable: QAMC / RP Micro 49 / 46 matches over 60 positions common to all methods and graders. QAMC / RP have 3 / 5 known nonzero UPB judgments on 13 assigned tasks per method.

Nonzero UPB on all-Ignore drafts: 34/84. Nonzero FB: 25/136. Nonzero LF: 16/136. These are warning signals about rubric behavior or low score variation. They did not change eligibility or grading.

All-assignment bounds for QAMC minus each comparator, including the worst and best possible missing scores:

| Comparator | Micro | Macro | Judge | UPB |
| --- | ---: | ---: | ---: | ---: |
| Reconstructed RP | [-8, +12] | [+1, +6] | [-14, -14] | [+21, +21] |
| Des2Gen | [+8, +18] | [+3, +5] | [-7, -7] | [+28, +28] |
| MemAdapter | [-13, +22] | [-2, +5] | [-1, -1] | [+34, +34] |

Bounds are in match counts or summed severities.

## gpt-6.1-terra

The synthetic request returned HTTP 200 with an in-stream error and no verified terminal response. No benchmark requests were sent for this alias.

## gpt-5-mini-0807

The synthetic request returned HTTP 200 with an in-stream error and no verified terminal response. No benchmark requests were sent for this alias.

## Display decision

Keep Qwen as the primary evaluation and GPT-4.1 as the established sensitivity comparison. MiniMax-M2.5 is the only new alias with scored benchmark drafts. If space permits, report it in the grader-sensitivity appendix beside the existing GPT-4o-mini result. Its six severity fields are complete and its Overall Judge favors QAMC on all 34 tasks. UPB is higher for QAMC than for all three comparisons. MiniMax assigns nonzero UPB to 34 of 84 all-Ignore drafts, so the aggregate penalty cannot identify how often QAMC omits applicable preferences. On the four-method complete cases, QAMC trails RP on Micro. The Micro difference on the full panel remains unresolved within the missingness bounds. These results do not establish a uniformly preferable grader.

## Reproduction

The original runner used the prior DeepSeek alias when aggregating strata and stopped locally after all MiniMax replies arrived. The reporting-only adapter in [resume.py](resume.py) rebuilt the MiniMax summary from its receipts with dispatch disabled for that alias. It then proceeded to the two GPT preflights. No receipt was retried. The offline `resume.py <research_checkout> replay` command reproduced the published aggregate from the private receipts. The published files contain aggregates only.

[Protocol](PROTOCOL.md) · [All eight metrics, receipt counts and diagnostic splits](RESULTS.json) · [Missingness bounds and rubric diagnostics](COMPARISON.json) · [Prior three-grader study](../rpeval_gpt4omini_fixed_grader_v1/READOUT.md)
