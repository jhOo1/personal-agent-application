# A bounded exception for profiles with one record

The [disjoint-question comparison](EXCEPTION.md) included a simpler control. When v4.1 withheld history, the agent could reconsider a single record if the second reader connected it to at least one decision. It left longer profiles intact. This control produced a higher point estimate than reopening an arbitrary-length profile whenever a single source supported all proposed uses. The original hypothesis did not clear its primary interval criterion. We now describe the simpler control on the whole development panel, keeping the original comparison separate.

## Protocol fixed before completion

Use release labels to join the same Qwen writer, v4.1 control, pinned single or multiple rubric and optional-support writer across four waves. Verify the source question, public profile, reference, trial fingerprint and recorded scores before reusing each of the 482 prior observations. The 52 and 96 presentations are development replays. For those panels, reuse the previously measured Support outcome only on a denial with one input record and a validated use for that record. The 334-question-presentation comparison provides its prespecified One record control. Retain all these outcomes irrespective of later hypotheses. No anonymous historical row or external baseline is included.

Complete the remaining 118 presentations in hashed order. They share question strings with earlier work. Generate and grade the control once per input, with the same structural recovery. A second reader is unnecessary for the 108 multiple-record profiles since both conditions are identical by construction. Only the remaining ten can invoke the extra reader, and only after a denial. This is an execution shortcut for the same rule. No comparison or preference label enters a reader, writer or switch.

Report the 600-presentation panel as a multi-wave development analysis. Keep all 1,906 positions, group by exact question across waves, and compare by presentation style and profile size. Show paired question bootstrap intervals for the full set and separately for the 334 presentations in the previous experiment. The One record comparison with v4.1 is a secondary analysis chosen after the primary outcome. Preserve the full error profile, including filter bubbles, underuse, redundancy, low feasibility and verbosity, with the original rubric names in the data. Do not pool estimated gains with historical main-table scores.

Run python -B profile_completion_run.py ROOT OUT ASSETS --live followed by --replay --save FILE. Frozen policy bf6e37efc86fb314333b637b2c754a623e726aa51cfe19c72b69cda31c5bc4d8. Roster 6baf01cf19c19447b7b8450e88dc85e738af7ad46b0451baea743c062f0f7705.

## Results

All 118 remaining presentations were completed and reproduced from receipts. Five of the ten remaining single-record profiles switched. The 118 records contribute one net loss. The preceding three waves contribute five, four and sixteen net wins respectively.

| Paired development sample | Inputs | v4.1 exact | One record exact | v4.1 position hits | One record hits |
| --- | ---: | ---: | ---: | ---: | ---: |
| Explicit | 300 | 230 | 239 | 854/953 | 863/953 |
| Implicit | 300 | 213 | 228 | 830/953 | 845/953 |
| One record | 300 | 227 | 251 | 227/300 | 251/300 |
| Several records | 300 | 216 | 216 | 1,457/1,606 | 1,457/1,606 |
| All | 600 | 443 | 467 | 1,684/1,906 | 1,708/1,906 |

The switch changes 94 responses, with 39 exact gains and 15 losses. Paired Macro rises from 73.83% to 77.83% (+4.00 points, 95% interval [1.18, 7.06]) and Micro from 88.35% to 89.61% (+1.26, [0.37, 2.35]). The 185 exact question strings form the bootstrap units. On the 334 presentations distinct from the first two waves, the secondary comparison gives +4.79 Macro points [0.55, 9.45] and +1.76 Micro points [0.17, 3.79]. These intervals are descriptive after choosing this control. Unchanged multi-record results follow directly from the switch.

| Policy | Overall | FB | UPB | RII | LF | VG |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v4.1 | 1.170 | 0.267 | 0.750 | 0.280 | 0.550 | 0.552 |
| One record | 1.070 | 0.378 | 0.465 | 0.353 | 0.377 | 0.698 |

Underuse declines by 0.285 [−0.40, −0.18] and overall severity by 0.100 [−0.20, −0.01]. The reader also increases filter bubbles, redundancy and verbosity.

### What did the restored record do?

Join the release roles after fixing all outputs. Normalize the two language variants of the support label. Each category has 50 explicit and 50 implicit presentations. The supplied role is available to analysis only.

| Reference role | Switched | v4.1 /100 | One record /100 | Wins | Losses |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ignore | 18 | 99 | 86 | 0 | 13 |
| Support | 39 | 74 | 82 | 9 | 1 |
| Drive | 37 | 54 | 83 | 30 | 1 |

The greatest recovery is on requirements that should direct the decision. Thirteen of fifteen regressions occur when the user would have been better served without a preference. This suggests testing whether the incumbent reader distinguishes optional support from complete abstention. A subsequent diagnostic will use the reader's own first-ranked role and default to the existing answer when there is no rank. Withholding a record can leave a specific personal requirement unanswered, while indiscriminate restoration can impose a preference.

Use python -B profile_completion_results.py profile_completion.json --check profile_completion_stats.json with the [completed records](profile_completion.json) and [prior waves](EXCEPTION.md). For the [role table](profile_roles.json), use python -B profile_roles.py profile_completion.json --archive ASSETS/rp.zip --check profile_roles.json. Without the archive the latter checks only the margins against the [paired results](profile_completion_stats.json).
