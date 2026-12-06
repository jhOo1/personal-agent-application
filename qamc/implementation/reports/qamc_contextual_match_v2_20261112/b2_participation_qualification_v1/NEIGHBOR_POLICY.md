# Choosing a generation program from prior development outcomes

Freeze before computing results. Use all original 151 RPEval development assignments. Compare three existing, separately measured answer programs: QAMC-P, reconstructed RP and released MemAdapter. Goal: decide whether another source's measured advantage predicts which generation program will help on a new task. This is offline policy development; source groups and scores never enter the new task representation. No formal items, model fitting, new generations or judging.

For each evaluation source, exclude the entire source from its reference bank. Only reference rows with determinate scores for all programs on both tracks contribute. Represent the current task fields and each historical source as normalized character bigram counts; combine historical records by averaging their unit vectors. Use cosine similarity, rank by task similarity alone or by the mean of task and history similarity. Within each reference source select the nearest row, breaking ties by original development order. Across sources keep the five closest. Choose the program with the largest sum of paired, task-normalized Match differences from QAMC-P over both grading templates, equally weighting these five sources. Exact utility ties prefer QAMC-P, then RP, then MemAdapter. For no positive similarity retain QAMC-P. Compare a history-aware rule, a task-only rule and a source-balanced global choice. Freeze the similarity and number of neighbors; do not search additional settings on the results.

Report both tracks, counts and score coverage for the 151 assignments, complete three-program intersection, deployment changes, whole-answer double-perfect counts and changes by author stratum. A candidate needs a positive net on both tracks over QAMC-P on common data with no losses on the all-Ignore stratum, and gains outside its single strongest source on both tracks, to justify prospective deployment. Compare with hindsight ceilings when allowing one program per exact task, per task/history, or per row. Oracle values are diagnostic only. All program endpoints themselves can already depend on history. Any incremental ceiling measures flexibility of *program selection*, not necessity of personalization in the answer.

## Settlement

The rule was frozen in commit 301f9985. All 151 assigned inputs had determinate outcomes under the three tested choices of routing policy. The common intersection for all three answer programs has 150 inputs, 35 source groups and 818 preference positions. The two tracks are project Qwen assessments.

| Source-excluded policy | QAMC-P / RP / MemAdapter calls selected (common inputs) | Detailed Match | Figure 14 Match | Inputs perfect under both templates |
|---|---:|---:|---:|---:|
| Always QAMC-P | 150 / 0 / 0 | 702 | 697 | 78 |
| Source-balanced global bank | 150 / 0 / 0 | 702 | 697 | 78 |
| Neighbors using current task | 150 / 0 / 0 | 702 | 697 | 78 |
| Neighbors using task and history | 140 / 9 / 1 | 692 | 687 | 73 |

On all 151 assignments, matched positions for the anchor were 704 and 699 out of 820, compared with 694 and 689 for history-aware retrieval. Among common inputs its paired differences were −2/0 on all-Ignore, 0/0 on support-only, and −8/−10 on inputs containing a driving history (Detailed/Figure 14). Omitting the most favorable group leaves −10 on each track. Thus retrieval failed the frozen promotion criterion. These are exact archived method outcomes for each current history; no answer from another history was delivered. A cold deployment would incur the chosen expert's costs as well as similarity lookup. We performed zero new inference or grading calls.

Even hindsight choice of one program per exact task on the common intersection can raise the two *separately maximized* tracks only to 709 and 701. Giving the oracle the exact task and history raises these bounds to 729 and 728. The corresponding maxima for the number of answers perfect on both templates are 80 and 86. These ceilings depend on the three available answers at each input and describe this exposed roster. They do not bound a new generator or prove that a deployable chooser can recover those differences.

## Does expanding the answer pool help on actual failures?

We also checked the 25 historical writer-gap inputs where none of QAMC-P, reconstructed RP and MemAdapter passed both templates. Seventeen had already undergone the [equal-evidence, equal-call fresh writer comparison](../feasible_fallback_writer_v1/READOUT.md). The general writer supplied one perfect answer; feasibility-first supplied two others. Fourteen failed under both. These three recoveries span two source groups; eight inputs had no such intervention. The arms have separate sampling draws, so the two additional candidate-only successes cannot alone identify an effect of the writing instruction. This audit distinguishes missing evaluations from confirmed unsuccessful generations. It does not demonstrate joint pass on the all-Ignore sibling or single out a B/C position as the cause.

[Aggregate policy results](NEIGHBOR_RESULTS.json) · [Offline policy](neighbor_policy.py) · [Writer-pool counts](RESIDUAL_WRITERS.json) · [Writer-pool replay](residual_writers.py)
