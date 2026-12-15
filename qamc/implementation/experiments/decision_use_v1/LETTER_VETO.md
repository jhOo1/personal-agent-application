# Can the recipient veto a style edit?

A personal agent can let the author's habit suggest a shorter note while reserving a separate decision for the recipient. We ask whether the recipient can still identify the matter, act or understand the reported outcome. The comparison tests whether showing the verifier the very preference that prompted the edit changes this decision.

## Protocol

Reuse all 16 first-round letter pairs, two profiles crossed with the same eight requests as the [length pilot](NECESSITY.md). Both the current editor and Short have already written their proposals. Their Joint counts are four and five. Eight pairs contain at least one passing proposal, a retrospective upper bound at this proposal budget. These are development cases, including the known failures. Do not change any letter or grade. Before scheduling, replay both texts and all six ratings per text from receipts.

For each of the two policies the same model receives the assignment and anonymous drafts twice, once in each order. **Task** sees only these fields. **Style** adds the author's style records to that same input. Both prompts ask which draft better enables the recipient to act. A strict preference for the incumbent in either ordering or an invalid vote vetoes the proposed edit. Otherwise use Short, including when both drafts are judged equivalent. The same fixed rule, token limits, order schedule per pair and number of reviews apply. No scores, reference labels or candidate names enter the prompt. Compare these policies at equal budget. Comparisons with either single editor include the added choice budget.

Primary contrast is Task minus Style in Joint. Also measure the change from the incumbent, request-cluster intervals, changes in full completeness, brevity and misuses, and count new passes and losses. For a new matched comparison on other assignments, require Task to beat Style in Joint, gain at least two net letters over the incumbent, lose at most one incumbent pass and one fully complete letter in aggregate, with no extra misuses. Meeting this rule qualifies the hypothesis for further testing only. No changes to the main method or main results follow from this pilot.

Run `python -B letter_veto.py LETTER_ROOT OUT`, adding `--live` for the reviewer calls and `--replay --save FILE` to verify the receipts offline. The version is `61f306cea825c45c89373c5651fb24d431c43c9c8b7d9c07b0e1b29a4cf55331`, roster `e360f2309b8b673b34f73de41ccc70e17e40a8904d5950e04946fc6de26ccab9`.

## What did the recipient actually choose?

The 64 judgments completed with valid votes. Both orderings and every previous draft and grade replayed exactly. [Responses and choices](letter_veto.json) · [Paired results](letter_veto_stats.json) · [Public reproduction](letter_veto_results.py). Run `python -I -B letter_veto_results.py`.

| Policy | Short chosen | Joint | Fully complete | Brief | Adherence | Misuses |
|---|---:|---:|---:|---:|---:|---:|
| Incumbent | 0 | 4/16 | 13/16 | 5/16 | 29/40 | 0/40 |
| Short | 16 | 5/16 | 6/16 | 13/16 | 37/40 | 0/40 |
| Task | 3 | 3/16 | 12/16 | 5/16 | 29/40 | 0/40 |
| Style | 4 | 4/16 | 11/16 | 7/16 | 31/40 | 0/40 |

Revealing style changes three decisions. Task loses one pass relative to Style and gains none (−6.25 points, eight-request bootstrap interval −18.75 to 0). In every one of the four cases where only Short passes, Task chooses the incumbent in both orders. Reversing the presentation has no effect on those four choices. In one case where only the incumbent passes, Task calls the two drafts equivalent in both orders, letting Short through.

The task-only check recovered six full letters over always taking Short but failed to identify the beneficial edits. Asking about general utility can reward extra detail even when the assignment permits a shorter draft. The comparison fails its continuation rule. No expansion or change to the manuscript results.
