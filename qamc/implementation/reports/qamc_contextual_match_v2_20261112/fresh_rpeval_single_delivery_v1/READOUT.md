# Single-answer review finds a small completion gain on known RPEval sources

GPT-4.1 and Qwen each judged a net two more QAMC answers complete when assessing the current task without history. Both lower missing-grade bounds are positive, meeting the frozen task-only criterion. Scores are near ceiling. The result concerns complete delivery as rated by these models on fixed development answers. Relative answer preference, realization of valid memory and human utility are separate quantities.

| View | Assigned | Paired | QAMC complete | RP complete | QAMC-only / RP-only | All-assigned net bound |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Current task, GPT-4.1 | 35 | 34 | 33 | 31 | 3 / 1 | +1 to +2 |
| Current task, Qwen3.8-flash | 35 | 35 | 33 | 31 | 3 / 1 | +2 |
| Current task and original history, GPT-4.1 (applicable groups) | 14 | 13 | 13 | 12 | 1 / 0 | 0 to +1 |

Neither task-only reviewer found a completion difference in the five supporting-only groups. On the nine groups with a driving preference, the task-only bounds are +2 to +3 under GPT-4.1 and +2 under Qwen. The task-only reviewers did not see those histories. This pattern therefore does not show that a driving preference was realized. In the history-aware view, both systems passed 12 common tasks and the net gain can be zero after accounting for the unresolved grade.

The first audit used a paired choice and reversed both answer orders. One displayed-position result was dominated by A. Qwen's paired judgments did not establish a relative preference advantage. This follow-up changes the measurement to independent completion of each answer. Its positive result does not replace the inconclusive paired judgments. [Original pairwise audit](../fresh_rpeval_delivery_audit_v1/READOUT.md)

There were 168 unique scoring requests and no new generations. Two GPT-4.1 requests hit the output limit, one in each view, both on QAMC. Other requests produced valid grades and exact evidence excerpts. Reported usage was 291,083 tokens, with no unknown usage or retry. We left the original benchmark outputs and scores intact. The 35 source groups were exposed during prior development. No human assessment, independent evaluation or unsealed test case was added.

[Registered protocol](PROTOCOL.md) · [Anonymous result](RESULT.json) · [Paired counts](SUMMARY.json)

To reproduce with the restored restricted archive, run the following from the public checkout. No inference is dispatched.

```bash
study=qamc/implementation/reports/qamc_contextual_match_v2_20261112/fresh_rpeval_single_delivery_v1
bash "$study/run.sh" ../qamc-contrastive read | cmp - "$study/RESULT.json"
python3 -B "$study/summarize.py" "$study/RESULT.json" | cmp - "$study/SUMMARY.json"
```
