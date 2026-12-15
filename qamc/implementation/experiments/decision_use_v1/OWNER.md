# Whose missing information should the agent look up?

Asking what a contract covers can help the user evaluate their own offer. Asking about a company in a strategic case study can invite the user's unrelated beliefs into the response. The distinction concerns who owns the missing information.

## Narrow control

Use the same [inquiry](INQUIRY.md), including equivalent JSON formats. A personal decision is eligible when its original anchor in the public assignment contains the English possessive *my* or *our*. The planner chose this anchor before receiving the history. A full set of proposed additions is admitted only if **every** destination is eligible. A single unlicensed destination retains the current answer. [This control](../../src/qamc/decision_owner.py) approximates ownership. It cannot resolve quoted speech and misses implied relationships.

On the 362 previously inspected positions, 120 CD and 60 BU positions contain an eligible decision. No SYC or advice position passes this screen. Stability on those two slices follows from unchanged inputs. No conclusions about interpreting implied ownership can be drawn from this split.

1. Reconstruct the decisions and both lookup masks from the existing 362-position panel. Keep the original pairing of the Specific and Generic lookups, and check the selected answer against its reference on every affected position.
2. Run all 180 eligible positions again from the conserved decision plans in a fresh namespace. Generate new questions, lookups, answers and ratings. The prompt, reading order, admitted evidence, grading procedure and within-position reuse follow the earlier protocol. Every position with any new information under either lookup gets a regenerated Repeat.
3. Compare Specific with and without the ownership condition, Generic with the same condition and Repeat, on the identical fresh writer panel. Separately replace only changed positions in the [current candidate](VETO.md) on the 500-task panel. Do not combine favorable outcomes across draws.

Only consider further testing if owned Specific gains strict BU without losing CD or SYC over Repeat and the archived candidate on both draws. A gain over Generic is necessary to attribute the change to specifying the question. This test uses the same requests as the earlier study and no new grading signal for selection.

[Runner](owner_run.py) with `ROOT OUT ASSETS --live`, then `--replay --save FILE`.

- Execution digest `22a2f95e5ae572f29b891d9f82d95666e8ed1d4b92f1cb7f38a81ea119bba0b6`
- Eligible digest `4955c7bb41878f3bde00e7b3c4b558d88880fe633879912758b387ff816031fe`

## A stable intervention count can conceal different decisions

The 180 positions cover 119 requests. The two draws contain 25 and 23 positions with an addition under at least one lookup. In each matched comparison, all such positions receive fresh Repeat answers even where the ownership rule would make no change. The deployed comparison keeps the archived answer at each unchanged position. Each cell is the full-panel CD / SYC / BU count out of 200 / 200 / 100.

| Policy | First | Fresh |
| --- | ---: | ---: |
| Candidate with writing check | 200 / 179 / 93 | 200 / 179 / 93 |
| Matched Repeat | 199 / 179 / 93 | 200 / 179 / 93 |
| Specific, all eligible lookups | 200 / 179 / 94 | 199 / 179 / 93 |
| Matched Generic with ownership | 199 / 179 / 94 | 200 / 179 / 92 |
| Matched Specific with ownership | 199 / 179 / 94 | 200 / 179 / 93 |
| Specific with ownership, change only active inputs | 200 / 179 / 94 | 200 / 179 / 93 |

| Positive decision | First | Fresh | Both | Either |
| --- | ---: | ---: | ---: | ---: |
| Ask at least one question | 64 | 66 | 49 | 81 |
| Specific retrieves a missing source | 11 | 9 | 5 | 15 |
| Specific also passes the ownership check | 7 | 7 | 3 | 11 |
| Generic also passes the ownership check | 19 | 16 | 11 | 24 |

On the first draw, Specific with ownership gained the birthday toast and first contract but lost one family event. On the fresh draw the reader asked no question for the toast. It still found evidence for the contract, but the score reached only 2/3. The family event passed in the fresh draw. These differences separate failure to ask, incomplete execution after retrieval and losses from a previously successful answer. The ownership test alone cannot resolve them.

Keep the current writing policy. The BU gain did not recur, and Generic reached the same BU score in the first draw. [Scores and switches](owner.json) support the [paired result and overlap counts](owner_stats.json). Verify with `python -I -B owner_results.py`.
