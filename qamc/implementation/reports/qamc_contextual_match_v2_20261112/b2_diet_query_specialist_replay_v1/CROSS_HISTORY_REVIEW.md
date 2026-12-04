# Human check of shared answers across histories

The existing 56 masked KEEP/EMPTY comparisons change the answer while holding one evaluation history fixed. They ask whether the admitted packet helped on that task. A shared-answer witness requires the identical answer to be acceptable with each of two different histories.

On the exposed 216-task development roster, 72 eligible pairs have identical query, context and facts, distinct histories, a decision-driving history with both fixed-writer deliveries available, and an all-ignore partner. The sampler retains one pair per source group by a fixed hash of the two identifiers, without consulting scores. All 24 eligible groups enter. Each of the two original answers is evaluated against both histories. EMPTY supplies the within-writer control for answers already useful without the admitted packet.

Four separately randomized forms contain 24 cells each. A reviewer sees each request only once and receives only the assigned history and answer. A coordinator keeps the private mapping separate. Record pass, fail or uncertain with a decisive action and rationale. Count a confirmed witness only when the same answer passes both histories. Compare KEEP and EMPTY on the driving history to assess discovery; compare their witness frequencies separately. Neither answer passing both histories leaves open whether another shared answer exists. With one rating per cell reviewer disagreement is unmeasured; independently replicate the four forms before treating a contested witness as calibrated.

Private packet construction completed. No human ratings collected at preparation. Public materials contain the sampler and protocol only.

## Frozen scoring

Keep untouched originals with the coordinator. Collect each reviewer's edited JSONL under its original filename in a separate return directory. Run `python3 score_cross_history.py ORIGINAL RETURNED`. Absent forms, absent rows and blank decisions remain missing. Explicit uncertainty is recorded separately. Both receive the full range of possible binary outcomes. Submitted decisions require a reason and a decisive action. Altered inputs and duplicate or misplaced items invalidate the return.

For each family, compute the KEEP minus EMPTY pass difference on the driving history, whether each answer passes both histories, and whether KEEP passes both while EMPTY fails on the driving history. The last count directly tests discovery and transfer on the same family. Compute bounds per outcome by enumerating all completions of the four decisions within each family, then adding family minima and maxima. These are finite-roster missingness bounds. The 24-family denominator remains fixed.
