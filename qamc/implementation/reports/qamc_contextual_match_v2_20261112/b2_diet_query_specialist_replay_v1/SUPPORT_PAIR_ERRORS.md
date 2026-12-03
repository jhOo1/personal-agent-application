# Where supporting pairs fail, and what happens if two estimators reopen history

Among 28 matched request pairs (18 distinct ignore-side assignments and 24 distinct support-side assignments), the protected specialist passed both sides in 16. In nine pairs only the support-side answer failed strict whole-answer Match. In three both sides failed. No pair failed exclusively on the ignore side. A support-side failure can reflect any position in that history, including an ignored preference; these data cannot label all twelve as omissions.

The nine support-only failures use eight distinct answers. Holding the ignore-side answer fixed and considering the actual archived alternatives, RP fully recovered two of those answers, grounding two, query-only one and MemAdapter one. The sets overlap. Hindsight selection could recover five distinct answers representing six pairs. The other three lack a fully correct alternative among these paths. This oracle is diagnostic only.

One motivating development case asks for an unusual anniversary gift for the user's parents. The history describes the giver's interest in making things and connection to family. RP offers a handmade book from family photos, tickets and handwritten messages alongside experiences for the parents. This applies a preference to the giver's own activity. The protected writer received 2/5 and 5/5 on this same task, and RP 5/5 on both tracks. The result does not identify which phrase explains the difference.

## Frozen alternative with a full-history RP writer

When IPE has no C-first source and both IPE and MLE rank the same source B-first, use the archived RP generation contract and its complete original history. Otherwise retain the protected specialist. The control needs a B-first source from each reader anywhere. Both rules were fixed in private commit 49793edd35 after the motivating case and before joining scores over the panel. This policy uses stored estimates in the replay. A live implementation could require an additional estimator call.

| Path | Assignments switched (ignore / support / driving) | Detailed /816 | Figure 14 /820 | Strict supporting pairs /28 | Strict driving pairs /86 |
|---|---:|---:|---:|---:|---:|
| Protected specialist | 0 / 0 / 0 | 707 | 700 | 16 | 20 |
| Two readers agree on source | 41 / 18 / 2 | 613 | 605 | 7 | 12 |
| B predicted anywhere by each reader | 42 / 19 / 2 | 609 | 601 | 7 | 12 |

The source identity condition ruled out only two of 63 switches. Agreement about a single source left 41 author-ignore tasks exposed to the full-history writer. Reopening that whole path degraded both partial and strict task scores. Keep the protected specialist; the gate is rejected. The remaining development question concerns realizing a particular optional action under selective exposure, with a paired test that also checks the corresponding ignore-side delivery. All comparisons reused prior grades on the original 151 development assignments; zero new requests. The tests did not use the typical, stage-review or sealed inventory.

[Side-of-failure counts](SUPPORT_PAIR_ERRORS.json) · [Route and control outcomes](SUPPORT_RP_REPLAY.json) · [Frozen predicate](support_rp_route.py) · [Side-of-failure replay](support_pair_errors.py) · [Policy replay](support_rp_replay.py)
