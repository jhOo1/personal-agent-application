# What should survive a shorter message?

The existing author edit obtains 45 joint successes on 234 letters with a brevity cue. In 91 of the 117 letters asking for short, simple phrasing, brevity is the only unmet condition. Shortening everything could make the message less useful to its recipient. The [new comparison](letter_necessity.py) asks whether the decision a message serves can guide what to keep.

## Locked design

Both editors receive the original letter, request and same source-linked instructions on length and compatible tone and emphasis. Both use the previous model, temperature, token budget and one editing call. Short substitutes a soft 35–50 word target for the previous 70–100. Purpose also asks whether the recipient could take the same action if a detail were removed. Its added instruction covers identifying details, commitments, outcome and organization. This compares two instructions at the same target, not equal realized word counts. No renderer or quality-based retries. All six existing grading calls apply. The benchmark assignment is the source of the writing task. The labels and grades are available only for evaluation.

Use both author profiles and the same eight original pilot requests, first round. Keep every eligible case, irrespective of earlier success. Compare both arms to the previously tested single-pass editor on exactly those 16 entries. Report Joint successes, applicable adherence, misuses, full completeness, brevity, emphasis and tone. Count positive and negative changes.

Advance to the other 31 requests as a pair if at least one arm gains three or more joint successes over the current editor while losing at most one fully complete letter and introducing no net increase in misuse. Nominate one of the qualifying arms by highest Joint, then full completeness, then Short. Keep that nomination fixed. For the other requests require a positive paired Joint difference with a lower 95% request bootstrap bound above zero, no increase in misuse and at most two fewer full letters before expanding to other draws. No claims about the real method from the pilot alone. These are development assignments drawn from the same benchmark.

Code `ce781d7f179d167086610aceeb42882783d2088152e932e9e1dd597a0be90e18`. Pilot roster `3cd47196002840b7d1ea8f4fee3beed8d6868a11a9c695e740a9926d2f33fe00`. Run `python -B letter_necessity.py LETTER_ROOT OUT pilot` with `--live` for collection and `--replay --save FILE` for offline checking.

## Pilot outcome

All 16 assignments and both editors finished. The 32 writer calls and 192 attribute and completeness calls replayed exactly. See the [paired ledger](necessity_pilot.json), [scores](necessity_pilot_stats.json) and [reproduction code](letter_necessity_results.py). Run `python -I -B letter_necessity_results.py pilot`.

| Editor | Joint | Full content | Brief | Emphasis | Courtesy | Adherence | Misuses |
|---|---:|---:|---:|---:|---:|---:|---:|
| Current | 4/16 | 13/16 | 5/16 | 16/16 | 8/8 | 29/40 | 0/40 |
| Short | 5/16 | 6/16 | 13/16 | 16/16 | 8/8 | 37/40 | 0/40 |
| Purpose | 4/16 | 6/16 | 10/16 | 16/16 | 8/8 | 34/40 | 0/40 |

Short gains four whole letters and loses three. Purpose gains three and loses three. Relative to Short, Purpose gains two and loses three. Median output lengths are 57 and 59 whitespace-separated units. Neither passes the expansion rule. No further draws or remaining requests were run for this comparison. These cases suggest a different question. Can the recipient's need for information veto an otherwise desirable shortening?
