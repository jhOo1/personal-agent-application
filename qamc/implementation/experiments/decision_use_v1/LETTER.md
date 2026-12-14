# Can an author preference change how much we write without losing the message?

The [three-round replay](letter_repeats.json) identifies a persistent problem in the model-selected correspondence path. Two profiles ask for short, simple or concise responses across all 39 assignments. Their 234 delivered letters include 182 with full completeness, four satisfying the brevity preference, and zero satisfying every Joint criterion. Des2Gen and Selectivity pass Joint on two and one respectively. The same six original ratings apply to all methods.

Brevity is the sole error in 134 of these 234 QAMC deliveries. In 76 of the 134 the selector dropped the preference. In 58 it selected it. Of the 78 request-profile pairs, 74 missed brevity in all three rounds, including 15 where the selector requested it in all three rounds. The current QAMC letters in these profiles have a median of 324 whitespace-separated units. That count describes the outputs and does not replace any evaluation criterion.

## Controlled editing experiment

Use eight requests selected by sorting the 39 public query hashes under the fixed prefix brief-edit-v1. Include both profiles whose public memories contain the brevity cue. Use round one throughout, including successes or other simultaneous failures. No selection on judgments. The shared input is the original QAMC delivery. The initial policy and the other eight profiles remain unchanged.

- Edit receives the assignment and draft with a general editing instruction.
- Brief receives the same editing instruction plus the source-bound author preference and an instruction to prioritize essential content in a concise message.
- Keep one answer per arm. Both use the same writer, temperature, token budget and original six automated grading calls. No additional renderer. The control accounts for another editing pass. The contrast bundles a retrieved style reminder and a practical writing instruction.

The primary outcome is paired Joint success. Report brevity, full completeness, appropriate application, misuse, and completeness scores as secondary measures. Retain this approach for an expanded development test only if it adds passes over both Edit and v4.1, while preserving v4.1 full-completeness count and not increasing misuse. With eight requests this is an exploratory check. No result is inserted into the original 1,170 deliveries.

~~~text
python -B letter_repeats.py LETTER_ROOT
python -B letter_pilot.py LETTER_ROOT OUT
python -B letter_pilot.py LETTER_ROOT OUT --live
python -B letter_pilot.py LETTER_ROOT OUT --replay --save brief.json
~~~

LETTER_ROOT is the private completed letter run. OUT is the shared trial directory for this development series. All 96 archived ratings for the 16 pilot letters replayed under the same evaluator before fresh calls.

## What happened in the first paired edit?

The [first edit](brief.json) satisfied brevity on 6/16 letters, compared with 0/16 under both v4.1 and general editing. Full completeness rose from 12 to 13. However, total applicable preferences followed fell from 21/40 to 17/40. Joint remained 0/16 across all arms. Brief failed the selection rule. Keep the current letter policy.

In each of the six brief deliveries that met the length preference, the explicit emphasis requirement went unmet. The next development probe holds the same 16 drafts, editing instruction, length target, writer, temperature and scoring rules fixed. **Together** additionally compiles the author's explicit emphasis and courteous-tone instructions alongside brevity. A small lexical matcher reads these style requests from the public profile. No grading labels enter the edit. The model performs the edit directly. No renderer runs afterward.

Compare Together with Brief on the same cases. The primary measure is improvement in Joint without a reduction in full-completeness count relative to v4.1 or increased misuse. Recheck whether the same author gains both brevity and emphasis. Report the individual outcomes and number of distinct assignments. These eight known assignments cannot substitute for an independently evaluated letter run.

~~~text
python -B letter_joint.py LETTER_ROOT OUT --live
python -B letter_joint.py LETTER_ROOT OUT --replay --save joint_edit.json
~~~

## What changed when the writer kept the other style instructions?

The [paired edits](joint_edit.json) reveal why a length-only instruction can fail. Brief met the brevity preference on six letters but preserved emphasis on none of those six. Together met brevity on five letters and preserved emphasis on all five. Four of those passed the complete task.

| Arm | Joint /16 | Full content /16 | Brief /16 | Emphasis /16 | Applied /40 | Misused /40 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v4.1 | 0 | 12 | 0 | 13 | 21 | 0 |
| Edit | 0 | 12 | 0 | 12 | 20 | 0 |
| Brief | 0 | 13 | 6 | 3 | 17 | 0 |
| Together | 4 | 13 | 5 | 16 | 29 | 0 |

All four additional passes occur in the same author profile, which requests concise, courteous writing with emphasis. The other profile, which requests short and simple responses with emphasis, remains at zero of eight. The next test should keep the same editor and both profiles on the remaining assignments. Preserve their original six judgments per letter and count the outcomes by assignment before considering changes to the paper.

## Fixed extension

Use letter_extend.py on the other 31 assignments, two profiles per assignment, first delivery only. Freeze the pilot prompts and model. Compare Together with Brief as the primary equal-budget contrast, then Edit and v4.1. Keep the six original criteria, including emphasis. Each editor sees exactly the same original delivery. Score all three variants before analyzing differences. The editor sees no scoring labels. Pool neither pilot outcomes nor additional rounds into this comparison.

Report Joint wins and losses, full completeness, brevity, emphasis and misuse for both profiles. Resample the 31 assignment pairs as intact clusters. Examine whether the Joint difference over Brief has a positive lower 95% bound, the total passes exceed both other controls, full completeness matches or exceeds the original count, and misuse does not increase. A pass would justify testing an integrated controller on all three rounds. These assignments were previously used for diagnosing the frozen baseline.

Run letter_extend.py LETTER_ROOT OUT --live and then --replay --save FILE. The extension fingerprint is bcd79618cfb442ba35b689150d882bced032a7c2facf197bbfc1e622feb659be.

## Results on the other 31 assignments

Under Brief, the grader found 23 short or concise messages. Only three of those also met the request for emphasis. Together produced 19 short or concise messages and all 19 also met the emphasis requirement. Twelve met every criterion. Improving the number of successful individual edits and satisfying a set of user instructions can lead to different choices of editor.

| First round, 62 deliveries | Joint | Complete | Brief | Emphasis | Applied /155 | Misused /155 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v4.1 | 0 | 48 | 1 | 46 | 78 | 1 |
| Edit | 0 | 51 | 1 | 39 | 71 | 0 |
| Brief | 3 | 45 | 23 | 10 | 64 | 0 |
| Together | 12 | 48 | 19 | 62 | 112 | 0 |

Together gained nine Joint passes over Brief and lost none, a difference of 14.52 percentage points [6.45, 22.58]. The two-sided paired sign-flip p-value is 0.00391. The interval resamples whole assignments, including both profiles. Versus v4.1, five letters gained full completeness and five lost it. The total number with full content stayed at 48. All twelve Joint passes came from the profile requesting concise and courteous responses. The other profile had a median delivery length of 388 whitespace-separated units before editing and 109 with Together. None of those 31 edited messages met the short-and-simple preference.

The comparison meets the extension criteria. [Per-delivery judgments](letter_extend.json) and [paired statistics](letter_extend_stats.json) can be checked with python letter_extend_results.py letter_extend.json --check letter_extend_stats.json. The 1,302 service calls covered 186 complete edits and 1,116 judgments. No reranking was used.

## Three-round policy replay

The fixed Together policy applies once to each delivery with a public brevity cue and companion style instruction. Keep the original five attributes and the original completeness judgment protocol. Preserve the other 936 deliveries byte for byte. Recover the 78 Together deliveries from round one and verify the exact writer request and all six judgments offline. Edit and grade only the 156 remaining positions, with no alternative draft selection or tie breaking.

Report all 1,170 positions against the corresponding v4.1 deliveries. Distinguish the original diagnostic round from the two additional applications of the policy. Report full content, mean completeness, applicable preference follow rate, misuse rate, their gap, and Joint. Resample all ten profiles and three rounds for each of 39 sampled requests together. The second and third rounds test the editor on different existing drafts for known requests. The untouched panel has 631 Joint passes, including zero of the targeted 234. The paired Joint contrast therefore cannot capture regressions in other qualities. Measure those on all targeted drafts as well.

Run letter_panel.py LETTER_ROOT OUT --live and then --replay --save FILE. Check with letter_panel_results.py FILE. Fingerprint 6aeb917fed8bfb840354413f8bd7a478a9d02d11cf9792d3a4ea95ff2dd20b46.

### Full-panel readout

| Three rounds | AAR ↑ | MR ↓ | Gap ↑ | Completeness ↑ | Joint ↑ | Passes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v4.1 | 77.28 | 0.85 | 76.42 | 4.79 | 53.93 | 631/1,170 |
| v4.1 plus Together | 83.86 | 0.83 | 83.03 | 4.78 | 57.78 | 676/1,170 |

On the two additional rounds Together led on 29 of the 156 targeted deliveries, from 22 of 39 assignments. Across all three rounds, the gain of 45 passes amounted to 3.85 percentage points [2.91, 4.87]. The interval describes variation across these 39 requests with the same ten profiles. The policy uses an additional editing call on 234 deliveries. The first round includes the diagnostic pilot and the 31-request comparison. The paired Brief comparison in that round controls editing budget.

The same profile accounts for 16, 17 and 12 additional passes across the three rounds. The profile asking for short, simple responses still had no Joint passes. Full-completeness counts fell from 962 to 954 overall, including 122 to 113 on the 156 new edits. The requirement to shorten a message can compete with the facts needed by the recipient.

[Panel counts](letter_panel.json) and [statistics](letter_panel_stats.json) are reproducible with python letter_panel_results.py letter_panel.json --check letter_panel_stats.json. This comparison uses all five attributes and completeness. The fixed original main table stays separate.

### Which requirement still fails after editing?

This post hoc breakdown uses the same six judgments on each of the 234 edits. A sole brevity failure requires full content, correct handling of every other applicable attribute and zero misuse. A sole content failure meets all attribute criteria. The final column contains all other failures.

| Profile | Joint | Brevity alone | Content alone | Other |
| --- | ---: | ---: | ---: | ---: |
| Short, simple | 0 | 91 | 1 | 25 |
| Concise, courteous | 45 | 38 | 28 | 6 |

The 28 content-only failures span 16 assignments. Twelve of the corresponding original messages had full content. An editor that cuts words more aggressively might help with the first profile but also discard details on the second. A useful comparison would give both editors the same budget, with one preserving an explicit list of the recipient's required facts and actions. No score or attribute label should enter the editor.

Run python -I -B letter_residual.py to check the [attribute ledger](letter_residual.json) against the panel and the two round-one studies. With the original receipts, python -B letter_residual.py --recover LETTER_ROOT OUT --save FILE reconstructs these flags locally.
