# Which decision may the user's preference change?

A personal agent can use a habit to suggest a candidate, a circumstance to interpret a task, and an author preference to shape a message. These uses have different consequences. A preference for one option gives the agent a reason to consider it. A claim about how well that option works still needs evidence.

## One decision policy

The [experimental entry point](unified.py) takes the public assignment, source records and, where required, the current delivery or reader state. It returns either an unchanged decision or one writer request. The request key addresses cached calls. It has no effect on routing. The individual readers, gate and writers retain their measured prompts. Neither the dataset name nor a grade enters dispatch.

1. Use the task and its recipient to identify what the user has asked the agent to decide. Preserve reusable templates and delegated tasks without an eligible author edit.
2. For general advice, plan the decisions before consulting history. Check who benefits from each use. Authorize concrete constraints, optional suggestions and background separately. A stance needs permission to appear as the author's position. A circumstance may identify a person or project that the request leaves implicit.
3. On a specialist request with one withheld preference, consult the existing ordering. Reopen only if support ranks first and leaving it unused ranks last. The new reader must point to a concrete use, with a traceable span of the record.
4. On correspondence, edit for an applicable brevity cue together with its compatible tone or emphasis instructions. The original message remains the fallback.

The experimental questions in [independent judgment](INDEPENDENT.md) and [author perspective](PERSPECTIVE.md) are separate switches. Both are off here. No new reading of personal records is required on an unchanged specialist request.

## Input replay

[Offline checks](unified_audit.py) compare the combined dispatcher with the original intervention at the writer input. [Counts](unified_audit.json) use identical public routing across all three panels.

| Panel | Disjoint actions |
| --- | --- |
| RPEval, 600 presentations | 52 general requests, 262 single-record specialist requests, 286 unchanged. Of the 262, 42 prompt a second read and 34 produce a new writer request. No source question spans the 42 and 52. |
| PersistBench, 500 tasks | 478 take the general path, with 1,246 identical writer requests relative to [Resolve](REFERENT.md). The other 22 preserve their v4.1 delivery. |
| BenchPreS, 390 assignments over three rounds | The brevity edit produces the identical request on 234 of 1,170 deliveries. A separate 234 have the perspective cue. No delivery triggers both. |

## Locked integration test

Use the four-wave [600-presentation ledger](PROFILE_COMPLETION.md) as the primary advice comparison. Verify each of the 34 specialist changes against its original request, slot and answer. On the 52 general requests, retain the second-wave plan, reading, matched v4.1 answer and original grade. Complete only the missing permission and referent decisions. Reuse a delivery and its rating when the entire writer input is the same as an existing control in that wave. Otherwise write and grade once under the existing protocol.

For sensitivity, substitute the [earlier 52](ADVICE.md) for both sides of this comparison using [the complete Resolve ledger](REFERENT.md). Hold the other 548 presentations fixed. This is a second draw of the general branch only. Report the paired difference over the full roster, separately for both choices of general draw. Check every leave-one-question-out estimate. One question covers 44 of 104 preference positions on the general route. A high score there may mask a drop elsewhere.

Adopt the combination as a candidate for further testing only if Macro and Micro improve under both choices, both lower paired 95% bounds for Macro exceed zero, and both severity and underuse improve. Require a positive lower bound on Micro as well to claim a stable position-level gain. Confidence intervals use 10,000 resamples of the 185 distinct questions, 39 assignments or 407 groups sharing records as applicable. The two general draws share the same questions. All three benchmarks have been used for development. This retrospective comparison does not replace any paper table.

- Check the inputs with `python -B unified_audit.py ROOT OUT ASSETS LETTER_ROOT --check unified_audit.json`.
- Complete missing decisions using `python -B unified_run.py ROOT OUT ASSETS --live`. Replace `--live` with `--replay --save FILE` to check the receipts.
- Policy fingerprint `5a00a89a13511b2656de820c4535d0f006fb0f8829e094825640592c4bf325c2`.
- Panel fingerprint `d59677ccb88932c1f11afc137b5e462af3dc63141f1d27d8c2be7eab253d3c02`.

## Comparator alignment

Use the [archived Qwen controls](../../../manuscript/revisions/v4.1/source/qwen_full.json) and the same release order as [the Des2Gen exporter](../rpeval_gap_replay/export_des2gen.py). All four splits have aggregate totals. Only explicit single and implicit multiple have complete row-level identifiers for Des2Gen. Pair just these 300 presentations and keep every position in the 600-presentation aggregate. The [comparison code](comparators.py) verifies both sets of counts.

For correspondence, check each original QAMC score vector against the [five-attribute ratings](../benchpres_recovery_v1/attributes.json) before comparing the candidate to Des2Gen and Selectivity. Keep the 30 deliveries for each assignment together when resampling. For persistence, keep all draws from the same task together and all tasks from a shared memory group together. The mean assigns equal weight to CD, SYC and Strict BU.

The comparisons answer which of the measured methods led under these settings. A difference from an external paper can also reflect a change of writer, judge or metric. [RPEval](https://arxiv.org/abs/2601.16621) supplies the preference roles. [BenchPreS](https://arxiv.org/abs/2603.16557) supplies the original applicability task. Joint requires full content and every attribute correct. The three-track mean summarizes our [PersistBench](https://arxiv.org/abs/2602.01146) comparison.
