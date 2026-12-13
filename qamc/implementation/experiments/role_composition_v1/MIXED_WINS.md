# Can wins on Ignore-only profiles explain the entire advantage?

This is a post hoc check on the archived RPEval multi-preference panels in v4.6. Each unit is one request–profile assignment, which may share the question with other assignments. A win means only QAMC satisfies all roles. A loss means only the comparator does. Both cases require valid Macro scores from every system in that panel. No writer or grader runs here.

| Writer and comparator | Matched | Wins | Losses | Minimum mixed wins | Maximum mixed losses | Minimum mixed net wins |
|---|---:|---:|---:|---:|---:|---:|
| Qwen, Des2Gen | 296 | 115 | 20 | 24 | 20 | +4 |
| GPT-4.1, Des2Gen | 227 | 76 | 16 | 7 | 16 | −9 |
| Qwen, QAMC without reader veto | 300 | 55 | 16 | 1 | 16 | −15 |
| Qwen, QAMC without projection | 300 | 12 | 4 | 1 | 4 | −3 |

The matched Qwen comparison favors QAMC by at least four whole answers on mixed profiles. The other three rows leave the sign of the mixed-profile difference unresolved. Negative lower limits allow both losses and gains. These are minimum counts consistent with the archived marginals. They do not estimate an effect on a new sample, measure statistical significance, or attribute the gain to a specific module.

## Why the counts work

The public release has 300 multi-preference assignments. Exactly 120 contain only Ignore records. Each remaining profile contains both Ignore and at least one Support or Drive record. The anonymous five-system grades retain the explicit or implicit track and the number of preference positions, but no join key for individual profiles.

Split each track by the number of preference positions. For example, 7 of the 29 explicit six-position profiles contain only Ignore records. QAMC alone passes 12 of these 29 against Des2Gen with Qwen, so at least 5 wins must involve mixed profiles. In every stratum subtract the available Ignore-only profiles from wins, with a floor of zero. Sum the minima across all strata. For losses, cap the count in each stratum at the number of mixed profiles. The script also assigns the least favorable outcomes to mixed profiles and checks that both calculations match. Unmatched assignments occupy slots but add no win or loss.

A stronger follow-up would export an anonymous role-composition tag beside each paired grade from the original scoring run. An exact tag allows direct comparisons within mixed profiles. A hash of the question would also support paired resampling that keeps repeated questions together. Never infer row identity from file order.

## Reproduction

Use Python 3.10+ and the [pinned RPEval release](https://github.com/XueyangFeng/RPEval/tree/0f8bce80a03e6b86426485264b14ae7de49cc8f9) in GitHub source ZIP format. Run `python -B mixed_wins.py path/to/rp.zip --detail`. The script reads the [Qwen panel](../../reports/qamc_contextual_match_v2_20261112/rpeval_release_five_v1/ANONYMOUS.json), [GPT-4.1 panel](../../reports/qamc_contextual_match_v2_20261112/rpeval_gpt41_five_release_v1/SCORES.json) and [component ablations](../../reports/qamc_contextual_match_v2_20261112/rpeval_qwen_release_components_v1/SCORES.json).
