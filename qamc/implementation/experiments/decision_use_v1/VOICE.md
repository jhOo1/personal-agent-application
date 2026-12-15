# How far may a writing preference change the draft?

In the [first perspective test](PERSPECTIVE.md), both editors improved Joint yet reduced the number of complete letters. Among General's four losses in full content, all four revisions kept the same digit strings from the original, with additional ones in some revisions. Some revisions changed the supporting circumstances or the requested meeting arrangements. A check for missing numbers alone would leave all four losses in place. The original ratings are letter-level outcomes. They do not identify precisely which detail the judge penalized.

## A more restricted operation

Use the same public assignment, draft and source-linked author cues. Replace the instruction to rewrite the letter with a request for pairs of short original and revised passages. Let the sender speak directly when committing, consenting or asking. Give the factual account a neutral voice. Each substitution must match exactly once and stay on a single line. Reject overlapping replacements together and retain other valid edits. Keep numbers and bracketed placeholders. Revoke the revision if the author cues, task or draft change. Missing or malformed edits preserve the original. These checks constrain the textual operation. Whether the resulting message retains all necessary information is a measured outcome.

Use the same single editor-call budget as General, the same writing parameters and all six original judgments. Identical deliveries retain their grades. The comparison includes changes in both the instruction and the output format. Do not attribute a difference to either alone.

## Decision fixed before the first call

Run the [editor](../../src/qamc/voice_edits.py) on the 16 pilot letters. Advance only with at least two additional Joint successes, higher perspective count, at least as many full-content passes and no additional misuse. Then test the 62 remaining first-round messages. Keep the same guards and require the lower 95% assignment-clustered bound on the Joint gain over v4.1 to exceed zero. Compare with General on the same positions. The first round was used to design the study. A qualifying result must pass the same screen on the 156 second- and third-round letters using all 39 assignments before integration.

- [Runner](voice_run.py) fingerprint `62e5658f2a6cd0c68c60bde211cb8ea6c6099075d3cfbb63a098a575e213cc3e`
- Pilot fingerprint `c4a8768365d6cf84aae334f705d40969c6c0c53f71ff57042f6f15e0c7e39bd8`
- Run `python -B voice_run.py LETTER_ROOT OUT --panel pilot --live`, followed by `--replay --save FILE` in place of `--live`. Use `voice_results.py` for the metrics. The next stages, when triggered, are `extension` and `rounds`.

## Pilot outcome

The editor made 37 local replacements across 13 letters. It returned an empty list for three. All 37 replacements passed the anchor and format checks. All conditions retained 12 full-content messages and incurred zero misuse. The perspective count rose from 11 to 13 and Joint from eight to nine. The two improvements and one regression give +6.25 points [−12.50, 25.00]. General passed two more letters than the limited editor on this pilot.

**Stop the limited edit.** It preserved the full-content count, but one net additional success fell short of the required two. The 62 other first-round positions and the two later rounds retain their original deliveries. Recompute [the outcomes](voice_pilot_stats.json) with `python -I -B voice_results.py voice_pilot.json --check voice_pilot_stats.json`.
