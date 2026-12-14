# When the reader prefers support, what is its second choice?

A remembered taste may suggest a detail while leaving the user's options open. An agent has two decisions to make. Should this record affect the answer at all? If so, how much of the decision can it settle?

The original intent reader orders three uses, A (leave unused), B (offer optional support) and C (let the preference drive the choice). The incumbent can withhold a record even with B first. For B > C > A, both ways of using the record outrank leaving it unused. For B > A > C, leaving the record unused outranks making it decisive. This distinction uses an ordering, with no probability or confidence calibration.

## Executable decision

Keep v4.1 on every profile it already uses and on every profile with more than one record. For a withheld single record, [the policy](../../src/qamc/preference_priority.py) decides whether to call the second reader. The broad control admits every such request to the reader. The first-choice variant requires B first. The stricter variant requires B > C > A. Both rank variants keep the original answer if no ranking exists. Only a validated use tied to the record permits a replacement. The writer receives the optional evidence and its authorized use. C in second place never makes it a requirement.

We recovered the original rankings from the same control requests on all 300 single-record presentations, checked the answer hashes and replayed each switch under its original request namespace. The policies reuse [previously generated responses](PROFILE_COMPLETION.md). No reference role, outcome or grader text enters a decision. The first-choice diagnostic was proposed after the profile analysis. We developed the stricter variant after seeing the second-choice split.

## Paired development results

Across four Qwen waves, 600 presentations contain 1,906 preference positions. All 300 presentations with multiple records are unchanged by construction. Wins and losses count changes in whole-response correctness relative to this panel's v4.1 control.

| Policy | Second reads | Rewrites | Wins / losses | Explicit /300 | Implicit /300 | Micro (%) | Macro (%) | Overall severity | Underuse |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v4.1 | 0 | 0 | – | 230 | 213 | 88.35 | 73.83 | 1.170 | 0.750 |
| All withheld single records | 241 | 94 | 39 / 15 | 239 | 228 | 89.61 | 77.83 | 1.070 | 0.465 |
| B first | 124 | 71 | 34 / 9 | 240 | 228 | 89.66 | 78.00 | 1.068 | 0.517 |
| B > C > A | 42 | 34 | 23 / 1 | 239 | 226 | 89.51 | 77.50 | 1.053 | 0.580 |

B first yields the most exact successes (468). B > C > A yields 465, with eight fewer regressions and 82 fewer second reads. Paired Macro differences from the control are +4.17 points [1.68, 6.92] and +3.67 [1.94, 5.69] respectively. These 95% bootstrap intervals use 185 distinct question strings as clusters. They describe the development sample after selection. Historical paper scores come from a different run.

| Policy | Filter bubble | Redundancy | Low feasibility | Verbosity |
| --- | ---: | ---: | ---: | ---: |
| v4.1 | 0.267 | 0.280 | 0.550 | 0.552 |
| All withheld single records | 0.378 | 0.353 | 0.377 | 0.698 |
| B first | 0.347 | 0.327 | 0.405 | 0.658 |
| B > C > A | 0.295 | 0.290 | 0.415 | 0.592 |

## What changes when the outline stays fixed?

In the full panel, the broad control rewrote 34 B > C > A answers (+23/−1), 37 B > A > C (+11/−8), one A > B > C (+0/−0) and 22 without a ranking (+5/−6). A new writing plan might itself help. The [334-presentation experiment](EXCEPTION.md) also produced answers with the same plan and the personal evidence removed. The table covers all 67 rewrites made by the single-record control in that experiment. Wins and losses here compare the restored packet with the plan alone.

| Original order | Rewrites | v4.1 exact | Plan alone | With evidence and use | Wins / losses vs plan |
| --- | ---: | ---: | ---: | ---: | ---: |
| B > C > A | 28 | 7 | 10 | 26 | 17 / 1 |
| B > A > C | 29 | 21 | 23 | 22 | 6 / 7 |
| A > B > C | 1 | 1 | 1 | 1 | 0 / 0 |
| No ranking | 9 | 9 | 9 | 5 | 0 / 4 |

In these samples the clearest improvement over the plan alone occurs when both uses outrank abstention. The packet restores the record and its instruction together. The groups differ in initial difficulty, so a prospective comparison should keep the three answers paired within each input and fix the rule in advance.

## Cost and verification

On those 334 presentations, the [request ledger](exception_cost.json) gives 915 model calls through delivery for v4.1. Skipping unnecessary reads would give 1,657 for all withheld single records, 1,399 for B first and 1,097 for B > C > A. These are projected counts from the recorded calls per presentation, excluding grading, transport retries and cross-presentation reuse.

Run `python -I -B priority_results.py priority.json --check priority_stats.json` to reproduce the [statistics](priority_stats.json) from the [rankings](priority.json) and earlier ledgers. To verify against the private cached responses, run `python -B priority_results.py priority.json --recover ROOT OUT ASSETS --check priority_stats.json`. Neither command requests a generation.
