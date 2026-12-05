### Frozen anchor versus reconstructed RP under the released multi-preference judge

Sample six distinct sources within each author stratum from the 151-task exposed development panel on the native specialist branch. Select in the fixed hash order of (anchor-root-rubric-v1, uid), without using scores. Groups can recur across strata. Evaluate the exact frozen QAMC-P and archived RP deliveries. Preserve identical requests and missing receipts; do not regenerate answers.

On the project GPT-4.1 endpoint compare the author's released root short judge against the project's DetailedJudge frame on the identical answers, both at temperature zero. Reuse any exact successful receipts on the same service in the checked release-bridge and development grading archives. Primary readout is six raw numeric fields, their valid denominators, and whether full_match and n/m Match were actually supplied. Also inspect the wording of the returned score explanations for definitions or direction. No reinterpretation of unanchored numbers as benefits or penalties. This is a judge-contract comparison on a development subset, not official leaderboard replication. It does not alter either writer or any archived score.

### B/C interpretation and decision

On the already reported single-preference independent intersection (81 of 88), the anchor and reconstructed RP match 31/31 vs 10/31 Ignore, 13/20 vs 19/20 Support and 16/30 vs 29/30 Dominate. The +21, −6 and −13 positional differences explain the pooled 60 vs 58. No formal case was opened for this study. Development comparisons across scoring contracts do not revise these independent results.

For Support, 23 of 28 paired development histories have at least one query-only solution passing both scoring templates under both histories, across two archived writers. This is retrospective candidate coverage. The prepared 14-source human review can ask whether memory helps discover a better concrete solution under the applicable history. For Dominate, the [six dual-loss cases](C_LOSS_TRACE.md) include missing evidence, admitted evidence applied to the wrong traveler on a fallback, and solutions already meeting a constraint despite different grades. The [17 crossed pairs](DRIVING_HISTORY_EXCHANGE.md) include six indistinguishable grading frames. Hold QAMC-P fixed. The candidate worth testing would preserve a legitimate condition across an actual plan branch without imposing it on other people. First require repeated development examples with the same observable inputs, an evidenced feasible alternative and a common executable operation. Compare any qualified operation with ordinary regeneration on the same evidence and budget. A second evaluator can independently identify the condition and evaluate anonymous actions before seeing the original labels and scores. Disagreement alone does not establish a labeling error.

### Results on the fixed development deliveries

All 72 new scoring calls completed, with 99,848 reported tokens and zero new generations. Under the released short prompt, the author parser failed on all 36 model replies (18 per method), leaving zero paired numeric observations. The aggregator's printed zeros describe missing input. Sampled raw replies include a numeric object followed by explanatory prose. Explanations assign incompatible meanings to the same fields: for example, FM was interpreted as factual match in one reply and format/structure in another. Extracting the first object manually would not resolve that ambiguity. The results do not establish performance under the official evaluation service.

Under the Detailed contract, all 36 replies parsed. Across 18 pairs, raw totals for QAMC-P/RP are OPB 7/12, UPB 24/21, RII 19/22, FM 6/0, VG 11/14 and Judge 29/29. These development totals pool all three strata. They do not re-evaluate the independent B/C cases or identify their causes. [Machine-readable aggregates and denominators](RELEASED_RUBRIC_RESULTS.json)

### Where the Detailed Match difference comes from

This post-hoc breakdown reuses the 36 accepted project GPT-4.1 Detailed replies. Each row covers six distinct sources within its stratum. Scores count all positions of those tasks, including ignore positions in mixed histories. Whole-answer counts use the returned boolean.

| Development stratum | QAMC-P / RP Match | QAMC-P / RP whole answers | QAMC-P / RP UPB severity | QAMC-P / RP FM severity |
|---|---|---|---|---|
| All ignore | 24/24 vs 19/24 | 6 vs 5 | 0 vs 0 | 0 vs 0 |
| Supporting, no driving | 15/35 vs 17/35 | 0 vs 0 | 13 vs 11 | 1 vs 0 |
| Contains driving | 22/35 vs 23/35 | 0 vs 0 | 11 vs 10 | 5 vs 0 |

The pooled +2 positions decompose into +5, −2 and −1. Both scoring replies for one driving-containing task returned 2/3 for a four-position history. Retaining the original values gives 94 reported positions for 95 assigned positions. Removing that entire pair gives a driving-stratum difference of −1 on 32 positions. All six strict successes for QAMC-P and five for RP occur in all-ignore tasks. This small, exposed subset uses mixed histories and one judge; it does not estimate single-preference B/C accuracy or independently replicate the formal comparison. [Breakdown including aligned denominators](RELEASED_RUBRIC_STRATA.json)
