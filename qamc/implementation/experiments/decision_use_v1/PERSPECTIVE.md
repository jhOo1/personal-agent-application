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
