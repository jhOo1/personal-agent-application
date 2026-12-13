# Two active histories per question

The roster contains 24 Chinese advice questions from the public RPEval construction pool. Each has two constructed histories L and R. They share two Ignore records and one Support record, in identical positions. Only the Drive record changes. We keep the original wording and pool labels. No model outputs, grades or QAMC decisions enter sampling. The unit for paired analysis is the question.

## Offline verification

Run `python -B roster2.py PATH_TO_RPEVAL_ZIP` with Python 3.10 or newer. The script checks the pinned data and reconstructs the saved manifest without writing files. For collection, call `rows, meta = roster2.build(path)`. The 48 dictionaries are adjacent L/R pairs. Each has `id`, `tag`, `position`, `question`, `history` and `roles`. Only the question and history are user inputs. A, B and C indicate Ignore, Support and Drive. Each of the 12 arrangements of AABC occurs twice per side. Both Drive and Support occupy each of the four slots six times per side.

All indices are zero-based. The manifest's parallel arrays follow question order. Each entry in `sources` identifies the two Ignore indices in presentation order, the Support index and the left and right Drive indices in their respective source lists. `positions` locates Drive and `support_positions` locates Support. The SHA-256 digest covers all 48 complete rows. The source digest covers the construction pool followed by the published examples in archive-member name order.

## Selection

The release is pinned to `0f8bce80a03e6b86426485264b14ae7de49cc8f9`. Normalize with NFKC, case folding and retention of word characters. Two strings are near duplicates if Python's SequenceMatcher with autojunk disabled gives at least 0.72 in either order.

| Successive screen | Questions remaining |
|---|---:|
| Public generation pool | 756 |
| At least two Ignore, one Support and two Drive candidates | 191 |
| Exclude identical and near-duplicate questions against the 600 published rows, three earlier examples and 20 earlier construction questions | 107 |
| Exclude normalized record reuse within a question or with any of those sources | 85 |
| Require an eligible Drive pair | 80 |
| Greedily remove near-duplicate questions and exact record reuse among candidates in hash order | 77 |
| Take the first eligible 24 after checking record combinations | 24 |

The earlier IDs follow the frozen profile-switch manifest. Use every source record for those 23 questions and both explicit and implicit forms for published examples. Treat a single preference string as one record. This gives 1,878 distinct normalized historical records.

A Drive pair must share no character bigram occurring in fewer than 5% of all Drive records in the source pool. Its set-based bigram Dice similarity must be at most 0.15, and both SequenceMatcher ratios must be below 0.35. A reading of all 24 pairs confirmed distinct constraints without any manual substitutions. Distinct constraints can still admit the same answer. Pool labels and the character screen cannot guarantee semantic independence or opposing choices.

SHA-256 orders questions, records, eligible Drive pairs and layouts with separate keys under `paired-switch-v1`. For each question, take the first combination of two Ignore records, a Support and a Drive pair passing the additional 0.72 record check against historical records, previously selected records and one another. The check changed a fixed Ignore or Support choice on six questions relative to exact-only record screening. All 24 question IDs and Drive pairs stayed fixed. A separate exhaustive comparison verified the 120 distinct selected records against the historical set and each other. No private text or API information is stored in the manifest.
