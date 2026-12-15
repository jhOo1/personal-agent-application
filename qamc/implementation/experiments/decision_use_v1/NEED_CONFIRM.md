# Are evidence thresholds useful after the role order is known?

## Prospective plan

The 600 released presentations and the previous 240 profiles are development panels. The held-out unit is one new question with one public record. Use every specialist-compatible pair in the hashed one-per-question draw in need_sample.py. Exclude released questions and histories and all source records of 111 earlier questions. Exclude near matches among the draw itself and to all used questions and records of the two additional general-advice probes, in both directions at normalized character similarity 0.72. The last screen removes positions 180, 196, and 268 of 364, leaving 361. Roster fingerprint `8f4d284f515506f1daebd1c676b182677a993682776147edc29e92dda75cd27b`. Do not expand by class, outcome or order. The roster uses no labels to choose which profile represents a question. Use construction roles only during grading.

Run the original intent reader. Only withheld Support-first advice can differ. Stop before the next call in any other case and assign a paired difference of zero. Do not report absolute accuracy over 361. Save each eligible baseline draft and obtain a separate 0/1/2 evidence assessment from the frozen GLM prompt in need_gate.py. It receives no rankings, no candidate and no grades. Inspect no new outcome before freezing this plan. Use the existing Qwen generator, single-record grader and first-valid-response rules. Share all identical answers within a question across arms.

### Primary selection contrast

* Scope is the top-two agreement on use (BCA). Keep the original when need is zero or unavailable. Within scope prioritize concrete problems (2), then opportunities (1). For a selected case generate with the original compilation when it supplies an admissible use, and otherwise with the previously tested optional prompt on the same plan.
* Use a common **write** cap K equal to the smaller of the number of verified BCA links and the number of BCA positive needs. Both are determined before outcome inspection. Evaluate expected correct-answer gains at K, integrating uniform ties exactly. Compare with uniform BCA, grade only among all eligible cases, and the same BCA pool with existing links first. Include BCA with binary positive need, without priority, and link first among the positive group. Also compare caps of 25%, 50%, 75% and 100% of the BCA population, rounded up. If a policy stops early disclose actual allocations. A shared write cap does not match reader calls or token costs.
* Cross-check a common direct optional-prompt writer. Evaluate all BCA and all positive BAC cases, enough for every arm. BAC grade-zero cases are never selected. The unchanged original and frozen linked BCA policy are controls. Report gains and losses, severity, underuse, filter bubble, trigger counts and paired intervals by question. Express the full-scope grade ≥1 policy as a threshold without a batch budget. A gain over original QAMC without an improvement over the matched rank-only control does not establish an incremental accuracy effect of the threshold.
* Require positive held-out expected increments over both single signals and inspect link-first before adopting a budget claim. At full scope require nonnegative correct count versus the old compiler on each panel and no material regression in Micro, severity or underuse (no drop above 0.25 percentage points or increases above 0.02 on the 0–5 scale). Check secondary errors, order frequency and net effects separately. Use 10,000 question bootstrap draws with seed 20261215. Intervals containing zero are evidence of uncertainty. Keep the deployed policy if added complexity cannot earn its place.

### Secondary question

A record ranking omission second cannot freely direct a new answer. When the independent reviewer identifies a concrete deficit, test allowing only a grounded draft repair on BAC grade 2 using the identical repair prompt of need_strength.py. Pair this limited intervention with the first probe's free rewrite and with preserving the draft. Keep this distinct from the primary test. No reclassification or treatment changes after observing confirmation outcomes.

### Execution

Run `python -B need_holdout.py ROOT OUT ASSETS draft --live`, then repeat with `--replay`. Use the same sequence for `screen`. The live phases run one at a time under the shared journal lock.
