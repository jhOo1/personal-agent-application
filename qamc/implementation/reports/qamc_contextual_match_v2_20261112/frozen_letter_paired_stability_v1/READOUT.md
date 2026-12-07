# Paired stability of the frozen correspondence route

All 31 letters and eight profiles are exposed development sources. Each letter has three assigned deployments, each graded with the project Qwen adaptation. The first comparison uses the published 75 common draw positions. Each win or loss is a paired change in the binary joint criterion (all applicable preferences realized, no inapplicable use, full completeness). The reduced criterion retains completeness and every attribute check except nickname and bold. It is descriptive and does not replace the endpoint.

| Criterion and opponent | Frozen / opponent, 75 common | Wins / losses | Net in each draw | Net after omitting any one profile |
|---|---:|---:|---|---|
| Joint, Strong Gate | 47 / 45 | 7 / 5 | +1, −1, +2 | 0 to +3 |
| Joint, Selectivity | 47 / 21 | 33 / 7 | +10, +8, +8 | +20 to +26 |
| Reduced, Strong Gate | 49 / 46 | 7 / 4 | +1, −1, +3 | +1 to +3 |
| Reduced, Selectivity | 49 / 41 | 16 / 8 | +2, +3, +3 | +4 to +9 |

Including all draws graded for each pair separately gives joint 49/80 versus 48/80 for Gate and 49/79 versus 22/79 for Selectivity. The 75-draw comparison conditions on additional incumbent availability. The two extra net passes versus Gate should not be presented as a stable advantage.

## Missingness and repeatability

Enumerate both binary outcomes for every unavailable grade. If two policies selected the identical archived Gate draw, its missing outcome is shared. Within each letter, enumerate compatible triples before counting sources passing at least twice or all three times. Sum the per-letter extrema to bound the finite assigned cohort.

| Frozen minus opponent over all assignments | Net passes in 93 draws | Net majority-pass letters /31 | Net three-pass letters /31 |
|---|---:|---:|---:|
| Joint, Strong Gate | −2 to +5 | −1 to +1 | −1 to +2 |
| Joint, Selectivity | +19 to +38 | +11 to +17 | +4 to +10 |
| Reduced, Strong Gate | +2 to +9 | 0 to +2 | +2 to +5 |
| Reduced, Selectivity | +3 to +22 | +2 to +8 | +3 to +9 |

The reduction shrinks the frozen method's observed lead over Selectivity from 26 to eight. The direction survives all completions of missing grades even after the two attributes are removed. The remaining difference combines other preference decisions and task completeness. These bounds describe missing grades on this roster, not sampling uncertainty, and the eight profiles were used during development. No new calls, unseen allocations or official scores.

[Reproducer](analyze.py) · [Aggregate output](RESULTS.json) · [Frozen entry and version](../performance_freeze_v1/READOUT.md)
