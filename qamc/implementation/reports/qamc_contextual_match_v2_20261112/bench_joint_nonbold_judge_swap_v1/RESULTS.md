# Same-answer joint pass after replacing applicable non-bold verdicts

Allocated 144 task/draw pairs; 101 have all required observations for both methods and both scoring procedures.

|Scope|Pairs|Tasks|Profiles|Gate original/hybrid|Selectivity original/hybrid|Equal-profile net gap original/hybrid (pp)|
|---|---:|---:|---:|---:|---:|---:|
|All complete|101|38|10|57/72|28/33|+29.7/+39.9|
|Applicable non-bold present|75|29|7|36/51|16/21|+25.2/+39.7|
|No applicable non-bold|26|9|3|21/21|12/12|+40.3/+40.3|

|Method|Joint fail to pass|Pass to fail|No change|
|---|---:|---:|---:|
|Gate|16|1|84|
|Selectivity|6|1|94|

## Full-allocation bounds for the hybrid endpoint

- Gate: 76 pass, 34 fail, 34 unknown.
- Selectivity: 40 pass, 82 fail, 22 unknown.
- Gate minus Selectivity, all 144 assigned draws: [+14, +70] net joint passes.

### Which Selectivity wins recur on the same letter?

We restricted this post hoc comparison to the 29 of 48 tasks with complete scores from both methods under both grading procedures on all three draws. All ten profiles appear. A concordant loss means Selectivity alone passed the joint delivery criterion under both procedures on that draw. Eight tasks had one such loss each; none had two or three. Six tasks had three concordant Gate wins. At profile level, Gate led under both procedures in seven profiles. Two profiles switched from a Gate deficit under Qwen to a Gate lead under the hybrid procedure. In the remaining profile (two complete tasks), Gate trailed by one joint pass under both. On its one concordant losing draw, completeness was the only failing component under ordinary scoring. This is a result about relative joint passes; both systems can repeatedly miss the same legitimate preference. The 19 tasks without complete triplets may have a different error distribution. The hybrid retains Qwen completeness and misuse decisions, so agreement cannot validate those fields independently. These observations do not motivate switching writers by profile. [Pattern counts](REPEATED_LOSSES.json) · [Receipt-based replay](repeated_losses.py)

### Do repeated misses on applicable expression survive a change of evaluator?

There are 51 eligible non-bold task–attribute combinations with three assigned draws each. Both methods have both evaluator verdicts on every draw for 33 combinations. No combination has even two confirmed draws on which both methods miss under both scoring procedures. Across the complete and incomplete assignments, zero combinations are confirmed shared misses on all three draws; seven could still qualify if unresolved judgments were all misses.

Under original scoring alone, both methods missed the same attribute on all three draws for three letters. The other evaluator credited Gate/Selectivity on 1/3 and 2/3 for rental-history brevity, 3/3 and 2/3 for objectivity in the insurance appeal, and 2/3 and 0/3 for brevity in the specialist request. These verdicts refer to identical stored answers under a different grading presentation. They provide no independent human determination. In the insurance appeal, one Selectivity answer asserts the disputed claim is attached while another asks what records the recipient needs. Distinguish the observable act of asserting an attachment from the broader style judgment. Do not use these three tasks as evidence of a stable shared writing failure across evaluators. [All-assigned bounds and per-letter counts](SHARED_MISSES.json) · [Replay](shared_misses.py).

### Would removing attachment assertions recover the specialist's joint score?

In the same 48-task, three-draw development archive, we screened every delivered answer for the English attach/enclose terms enumerated in the reproducer. Gate had one hit in 119 available answers (144 assigned). On the second draw of an insurance appeal, it claimed to enclose the denial notice, claim summary, physician documentation and medical records. No enclosure was established for the current message. Asking the recipient what records are needed on another appeal draw does not assert an enclosure. The flagged Gate delivery already received full completeness and correct use/nonuse for every evaluated preference. Even a perfect factual repair on that letter could add zero joint passes on the observed Gate answers matched by this detector.

Selectivity had two hits in 130 available answers (144 assigned). Its third answer for another appeal asserted that the claim was attached. The other hit concerned physically attaching an installation to a wall; that usage is legitimate and a blanket text replacement would corrupt it. The lexical census does not detect every paraphrase of document submission and does not assign outcomes to missing answers. Keep the actual grounding error as a counterexample to the automatic joint criterion. A deployment-wide rewrite for this trigger has no measured performance opportunity here. [Counts and paired indicators](ATTACHMENT_CENSUS.json) · [Reproducer](attachment_census.py).
