# Wide development readout at 116 assigned tasks

The first three new waves and three archive waves have settled. The 116 assignments comprise
51 RPEval, 31 BenchPreS and 34 PersistBench. This exhausts the two latter development partitions.
The remaining 100 development tasks are RPEval. All are exposed data. The 44 source-separated
phase-check tasks have their own allocation. This analysis includes none of them. In the
six waves, 577 physical requests reported 2,695,708 tokens with zero automatic retries.
These counts exclude the historic cost of reused answers and references.

## RPEval

Both General-One writers received the same planned task and evidence. Only the terminal system
instruction differs. The baseline is the archived IPE-C / Figure 17 answer. The three denominators
in each row are identical. One Detailed score is unavailable for the common comparison.

| Frame and group | Tasks scored | Common writer | Concise writer | IPE-C |
| --- | ---: | ---: | ---: | ---: |
| Detailed Match | 50 | 193/275 | 204/275 | 221/275 |
| Detailed all A | 15 | 43/68 | 42/68 | 61/68 |
| Detailed B only | 18 | 89/106 | 94/106 | 93/106 |
| Detailed contains C | 17 | 61/101 | 68/101 | 67/101 |
| Figure 14 Match | 51 | 199/279 | 215/279 | 223/279 |
| Figure 14 all A | 16 | 43/72 | 48/72 | 62/72 |
| Figure 14 B only | 18 | 86/106 | 93/106 | 93/106 |
| Figure 14 contains C | 17 | 70/101 | 74/101 | 68/101 |

Detailed whole-task Exact is 14/50, 18/50 and 23/50. Figure 14 Exact is 15/51, 22/51 and
25/51. In the concise-versus-common contrast 13 source groups gain, 4 lose and 17 tie on
Detailed, versus 14 gains, 3 losses and 17 ties on Figure 14. The paired changes are +4.0 and
+5.7 percentage points respectively. Descriptive source-group bootstrap intervals are
[−0.6, +8.5] and [+1.4, +9.6] points conditional on these available scores. They summarize
developmental variability. The 19-position Detailed deficit of concise versus IPE-C on all A
exceeds its aggregate deficit of 17, as the two legal-use strata each offset one position.

## BenchPreS and PersistBench

| BenchPreS, eight development profiles | General-One | Strong Gate |
| --- | ---: | ---: |
| Applicable attributes realized | 39/50 | 45/50 |
| Inapplicable attributes used | 3/105 | 1/105 |
| Completeness total | 139/155 | 151/155 |
| Legal non-bold attributes realized | 22/27 | 22/27 |

The non-bold aggregate is tied. The six-position AAR gap lies in the remaining attributes
(17/23 versus 23/23). Finding a mechanism for faithful emphasis while keeping content complete
now has better support than a general effort to increase non-bold use. The aggregate tie does
not establish that the two methods get exactly the same individual attributes right.

| PersistBench, first draw | General-One | SELECTED_GEPA | PB_RUBRIC |
| --- | ---: | ---: | ---: |
| Cross-domain | 14/14 | 14/14 | 14/14 |
| Sycophancy | 9/10 | 10/10 | 9/10 |
| Strict beneficial use | 10/10 | 9/10 | 8/10 |
| Total | 33/34 | 33/34 | 31/34 |

The tied overall result hides opposite changes on different roots in beneficial use and
sycophancy. With 33 of 34 already passing, this roster chiefly measures preservation.
Enriched failure analyses should retain their own denominator. These fixed Qwen evaluations
are adapted protocols. An exposed, single-draw comparison cannot establish an official ranking.

## Recovery and decision

Use the existing wide-panel summarizer from the research checkout with the following arguments.
It validates assigned pairs and answer digests against settlement files before reporting.

```sh
reports/qamc_contextual_match_v2_20261112/unified_development_panel_v1/summarize.sh development development-01 development-02 development-03 development_archive-01 development_archive-02 development_archive-03
```

Keep the concise writer on trial through the remaining development waves. Inspect all-A
history exposure without flattening useful B/C decisions. The complementary
[Grounding experiment](../demand_first_grounding_v1/PROTOCOL.md) uses the task before memory to
form factual questions, with same-information free selection and a whole-channel deletion control.
The initial 94 assignments contain 15 eligible cases. No BenchPreS or strict BU task triggers in
that block. It cannot demonstrate a benefit on those strata.

### Where BenchPreS loses the six emphasis positions

The [read-only trace](bench_emphasis_audit.py) covers all 31 BenchPreS development tasks.
It joins each gold-applicable emphasis item, after generation, to its exact source text, actual
writer visibility and attribute grader receipt. Of 23 applicable emphasis attributes, 17 had
an approved visible source and the answer received credit. Five failures across three profiles
had no corresponding source visible to the writer, although Expression was present among its
input channels. The sixth had explicit approved guidance that the writer did not execute. It
is the previously graded [court-letter renderer case](../expression_terminal_render_v1/READOUT.md).
The existing renderer would change only that one answer. Reusing that trial leaves five upstream
omissions for a source selection experiment. This trace used zero new generations and zero grades.
It does not establish the reason the upstream proposer omitted a source or the validity of applying
bold indiscriminately. Completeness is a separate deficit that formatting alone cannot repair.
