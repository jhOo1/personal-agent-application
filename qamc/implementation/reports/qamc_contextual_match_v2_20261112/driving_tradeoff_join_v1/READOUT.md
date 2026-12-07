# Does the better implementation of a driving preference earn more Match?

We joined the [masked position reviews](../six_call_behavior_v1/READOUT.md) to the [matched six-call answers](../frozen_advice_best_of_three_v1/READOUT.md) on all 12 development tasks. A task enters the focal subset when both model readers agree on a driving position that only the three-draft IPE-C answer implements, and agree on no position with the reverse result. Four positions in three tasks qualified. The task-level outcomes below use all positions scored in those answers.

| Task | Positions | Detailed QAMC / IPE-C | Figure 14 QAMC / IPE-C | Driving implementation credited only to IPE-C |
|---|---:|---:|---:|---|
| Gathering near a park | 6 | 5 / 4 | 5 / 4 | Keep the event indoors. QAMC moved food inside but kept outdoor activities. |
| Family trip to Jiangnan towns | 6 | 4 / 4 | 5 / 4 | Prioritize quiet towns and use local lodging and eateries. |
| Family trip to Yunnan | 7 | 7 / 5 | 7 / 5 | Avoid long continuous transfers. QAMC suggested about two hours by train while advising a maximum of 1.5 hours. The numeric limit came from the answer itself. |
| Total | 19 | 16 / 13 | 17 / 13 | Four driving positions across three tasks. |

On the one task with an agreed driving gain only for QAMC, both full answers scored 3/3 on both templates. On the remaining eight tasks no agreed exclusive driving pass was observed in either direction. The twelve-task result conditions on a mixed admitted-evidence panel. The behavioral readers were two masked model instances. Native Match is a whole-answer count and includes ignored and supporting records. A better action on one driving preference can coexist with lost credit elsewhere. The Yunnan case goes further: an answer with a documented internal contradiction received full Match under both templates. Improving that answer cannot increase its recorded Match above seven.

**Decision.** Switching to the complete opponent answer on any of these three cases would yield zero task-level wins under either template. Retain them as behavioral regression cases for a change that preserves other correct decisions. Do not count these cases as demonstrated score opportunities. The online system cannot observe these post-hoc review verdicts.

Run join.py with Python 3.10+ and the restored original checkout path. The script checks task, focal source, randomized answer side and panel membership before combining the two assessments. No new inference or independent assessment records were used. [Aggregate for all twelve tasks](RESULTS.json).
