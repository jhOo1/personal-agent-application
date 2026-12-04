# Where full-delivery gains over empty history arise

RPEval entries below describe the historical mixed-grader archive. For the corrected Qwen comparison and its scope see the [scoring correction](JUDGE_IDENTITY_CORRECTION.md).

Use the frozen QAMC-P development entry (f84c90d) and the Figure 17 empty-history writer. Pair an all-ignore history with a distinct supporting-only or driving-containing history while requiring exact equality of the request, context and fixed facts. A pass requires perfect positional Match for each answer under both grading templates. Missing values are bounded: any observed imperfect grade proves the pair failed. No pair outcome is unresolved. Results describe the exposed development roster and compare deployed systems with different writers and computation.

| Second history | Pairs | Both pass | QAMC-P only | Empty only | Neither | Groups with net gain / tie / loss |
|---|---:|---:|---:|---:|---:|---:|
| Supporting only | 28 | 16 | 0 | 1 | 11 | 0 / 13 / 1 |
| Contains a driving preference | 86 | 4 | 16 | 0 | 66 | 8 / 18 / 0 |

The 16 additional driving-history pairs cover 12 distinct applicable-side assignments. In every additional pair the empty-history writer passed the all-ignore side and failed the other side. Omitting any single conservative source group leaves a net gain of 12 to 16 pairs. The equal-group mean of paired pass-rate differences is +17.6 percentage points across 26 groups. In the supporting stratum it is -7.1 points across 14 groups, and omitting any group leaves a net difference of -1 to 0 pairs. Source-group removal measures concentration; it does not create independent testing data. The two strata can share groups.

A failure on the driving-containing side could involve any position in that history. These counts cannot establish that a particular driving preference caused the new pass. They locate the improvement on the side of the request where history can legitimately matter, and show where even a high overall position score leaves substantial room for improvement.
