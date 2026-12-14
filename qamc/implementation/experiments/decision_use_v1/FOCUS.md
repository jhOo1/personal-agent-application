# What must a short message still accomplish?

The [earlier edit](LETTER.md) improved joint success on concise, courteous messages. A second set requested both brevity and simplicity. On those messages even the shorter drafts rarely met the brevity preference. To separate shortening from preserving the recipient's needs, compare two ways of spending one edit.

Use identical v4.1 messages and identical author records as Together. Both new editors receive the same content and length guidance, including the same exception for essential details. Trim shortens the message sentence by sentence. Action starts from the requested outcome, the information needed by the recipient and the next step. Each uses one generation. The programs do not enforce a word count or modify the result. Reuse immutable v4.1 and Together outcomes, draw new edits, score all original attributes and completeness, and count both gains and losses in full content.

Start with the same eight pilot assignments crossed with two profiles in round one. Extend only if Action exceeds both Together and Trim on Joint, preserves Together’s full-content count without increasing misuse and gains at least one Joint success on the short and simple profile. For the complementary 31 assignments also require positive lower bounds on the paired Joint gains over both editors and a full-content count at least as high as v4.1. Resample both profiles of an assignment together. The comparison is developmental because outcomes of the earlier editor are known.

Fingerprint 53de2de863e66b9f01e85d4931767a533d3c503195f552e3137faad8de25b22d. Run python -B focus_run.py LETTER_ROOT OUT --panel pilot --live and then --replay --save FILE. Use focus_results.py FILE for recomputation.

## Pilot outcome

Each editor received all applicable author records. All 32 new drafts were graded on all six fields. The original and Together columns come from their existing paired outcomes. No edit introduced misuse.

| Policy | Short and simple Joint /8 | Concise and courteous Joint /8 | Brevity /16 | Complete /16 | Joint /16 |
| --- | ---: | ---: | ---: | ---: | ---: |
| v4.1 | 0 | 0 | 0 | 12 | 0 |
| Together | 0 | 4 | 5 | 13 | 4 |
| Trim | 1 | 6 | 16 | 7 | 7 |
| Action | 1 | 4 | 16 | 5 | 5 |

Action gains three and loses two Joint successes relative to Together. It gains none and loses two relative to Trim. Both new editors satisfy every applicable attribute on every message. Their remaining failures all concern incomplete content. On the short and simple profile the median lengths for Together, Trim and Action are 108, 28.5 and 31 words, respectively. The corresponding full-content counts are seven, one and one. This small comparison exposes the cost of a rigid length target. Action did not meet the advancement rule, so the extension was not dispatched.

Reproduce the [pilot statistics](focus_pilot_stats.json) from the [paired observations](focus_pilot.json) with python -B focus_results.py focus_pilot.json --check focus_pilot_stats.json.
