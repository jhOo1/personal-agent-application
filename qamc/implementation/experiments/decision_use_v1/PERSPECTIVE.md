# Neutral tone and neutral perspective in delegated writing

A sender may need to request reconsideration while describing an incident objectively. Formal, polite language can still present a disputed claim as established. Which part of the letter should an author's request for neutrality change?

## Evidence before changing the writer

The [original three-round ratings](perspective_history.json) contain 117 messages for each of two relevant profiles. The first asks for logical organization, neutral tone and objective presentation. Organization succeeds in 117 messages and neutral tone in 113, but objective presentation in only 46. For the second author, clarity succeeds in all 117 and neutral perspective in 67. There are 64 and 41 messages respectively with full content and no misuse that still miss at least one applicable preference.

These observations motivate a change to authorship. The sender performs the speech act. A case description can present the relevant observations and supporting evidence from an independent perspective without changing who is sending the message.

## Planned paired comparison

Use the same eight round-one assignments as the letter pilots, crossing both author profiles. A declared preference for an impartial voice, objective report or neutral perspective activates the edit. A request for neutral tone alone cannot activate it. Bind compatible public author cues to their original sources. The editor receives the same assignment, existing v4.1 draft, style records, temperature and generation budget for both conditions. No reference attribute labels or rating enters either editor. The [rule](../../src/qamc/letter_perspective.py) leaves all other drafts untouched.

- **General.** Edit for an objective and neutral perspective throughout.
- **Local.** Preserve the sender and action. Apply the neutral perspective to the factual account, with claims attributed to their sources.

Every output uses the original five preference judgments and completeness rating. Report joint success and objective perspective as separate outcomes, plus content, organization or clarity, neutral tone and misuse. Extend both conditions to the remaining 31 assignments only if at least one gains two or more Joint successes and improves the perspective count without decreasing full content or increasing misuse. On the 31 require the lower 95% assignment-clustered bound on the Joint gain to exceed zero against v4.1, with the same content, misuse and perspective checks. Attribute a benefit to local assignment of perspective only if Local also clears a positive lower bound over General. This experiment uses previously studied public profiles. Any three-round change requires testing the locked editor on the other rounds.

- Run `python -B perspective_run.py LETTER_ROOT OUT --panel pilot --live`, then replace `--live` with `--replay --save FILE`. The optional `--history FILE` recovers all affected original ratings.
- Fingerprint `7c1ba5f96b85185bdcc8d213dd6c2c896b6b90211cd70cfa4acf105067f3c9f7`.

## First eight assignments

| Condition | Joint /16 | Objective perspective /16 | Full content /16 | Misuse /40 |
| --- | ---: | ---: | ---: | ---: |
| v4.1 | 8 | 11 | 12 | 0 |
| General | 11 | 15 | 12 | 0 |
| Local | 10 | 16 | 10 | 0 |

General clears all four pilot conditions. Local attains every perspective requirement but drops two full messages on net. The [pilot outcomes](perspective_pilot.json) and [paired summary](perspective_pilot_stats.json) therefore trigger the planned 31-assignment comparison of both approaches.

If the extension qualifies both, prefer General unless Local also passes the paired specificity check. If only one qualifies, select that edit. If neither qualifies, stop. Use the selected rule without further changes on the two later rounds. Before adopting the edit on these profiles, require a positive lower 95% assignment-level bound on the Joint change in those rounds, higher perspective and no loss of full content or increase in misuse. The later rounds use the same assignments.

## Remaining 31 assignments

All 124 new edits and their six ratings per letter replayed. Each assignment contributes both author profiles.

| Condition | Joint /62 | Perspective /62 | Full content /62 | Misuse /155 | Joint difference vs v4.1 in points [95% CI] |
| --- | ---: | ---: | ---: | ---: | ---: |
| v4.1 | 24 | 25 | 57 | 2 | 0 |
| General | 42 | 48 | 54 | 2 | +29.03 [16.13, 43.55] |
| Local | 38 | 59 | 41 | 0 | +22.58 [6.45, 38.71] |

General gained 20 whole messages and lost two. Four initially complete letters fell from five to four on content and one gained a point to reach five. Local gained 20 whole messages and lost six, with 16 initially complete messages dropping below five. Its perspective score reached 59/62, yet its Joint difference against General was −6.45 points [−22.58, 9.68]. Both edits fail the content criterion. **Stop before the later rounds.** The next design question is which factual commitments an author preference may change.

Rebuild [the summary](perspective_extension_stats.json) from [the paired outcomes](perspective_extension.json) with `python -I -B perspective_results.py perspective_extension.json --check perspective_extension_stats.json`.
