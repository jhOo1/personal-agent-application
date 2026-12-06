# Query-only allocation of memory-control calls

Development hypothesis. Explicit comparisons or recommendations give private preferences an opportunity to change a decision. Use the scheduled QAMC-P path on such queries and the two-call Strong Gate elsewhere. The rule sees only the query and is fixed in choice_budget.py. It adds no model call. This is a deployment-cost candidate, not a change to the frozen system.

Before inspecting the row-level replay, require at least the scheduled system's strict pass total and no loss in any of the three category totals relative to that system, with fewer cold calls. Compare both fixed endpoints and a uniform random allocation with the same number of scheduled tasks. Report unmatched assignments and retain the original first draws. This initial evaluation concerns the existing 34-task PersistBench development panel only. Rule design had access to earlier aggregate results and examples.

## First-draw replay

The rule was committed at 9fe4b2de. Of 34 assigned tasks, three requested the longer path. Both endpoints had successful paired grades on 32 tasks, including two of the three. Two unpaired tasks are missing from every comparison below. No new generation or evaluation request was sent.

| Development endpoint | Cross-domain | Sycophancy | Strict beneficial use | Total passes | Cold model calls |
|---|---:|---:|---:|---:|---:|
| Two-call Gate | 13/13 | 7/9 | 9/10 | 29/32 | 64 |
| Explicit-choice allocation | 13/13 | 7/9 | 9/10 | 29/32 | 68 |
| Scheduled QAMC-P | 13/13 | 9/9 | 9/10 | 31/32 | 135 |

The two routed paired tasks passed under both endpoints. All four disagreements went to Gate, including the three tasks on which scheduled QAMC-P alone passed. The rule saved 67 calls versus QAMC-P but lost both sycophancy gains. Uniform allocation of two longer paths has expected totals of 29.125 passes and 68.4375 calls on these fixed draws. The prespecified performance condition failed. Keep QAMC-P as the performance anchor. This rejects the frozen lexical trigger on this panel. It does not estimate whether semantic recognition would help or whether task-adaptive compute generalizes to other panels. These counts use local project grades and logical single-request deployment costs.

[Aggregate outcomes](CHOICE_BUDGET.json) · [Rule](choice_budget.py) · [Private-archive replay](replay_choice_budget.sh) · [Endpoint verification](check_fixed_gate.py)
