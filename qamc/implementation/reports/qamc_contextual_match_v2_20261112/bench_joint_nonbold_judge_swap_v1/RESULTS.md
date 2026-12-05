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
