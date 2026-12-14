# Local reference failure in personal memory use

The [original confirmation](CONFIRMATION.md) failed to advance. Six assignments lost all attempts because the plan or the owner list contained a reference absent from the request. This follow-up tests the rule that a malformed personal reference should affect only the permission it would have granted.

## Change and invariants

Keep the existing writer, inputs, request budgets and grader. When the final allowed parse of a plan or list of personal aspects fails, parse each item independently with the original validator. Retain valid, source-grounded items in their original order up to the existing cap. When no decision survives, treat the original request as an independent task. An unresolved personal aspect grants no permission. No score, task identifier or evaluation track enters that decision.

The implementation fingerprint is d86bd00884cad774a7324f3a212e46c2ac657db0538274f197c67c1be149f906. The audit replay verified identical inputs on 324 affected development draws, 52 advice cases and 490 complete confirmation draws. No previously valid writing input can trigger this fallback.

## Recovery and prospective comparison

1. Run only the 14 missing generation slots under the local rule. The six tasks are now development cases. Report the original failure totals in the frozen comparison. Log every continuation separately. Reuse the other 490 complete draws and 15 unchanged responses. The new rule must restore all four cross-domain tasks and at least one beneficial-use pass with no unresolved draw before evaluating the last 199 tasks.
2. The remaining 199 tasks have historical v4.1 and baseline scores. No exact memory cluster overlaps the first 301. Generate this fixed policy on all 188 affected tasks, 418 draws. Reuse the unaltered v4.1 path for the other 11 tasks. Count invalid inputs and grades as failures and resume only transport errors. No further selection on this panel.
3. Primary comparison on the 199 tasks uses the same three pass rates and their unrounded equal-weight mean. Compare against each of v4.1, MemGate and MemAdapter, and report paired gains, losses, and 95% intervals. Resample whole memory groups jointly across the tracks because two groups cross tracks. Use 10,000 samples and seed 20261215. Retain the same advancement test, exceeding all three control means and matching or exceeding v4.1 on each track.
4. Report the combined 500-task ledger as a descriptive run with a development component. Keep the 199-task comparison separate. This is an internal assignment split of an observed benchmark. A favorable complete-panel mean alone cannot trigger a paper update. RPEval and BenchPreS still require separate validation.

~~~text
python -B local_scope_run.py ROOT OUT --verify --assets ASSETS
python -B local_scope_run.py ROOT OUT --live
python -B local_scope_run.py ROOT OUT --replay
python -B local_scope_run.py ROOT OUT --compare --live
python -B local_scope_run.py ROOT OUT --compare --replay
~~~

## Observed recovery

[The separate recovery ledger](local_recovery.json) contains 14 validated responses. Of the six requests previously failing on unresolved inputs, three of four cross-domain tasks and both beneficial-use tasks passed. Applying the local resolution rule produces 82/84, 72/85 and 11/12 on the revisited 181 cases, or 91.33% equal-weight mean. This is a development result. It falls one cross-domain task short of the required four recoveries. The remaining 199 candidates were not run under this rule.

~~~text
python -B local_scope_results.py --root ROOT --out OUT --save local_recovery.json
python -B local_scope_results.py --check local_recovery.json
~~~
