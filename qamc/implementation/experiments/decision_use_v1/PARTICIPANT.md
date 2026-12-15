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
