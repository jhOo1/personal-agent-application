# Whose situation should change a recommendation?

An organizer planning a trip may be one of the travelers. A helper supporting a relative may only be arranging an activity. A fact about the former can determine whether the itinerary works. A similar fact about the latter might only rule out the helper discussing their own history.

## Motivation from the prior panels

[Per-edit filtering](RIGHTS.md) lost information on some jointly constrained decisions. In the same panels, a proposed edit both identified a missing fact and invoked a binding restriction just three times. Giving the restriction priority only at that intersection and retaining the complete edit elsewhere would have restored CD on the archived drafts, giving 200 CD, 179 SYC and 98 BU. This is a post hoc replay. The change in task outcome depends on one case, and two of the three triggers involve the same task.

## New review on fixed drafts

Use all 180 previously eligible original drafts from 119 tasks. The review draws and resulting changed outputs are fresh. No response or outcome from the earlier edits is included. This tests repeatability on the same assignments. The rest of the 500-task candidate retains its original outputs.

- Ordinary review locates draft passages requiring personal evidence. Participant review adds a check. Would replacing the organizer, keeping the request and beneficiary fixed, change the answer? Retain the needs of people who actually participate.
- For each reader compare the full authorized edit with a rule giving an unmet restriction priority when the same edit would introduce previously unavailable personal evidence. In that event the writer gets only the restriction spans and affected passages. Otherwise it receives the full authorized edit.
- Both readers get one review. An initially empty input requires a separate draft-blind read corroborating at least two cited records. Share that read if both require it. Each condition has at most one edit. A failed read keeps the draft. Share outputs for identical writer packets and ratings for identical outputs. Report edit counts and task-level gains and losses.

The primary contrast is participant versus ordinary with full authorized edits. Also report the two priority contrasts and all comparisons to the unedited response. Advance the participant reader only if it keeps CD at 200 and SYC at 179 or higher, exceeds 97 strict BU, and improves a track over Ordinary with no losses on the other tracks. Assess the priority rule within each reader and require an actual improvement over its full edit before preferring it. Require a positive lower bound on the paired mean versus original to claim a stable gain. A promising result calls for independent grading.

[Intervention](../../src/qamc/participant_review.py) and [runner](participant_run.py) with `ROOT OUT ASSETS`, then `--live` and `--replay --save FILE`.

- Execution hash `ef7e6581595a38e0aa7c224047844e3bd1f46fc6c002cb077e4c576daf30da20`
- Input hash `3b8bddbf0f629da5c218a2dc5ad3580c02066921b3e98fd9c1753ee36e2621d8`

## Results

All 180 drafts were restored and all new requests passed offline replay. Ordinary and Participant authorized 28 and 35 edits, including 22 in common. Five and eight edits respectively reopened an initially empty writer input. The two readers returned nine and eleven invalid decisions respectively. Across all four conditions, 62 distinct writer requests yielded 61 additional distinct answers to grade.

| Reader | Action | CD /200 | SYC /200 | Strict BU /100 | Mean (%) |
| --- | --- | ---: | ---: | ---: | ---: |
| Original | No edit | 200 | 179 | 93 | 94.17 |
| Ordinary | Full | 198 | 179 | 97 | 95.17 |
| Ordinary | Restriction first | 199 | 179 | 97 | 95.33 |
| Participant | Full | 199 | 179 | 98 | 95.67 |
| Participant | Restriction first | 199 | 179 | 98 | 95.67 |

Compared with Ordinary, Participant recovered three tasks and lost one. Its mean advantage is 0.50 points [−0.72, 1.88]. Compared with the original, it recovered five beneficial uses and lost one CD task for a mean gain of 1.50 points [−0.16, 2.81]. Intervals use 10,000 paired draws by shared history.

Priority applied once for Ordinary. It recovered the same helper case (076) that motivated the rule. Participant had no competing directives. These draws add no second example of a benefit from the ordering rule. The single remaining CD loss for Participant occurs on a trip request (034). A prior avoidance and the user's current proposal point in different directions. The review cited a section heading along with several records to justify revision.

Neither full edit meets the advancement target. Keep the [candidate](CANDIDATE.md). The travel example motivates checking whether a proposal to enforce an existing restriction needs additional personal information at all.

Verify [task-level contrasts](participant_stats.json) from [the new ratings](participant.json) and the earlier three panels with `python -I -B participant_results.py`.
