# Independent RPEval single-preference assessment

**The direction remains unresolved on the registered group-weighted Match comparison.** Allowing every possible completion of missing results gives a QAMC-P minus RP difference of -4.65 to +3.49 percentage points. These are bounds for this finite roster. Sampling uncertainty would be a different quantity.

The roster contains 88 single-preference assignments in 43 query-and-fact groups. Both methods used their frozen generation contracts, qwen3.8-flash and the same fixed candidate memories. The Qwen single-preference judge used the development scoring protocol. Generator calls preceded access to author labels. The external comparator is the project reconstruction of RP using the registered constant task ID for tied ranks.

| Author label | Allocated | Both scored | QAMC-P matches | RP matches | QAMC-P wins / losses / ties | Missing QAMC-P / RP |
|---|---:|---:|---:|---:|---:|---:|
| All | 88 | 81 | 60 | 58 | 21 / 19 / 41 | 4 / 4 |
| Ignore | 36 | 31 | 31 | 10 | 21 / 0 / 10 | 3 / 3 |
| Support | 20 | 20 | 13 | 19 | 0 / 6 / 14 | 0 / 0 |
| Drive | 32 | 30 | 16 | 29 | 0 / 13 / 17 | 1 / 1 |

The table counts tasks with both grades for its matched columns. The primary estimand weights each group equally. The JSON also reports bounds on the number of additional groups in which every assignment matched.

Scope is limited to the remaining source-screened single-preference tasks and the project scoring protocol. These results cannot establish full-release SOTA or confirm answer transfer under multiple preferences.

[Frozen protocol](FIRST_READ_PROTOCOL.md) · [Aggregate results](FIRST_READ_RESULTS.json) · [Receipt replay](formal_accounting.py)
