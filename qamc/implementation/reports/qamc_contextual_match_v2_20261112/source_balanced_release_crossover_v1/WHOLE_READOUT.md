# Does the positional advantage carry over to complete tasks?

We recovered the actual boolean full_match from the archived Detailed Qwen reply for each of 104 available answers. Of 35 development source groups, 34 had complete three-way results. All 102 flags on the common tasks agreed with the numerator equaling the assigned number of positions. All denominators matched the source inventory.

| Assigned stratum | Common tasks | Integrated QAMC | Reconstructed RP | Adapted MemAdapter |
|---|---:|---:|---:|---:|
| All ignore | 20 | 19 | 6 | 2 |
| At least one supporting, no driving | 5 | 3 | 0 | 0 |
| Contains driving | 9 | 1 | 0 | 0 |
| Total | 34 | 23 | 6 | 2 |

For the binary full-answer outcome QAMC won 17, tied 17 and lost zero against RP. Against MemAdapter the counts were 21, 13 and zero. Thirteen of the 17 additional complete answers over RP were all-ignore tasks. On the nine driving-containing tasks all three methods failed eight in common. QAMC missed one position on three of those eight, two positions on three, three on one and four on one. The stored counts alone cannot identify whether the missed position was the driving constraint.

This is a post-hoc whole-task readout of existing development answers. A full Match indicates agreement on the entire preference policy under this positional evaluator. The separate current-task delivery comparison can prefer a different answer. The authors' short template does not request this boolean. No new generations or evaluation calls were made.

[Anonymous grades](WHOLE_ROWS.json) · [Paired tables](WHOLE_RESULT.json) · [Offline aggregation](whole_summary.py) · [Exact-receipt recovery](whole_answer.py) · [Direct delivery comparison](DELIVERY_READOUT.md)
