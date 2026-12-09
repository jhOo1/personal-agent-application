# How much does the RPEval comparison depend on role weights?

The frozen 150-task development intersection contains 818 author preference positions: 655 Ignore, 68 Support, and 95 Drive. Reusing the same final answers, native task-level grades, and five-way comparison, we ask whether the observed rankings survive greater emphasis on legal personalization. The replay verifies the existing same-task score bindings and checks that the two score templates agree on the original role sequence and persona order. It does not recode any score or infer individual verdicts from prose.

| QAMC minus comparator, percentage points | Ordinary Match, Detailed / Figure 14 | Half weight to applicable positions, Detailed | Half weight to applicable positions, Figure 14 |
|---|---:|---:|---:|
| Reconstructed RP | +21.76 / +21.03 | [−2.77, +38.24] | [−1.85, +38.01] |
| IPE-C + Figure 17 | +9.78 / +9.90 | [−10.48, +31.22] | [−8.56, +29.22] |
| Adapted MemGate | +20.90 / +19.93 | [−3.54, +37.94] | [−2.99, +34.79] |
| Adapted MemAdapter | +44.25 / +38.02 | [+12.20, +57.59] | [+9.22, +50.70] |

Here the reweighted score averages the Ignore rate and the pooled Support/Drive rate. Ordinary Match weights the two blocks by their position counts, about 80% and 20%. Starting from ordinary Match and increasing the applicable weight, the lower margin first reaches zero at 46.60%/47.57% versus RP, 34.44%/36.05% versus IPE-C, 45.65%/46.07% versus MemGate, and 61.44%/59.63% versus MemAdapter (Detailed/Figure 14). Giving the three roles equal weight allows either ranking against each comparator. Considering B or C separately also leaves each comparison unresolved. The [original 35-task position audit](../../reports/qamc_contextual_match_v2_20261112/integrated_fresh_rpeval_v1/BEHAVIOR_REVIEW.md) provides additional behavioral evidence for a shortfall versus RP, on a different panel.

## Derivation and interpretation

For each task and method, the score identifies the number of matching positions. To minimize a weighted rate, assign those matches to positions with the lowest weight first. To maximize it, start with the highest weight. Sum these extremes over tasks, then subtract opposite extrema to bound a paired difference. The bounds are exact conditional on the available task totals and role counts. They permit every location of those matches; they are neither scores under new judgments nor sampling intervals. No threshold in this analysis is used for policy choice.

The analysis separates two supported conclusions. The ordinary Match lead on this development panel is large. Stronger weight on legitimate personalization makes most comparisons depend on which positions actually matched. This limits the claim that the final system uses legitimate memory better, without changing the original metric or establishing a regression under any new metric.

Run `bash run.sh /path/to/original-research-checkout` within the restored development environment. The replay checks the [frozen five-way comparison](../../reports/qamc_contextual_match_v2_20261112/integrated_external_league_v1/RESULTS.json) and [original IPE-C role projection](../../reports/qamc_contextual_match_v2_20261112/frozen_public_replay_v1/ADVICE_ROLE_ROWS.json). The weighted allocator was checked against 9,504 exhaustive small cases. Public output contains only [aggregate bounds](RESULT.json). No model requests, new benchmark records, or sealed data.
