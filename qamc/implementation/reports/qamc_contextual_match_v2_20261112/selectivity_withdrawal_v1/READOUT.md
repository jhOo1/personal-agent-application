# Physical withdrawal improves the fixed Selectivity writer on development letters

On the 30/31 complete fresh pairs, withdrawing Gate-rejected source lines increased whole-letter joint success from 6 to 23. This required full appropriate use, no misuse and 5/5 completeness on the same letter. The registered conditions for advancing this mechanism on the external writer were met. Keep the deployed QAMC-P writer as the reference for further work.

| Outcome | Fresh full history | Fresh withdrawal |
|---|---:|---:|
| Appropriate preferences realized | 36/49 | 43/49 |
| Inappropriate preferences used | 14/101 | 0/101 |
| Completeness | 142/150 | 144/150 |
| Joint passes | 6/30 | 23/30 |

Six of eight profiles gained joint passes; two tied. Across all 31 assignments the net joint gain is bounded at +16 to +17. All 434 physical requests returned OK (62 writers and 372 grades, 477,778 reported tokens, no retries). One withdrawal completeness grader returned a letter instead of a rating. Its task remains missing under the frozen parser. Both fresh arms used the same Qwen endpoint, same per-task generation budget and identical task wording. Only the predicted DROP lines were removed. There was one draw per task and arm. These are local adapted grades on exposed data.

**What changed in the letters?** All 11 nickname misuses on complete pairs disappeared; word-level checks on all 31 assignments independently confirmed 11 letters identifying the sender by nickname versus none. The other three avoided misuses all concern one profile's emotionally expressive tone. Six of the seven net additional appropriate realizations are bold formatting, and the remaining one is the net of two other preferences gained and one lost. After removing nickname and bold from both sides of the criterion, but keeping full completeness and all other preference decisions, passes still increased from 17 to 23 of 30 (eight gains, two losses). This secondary comparison does not establish broad style improvements across many independent profiles.

**Does this replace Strong Gate?** On 29 letters with all four systems graded, withdrawal and the archived deployed Gate each passed 22. Withdrawal / Gate had AAR 41/47 versus 42/47, MR 0/98 versus 1/98, and completeness 139/145 versus 141/145. Fresh FULL passed 5/29, and the historical Selectivity sample passed 12/29. Use fresh FULL for the paired intervention; the historical configuration fingerprint differs. The evidence supports moving physical withdrawal to another writer. It does not show a net gain over the deployed Gate or establish official SOTA. With verifiable preparation usage on 27 tasks, a cold withdrawal deployment consumed 2.31 times standalone Selectivity's tokens. No stage-check or independent tasks entered this experiment.

[Registered protocol](PROTOCOL.md) · [Results and profile counts](RESULTS.json) · [Attribute transitions](ATTRIBUTES.json) · [Observable name use](NAME_MENTIONS.md) · [Deployment costs](DEPLOYMENT_COST.md)
