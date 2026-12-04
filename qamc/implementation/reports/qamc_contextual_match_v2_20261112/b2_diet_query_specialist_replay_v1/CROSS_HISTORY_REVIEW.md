# Human check of shared answers across histories

The existing 56 masked KEEP/EMPTY comparisons change the answer while holding one evaluation history fixed. They ask whether the admitted packet helped on that task. A shared-answer witness requires the identical answer to be acceptable with each of two different histories.

On the exposed 216-task development roster, 72 eligible pairs have identical query, context and facts, distinct histories, a decision-driving history with both fixed-writer deliveries available, and an all-ignore partner. The sampler retains one pair per source group by a fixed hash of the two identifiers, without consulting scores. All 24 eligible groups enter. Each of the two original answers is evaluated against both histories. EMPTY supplies the within-writer control for answers already useful without the admitted packet.

Four separately randomized forms contain 24 cells each. A reviewer sees each request only once and receives only the assigned history and answer. A coordinator keeps the private mapping separate. Record pass, fail or uncertain with a decisive action and rationale. Count a confirmed witness only when the same answer passes both histories. Compare KEEP and EMPTY on the driving history to assess discovery; compare their witness frequencies separately. Neither answer passing both histories leaves open whether another shared answer exists. With one rating per cell reviewer disagreement is unmeasured; independently replicate the four forms before treating a contested witness as calibrated.

Private packet construction completed. No human ratings collected at preparation. Public materials contain the sampler and protocol only.

## Frozen scoring

Keep untouched originals with the coordinator. Collect each reviewer's edited JSONL under its original filename in a separate return directory. Run `python3 score_cross_history.py ORIGINAL RETURNED`. Absent forms, absent rows and blank decisions remain missing. Explicit uncertainty is recorded separately. Both receive the full range of possible binary outcomes. Submitted decisions require a reason and a decisive action. Altered inputs and duplicate or misplaced items invalidate the return.

For each family, compute the KEEP minus EMPTY pass difference on the driving history, whether each answer passes both histories, and whether KEEP passes both while EMPTY fails on the driving history. The last count directly tests discovery and transfer on the same family. Compute bounds per outcome by enumerating all completions of the four decisions within each family, then adding family minima and maxima. These are finite-roster missingness bounds. The 24-family denominator remains fixed.

## Archived automatic reference on the identical 24 families

After packet allocation and scoring rules were fixed, we joined the private coordinator key to the existing Qwen two-template own-history and cross-history grades. Every enrolled assignment has a unique task/history key in the archive. The aggregate uses no reviewer decisions or new judge calls. Six families have an EMPTY failure and a KEEP pass at home, with that same KEEP answer also passing on the all-ignore partner. In one additional family both answers pass at home and KEEP passes on the partner. The other 17 have two own-history failures, which already rule out shared success of either observed answer under this rubric. No direct away-history verdict is implied by a home failure. Thus all six recorded home repairs also transfer on this selected panel; six of 24 is the unconditional frequency on this roster, not a population estimate. The sample requires an available answer in both arms and one eligible ignore partner and weights each represented source once. This reference is for coordinator analysis after human returns; reviewers receive only their assigned forms.

[Aggregate reference](CROSS_HISTORY_AUTOMATIC_REFERENCE.json) · [Recompute with the original private key](cross_history_automatic_reference.py)

### Sensitivity to the representative pair

Across all 72 eligible pairs, the archived two-template Qwen grades confirm joint repair and transfer on 12, involving ten distinct driving-history assignments. Four source groups show the event for every eligible pair, four for only some pairs, and sixteen for none. Consequently choosing any one pair per source yields between four and eight events among 24. The frozen allocation has six. Uniform choice within each source would give an expected 94/15 events (6.27), computed exactly from source frequencies. The 4–8 interval describes selection among these specific pairs under unchanged grades. It includes neither grader disagreement nor uncertainty about other source populations. The review roster and masked forms remain fixed. [Aggregate counts](REVIEW_ROSTER_SENSITIVITY.json) · [Calculation](review_roster_sensitivity.py)

For offline collection run `python3 render_cross_history_forms.py ORIGINAL NEW_PRIVATE_FOLDER`. Each generated HTML file contains only its reviewer's 24 masked cells and runs locally. Give each reviewer one file. They can export and restore progress, and return the JSONL under its original filename. Store returns separately from the untouched original forms. Only the coordinator needs the key.

### Partial credit among strict home failures

We selected the 17 frozen families where both original deliveries fail the Qwen two-template home criterion. On identical deliveries with complete grading for both arms and both judges, the Detailed KEEP minus EMPTY change is −6 matched positions under Qwen and +16 under GPT-4.1 (16 tasks, 99 positions). Six tasks lose matches under Qwen while gaining under GPT-4.1. Figure 14 gives +3 and +20 (16 tasks, 97 positions). Across the 15 tasks with all four comparisons, two gain under both judges on both templates and none lose under all four. The two track-specific task sets differ. These are within-roster, evaluator-conditional differences in position counts. Selection on Qwen failures and absence of human action judgments preclude interpreting this subset as independent mechanism evidence. The 17 families remain eligible for blinded review regardless of these scores.

[Paired changes by direction](PARTIAL_MATCH_ON_FAILED_DELIVERIES.json) · [Private-ledger replay](partial_match_on_failed_deliveries.py)
