# Which details should survive an author's request for brevity?

A letter that names an action may still omit its basis. For example, an appeal that identifies a transaction and requests reconsideration can leave the recipient without grounds for a decision. The [earlier editing comparison](FOCUS.md) met brevity requirements on every pilot item and lost required content.

## Design fixed before the new edits

Compare two edits of the original message. Trim removes words and consolidates sentences. Keep asks which details the recipient would need from an author with no brevity preference, then checks whether removing a fact would require a follow-up. Both editors have the same letter, recipient, request, author cues, writing budget and guidance on length. Use 45–55 words for short and simple notes and 65–80 for concise professional writing, with the same exception for required information. Each condition uses one writing call and all six existing grading fields. No length-based rejection, additional formatting step, judge feedback or selection among outputs.

Compare against the earlier Together and v4.1 answers on the identical first-round cases. Test the original eight pilot assignments, crossed with both author profiles. Record paired Joint success, completeness, misuse and simultaneous adherence. The pilot is exploratory. The 31 complementary requests use different source texts but their old editor outcomes have already informed design.

For each candidate independently, extend only if it improves Joint over Together, passes at least two short-and-simple cases, preserves at least the v4.1 full-content count and has no additional misuse. If either qualifies, run both on the remaining 31 requests for a matched comparison. Require a positive lower bound of the assignment-clustered 95% interval for Joint over Together on those 31 before considering further rounds, with no loss in full content relative to v4.1 and no extra misuse. To attribute a benefit to Keep, also require a positive lower bound against Trim. Otherwise treat any gain as an editing result without a specific attribution.

- Fingerprint `49db617f638bb205423ea9e3cffe0705ace29ad2589a3ea9c618ea4050da07a4`
- Use `python -B recipient_run.py LETTER_ROOT OUT --panel pilot --live`, then replace `--live` with `--replay --save FILE` for offline reproduction.

## Pilot

| Policy | Short and simple Joint /8 | Concise and courteous Joint /8 | Brevity /16 | Complete /16 | Joint /16 |
| --- | ---: | ---: | ---: | ---: | ---: |
| v4.1 | 0 | 0 | 0 | 12 | 0 |
| Together | 0 | 4 | 5 | 13 | 4 |
| Trim | 2 | 4 | 13 | 8 | 6 |
| Keep | 2 | 5 | 13 | 8 | 7 |

Both options gained a complete message and lost five relative to v4.1. Neither misused any preference. Keep gained four and lost three Joint successes against the matched Trim control. Giving more space and protecting the basis of the message recovered two short-and-simple successes, but both conditions missed the full-content requirement. Stop this experiment at the pilot.

Run `python -I -B recipient_results.py recipient_pilot.json --check recipient_pilot_stats.json` for the [paired observations](recipient_pilot.json) and [summary](recipient_pilot_stats.json).
