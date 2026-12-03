# A grounding-conditioned writer clears its registered development screen

Each visible historical record must carry a grounding assignment for the deployed compact instruction to turn on. This is an upstream prediction about a record's use. The rule uses no author labels or benchmark identifier. Other writer inputs, the sampling budget and defaults follow the existing compact deployment. We verified requests through the normal entry on 151 RPEval, 31 BenchPreS and 34 PersistBench assignments. Of 73 previously eligible RPEval writer requests, 48 changed. The other two benchmarks retained their frozen paths. Offline author stratification counts 4 all-ignore, 7 supporting-only and 37 driving-preference tasks among the 48.

| Same 148 tasks and 802 positions | Detailed / Figure 14 Match | Joint pairs, supporting /28 | Joint pairs, driving /83 |
|---|---:|---:|---:|
| Frozen QAMC | 655 / 644 | 10 | 11 |
| Compact whenever previously eligible | 674 / 667 | 10 | 8 |
| Grounding-conditioned compact | 675 / 662 | 11 | 12 |

Joint success requires two fully correct answers under both local graders. Relative to frozen QAMC, the conditional writer won four pairs, lost two and tied 105. Omitting one conservative source group and removing all incident pairs leaves a net change between zero and three. Detailed overuse fell from 83 to 65, underuse rose from 49 to 53 and feasibility severity fell from 97 to 95. Figure 14 underuse rose from 23 to 24. Each total covers 148 tasks. Missing grades restrict the common table to 148 of 151 assignments.

Carry forward as a development candidate. It meets the registered positional and joint criteria. The joint advantage over the frozen system can disappear on source removal. Figure 14 position Match also remains five below unconditional compact. The grades came from the same archived executions used to derive the broad hypothesis; registering the selector before examining its subgroup scores does not make this a fresh evaluation. There were zero new model calls and no new input exposure. The grounded role need not represent a genuine hard constraint.

[Registered decision rule](GROUNDED_COMPACT_PROTOCOL.md) · [Executable writer](grounded_compact.py) · [Full aggregate](GROUNDED_COMPACT.json) · [Replay with private receipts](grounded_replay.sh).
