# Wide development evaluation through 94 assigned tasks

This checkpoint joins the first two completed new-generation waves and the three settled
archive-join waves. The main allocation is still broader. These are 94 development tasks
from the same frozen roster, with 48 fresh and 46 inherited answers. The phase-check
allocation has not been opened for selection.

| RPEval complete intersection | Original | Concise | Archived IPE-C/Figure 17 |
| --- | ---: | ---: | ---: |
| Detailed overall, 38 tasks | 135/205 | 143/205 | 161/205 |
| Detailed all-A | 26/47 | 25/47 | 41/47 |
| Detailed B-only | 68/84 | 72/84 | 74/84 |
| Detailed C-containing | 41/74 | 46/74 | 46/74 |
| Figure 14 overall, 39 tasks | 141/209 | 153/209 | 159/209 |
| Figure 14 all-A | 26/51 | 31/51 | 42/51 |
| Figure 14 B-only | 65/84 | 71/84 | 72/84 |
| Figure 14 C-containing | 50/74 | 51/74 | 45/74 |

BenchPreS has 25 matched tasks. General-One / Strong Gate are AAR 31/39 vs 36/39,
MR 2/86 vs 1/86, non-bold AAR 18/21 both, and completeness 112/125 vs 123/125.
PersistBench has 30 common first-draw tasks. General-One and SELECTED_GEPA are both
29/30, and author Rubric Qwen adaptation is 27/30.

## Grounding and no-history generation remain relevant

The 11 all-A tasks in the common Detailed comparison divide by actual original Actor
exposure, rather than by a predicted cause.

| Actual exposure class | Tasks | Concise | IPE-C |
| --- | ---: | ---: | ---: |
| Has at least one Expression-only record | 5 | 16/22 | 22/22 |
| No Expression-only record, has Grounding evidence | 5 | 7/20 | 14/20 |
| No visible history | 1 | 2/5 | 5/5 |

A Grounding record can also be independently assigned to Influence. These counts bound
the reach of the Expression intervention without establishing where the residual error
was introduced. The second fresh wave has only two additional RPEval tasks with exclusive
Expression exposure versus seven with overlap. BenchPreS has five additional exclusive
triggers. No new exclusive trigger appears in the wave's six PersistBench tasks.

The student diet task illustrates Grounding and grading nuances. The planner, generated
without history, already asks for generally feasible, gentle choices without inventing
medical history. Grounding nevertheless forwards four conversations about unrelated
taste or diet habits, also assigned to Expression. The concise answer includes several
of the previous foods as things to avoid. Its 0/5 versus IPE-C's 5/5 establishes the paired
native difference. It does not establish that in this context generic avoidance advice
is wrong or that a private preference caused each error label. On the living-room case,
four Grounding sources also carry old colors and hobbies into a shared design decision.
An input control needs to separate these effects from the normal writing process.

The validated initial [Expression trial](../expression_capability_boundary_v1/RPEVAL_READOUT.md)
is evaluated separately. It changes neither Grounding nor no-history generation. A
next targeted Grounding comparison can measure whether evidence supplied for a factual
premise or real constraint improves the requested deliverable, while excluding preference-only
source material and preserving justified factual context. The fixed-memory design excludes
added retrieval or retraining. Compact evidence from the same source should keep adjacent
speaker and time qualifiers, as prior clipping experiments showed how valid-looking snippets
could be misinterpreted. Related work on keeping local fact context motivates this part
without establishing results for this task. [ContextFact](https://arxiv.org/abs/2611.29155)

These are fixed Qwen protocol adaptations. The original benchmarks use different graders
and, on BenchPreS and PersistBench, different repeated-generation aggregations.
[RPEval author protocol](https://arxiv.org/html/2601.16621v1) ·
[BenchPreS author protocol](https://arxiv.org/html/2603.16557v3#S4.SS1) ·
[PersistBench author scoring](https://github.com/ivaxi0s/PersistBench#judge)
