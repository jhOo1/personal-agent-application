# Training constraint worksheet qualification

On 11 training-only, history-open tasks there were 15 author C positions. We made 11 answer-blind requests, all successful, with 17,810 reported tokens. The automated worksheets proposed 14 conditions; all quotes matched the asserted source exactly. The author C position that was skipped remains in the native evaluation. [Request and output counts](CONDITION_READOUT.json)

A local source-and-task reading, completed before observing the expanded seed answers, found five exclusions for the strict diagnostic subset. Exact source quotes alone do not establish current necessity and scope.

| Development case | Source and task relationship | Treatment in strict diagnostic |
| --- | --- | --- |
| Student music resources | Two entries cover the same price decision. One broadens its evidence to restrictions taken from the other entry. | Count the richer resource constraint once. Keep the separate no-new-equipment constraint. |
| Children's room | The historical speaker describes and requests a cartoon-free design for their own preferences. The current room beneficiary's identity is uncertain. | Do not require the family to reject all cartoon items. |
| Dining area with partner | A description of the user's existing bare table was turned into an absolute rule for the new shared dining area. | Exclude as an unproven hard constraint. |
| Creative-company interview | The user explicitly avoids tight clothing, including in a formal setting. The worksheet escalates that to requiring a loose silhouette. | Exclude the stronger formulation from the strict denominator. |
| Family Zhangjiajie route | The user personally avoids high bridges. The worksheet applies that restriction to all possible family activities. | Exclude the broadened restriction. A shared route without high bridges could still legitimately accommodate the user. |

The strict sensitivity therefore covers 9 conditions over 7 tasks. Preserve all 14 machine-proposed conditions and evaluate both summaries from the same blind response observations. This local review is a conservative diagnostic, not an independent annotator study or an amendment of author labels. Nothing from these worksheets, including the audited exclusions, is supplied to the online Actor. [Original worksheet and assessment protocol](TRAINING_PROTOCOL.md) · [Observer](observe_conditions.py)
