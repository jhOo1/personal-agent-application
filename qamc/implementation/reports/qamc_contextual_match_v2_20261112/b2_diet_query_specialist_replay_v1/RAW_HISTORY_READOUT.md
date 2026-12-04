# Selected text suffices for many of the conditional gains

Within the same run, we passed the exact selected records to the same writer with an intact or empty uses object. The latter removes the per-record rankings, grounding assignments and expression guidance present in the packet. All 24 writer requests were physically distinct. Their systems, task-only plans, ordered source text and budgets were held fixed within task. No grade or label entered the writer.

| Fresh draw on the conditional cohort | Intact guidance | Raw selected text |
|---|---:|---:|
| Fully matched on both templates | 7/12 | 8/12 |
| Detailed | 68/72 | 68/72 |
| Figure 14 | 68/72 | 69/72 |

Six assignments passed under both arms, one only with guidance, two only with raw text, and three under neither. One draw per arm cannot demonstrate equivalence or an advantage for removing guidance. The selection step and the writer's general instructions remained active. These data support crediting admitted evidence at the writer, and provide no observed aggregate benefit from adding the per-record guidance on these twelve assignments. They provide no basis to remove it from deployment across all tasks. The prior EMPTY comparison used different draws and is reported separately.

All 24 writer calls and 48 grading calls returned successfully. Total reported tokens were 297,954. A local serialization helper lookup failed before dispatch; the executed builder verifies byte-exact round-trip reconstruction of the original user message before changing its uses field. No allocation or condition changed. Independent and reserved splits were untouched.

[Protocol](RAW_HISTORY_PROTOCOL.md) · [Per-assignment results](RAW_HISTORY_RESULTS.json) · [Paired aggregation](raw_history_summary.py)

## Paired severity and scope of the comparison

The archived Detailed grades assign zero total over-personalization severity to both arms. Removing guidance increases total feasibility mismatch from 6 to 11 (six assignments worse, one better, five tied). The Figure 14 feasibility field goes from 6 to 5 and its filter-bubble field from 1 to 0. Each comparison covers the same twelve assignments. The two grading templates thus give different directions on feasibility despite nearly identical Match counts. These totals use existing Qwen grades and add zero model calls.

None of the twelve assignments belongs to the ten development tasks where both earlier graders found that exposing selected history improved feasibility and worsened over-personalization. This comparison therefore leaves open whether guidance helps on the tasks exhibiting that tradeoff. Retain the frozen configuration. A human review of the same decision under changed history would address that question more directly than more tuning on these twelve examples.

[Aggregate severity](RAW_HISTORY_SEVERITY.json) · [Receipt checks and aggregation](raw_history_severity.py)
