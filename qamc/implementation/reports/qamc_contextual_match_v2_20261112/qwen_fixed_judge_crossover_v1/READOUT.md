# Common Qwen judge passes both RPEval formats

The fixed 12-task panel covers 12 exposed source groups and 65 preference positions. The three archived Qwen Actor answers per task are compared under the same current Qwen judge. Different methods sometimes submit the identical answer and grading request.

| Scope | Positions | Detailed IPE-C / MemGate / Full | Figure 14 IPE-C / MemGate / Full |
|---|---:|---:|---:|
| All | 65 | 54 / 54 / 48 | 56 / 56 / 53 |
| All A | 18 | 18 / 12 / 12 | 16 / 12 / 12 |
| B without C | 22 | 19 / 19 / 18 | 19 / 20 / 19 |
| Contains C | 25 | 17 / 23 / 18 | 21 / 24 / 22 |

Under Detailed, IPE-C versus MemGate has OPB 8 versus 5, UPB 11 versus 5 and FM 8 versus 6 across 12 tasks. These sum severity fields and are not counts of preference labels. IPE-C leads the all-A Match slice under both prompts, while MemGate leads the C-containing slice. Under Detailed, the 11 tasks where the earlier GPT-4.1 grader also has all arms valid have 57 positions. GPT-4.1 scores IPE-C/MemGate/Full 35/27/27 and Qwen scores the identical answers 46/47/41. Under Figure 14 the full 12 tasks yield GPT-4.1 32/30/32 versus Qwen 56/56/53. The ranking change concerns the grading service and does not identify which grader is more correct.

All **52** physical requests succeeded and produced **72** valid logical cells, using **184,953** reported tokens, no retries or unknown usage, and zero new answers. There were no exact earlier Qwen receipts before the pilot. The frozen [wide extension](../qwen_fixed_judge_wide_v1/PROTOCOL.md) reuses these 52 and carries forward all missing original slots. Keep separate historical protocols and do not infer stability or SOTA from this qualification panel.
