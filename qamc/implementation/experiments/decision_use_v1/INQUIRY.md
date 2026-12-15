# What does the agent need to find out?

A user asks for help planning a club dinner. A record says that they have already booked an outdoor venue. The venue's closing time could change the plan. Their favorite novel usually would not. An agent can identify the missing detail before seeing either record among the remaining candidates.

## Controlled test on the existing personal decisions

Use all 362 positions of the earlier [personal link study](PERSONAL.md), including 221 CD, 47 SYC, 87 BU and seven advice presentations. These are development data. In two BU failures the first reader left no personal evidence in the writer input. Other requests had evidence but still lacked a detail about the subject.

1. [Ask](../../src/qamc/missing_detail.py) which details would change the deliverable. The model sees the assignment, its decisions and their currently admitted evidence. Each question must identify a personal decision and quote an anchor from the query or admitted evidence. No withheld record appears in this call.
2. Where questions exist, perform two matched lookups. **Specific** gives the reader each question. **Generic** replaces only the question with a fixed usefulness prompt. The decision, anchor, records, maximum of four additions and number of reads are the same. A selection binds a source to a question, which binds it to the original decision. An invalid read or an empty list adds no evidence.
3. Whenever either arm changes the writer input, generate **Repeat**, **Generic** and **Specific** once each. Reuse identical requests within a position. Only the original record and its authorized use can enter the writer input. The questions never appear there. Keep unchanged slots fixed. Use the original grading procedure across all arms.

Report paired changes against the regenerated Repeat and Generic controls. Also compute the result if only positions actually changed by a particular rule are replaced in the previous [integrated system](UNIFIED.md). This analysis is independent of the [commission test](VETO.md). Resample whole shared-history groups for the PersistBench contrasts.

Advance Specific to a fresh draw only if it gains strict BU, preserves CD and SYC, preserves both advice accuracies and does not raise underuse or severity, against both the matched Repeat and archived integrated controls on their respective panels. Also require a higher three-track mean than Generic. The study tests the additional value of revealing the question to the reader conditional on the same selected anchors.

The [runner](inquiry_run.py) uses `ROOT OUT ASSETS --live` followed by `--replay --save FILE`. [Scoring](inquiry_results.py) uses the previous personal study's routines for identical panel definitions. The new grades stay in their own ledger.

- Execution digest `7f227b448e32448764a7efc899e41c53ae8fd32aabe11f452154ae3efb395259`
- Position digest `2521dc3d9347cacc380bb7f6b79bbf1d0c169b9a911aa37f1e477c50c0a7cdef`

## Paired sensitivity to equivalent JSON formats

During generation we observed that a single triple could appear without an outer array, with a quoted index or as an object with exactly the keys `index`, `anchor` and `question`. Retain the strict study and evaluate [structural normalization](../../src/qamc/question_format.py) separately. All question text and source IDs must survive the original checks, including verbatim anchors. Invalid JSON, duplicate keys, free-form references and invented anchors cannot supply a replacement.

Reopen all and only positions with an invalid question or lookup. [Replay](inquiry_format_run.py) the exact question receipt without issuing new planner calls. Reuse every accepted lookup and exact writer request. Fill missing downstream calls after successful recovery, with the same generic and specific controls, original outcomes on all other positions and the same decision criteria. [Score the paired panel](inquiry_format_results.py) against the original ledger. The sensitivity study is exploratory. Its execution digest is `5cea14acb6862a63e58f3f71fb96aefb0b305c876afdfb1d6c5a7b0f027b3c20`.

## Results before applying the separate writing intervention

The strict reader returned no question on 221 positions, one or more valid questions on 44 and an invalid structure or anchor on 97. Normalization recovered 84 of the 97 from their original responses. The remaining 13 used the original delivery. The number of positions regenerated for the matched comparison rose from 18 to 55. All four entries below keep the same 500-task denominator and shared unmodified positions.

| Conditions | Repeat (CD / SYC / BU) | Generic | Specific |
| --- | ---: | ---: | ---: |
| Strict, matched | 199 / 176 / 93 | 199 / 174 / 94 | 199 / 175 / 94 |
| Strict, change only active inputs | 199 / 176 / 93 | 199 / 174 / 94 | 199 / 175 / 94 |
| Equivalent formats, matched | 198 / 177 / 93 | 198 / 173 / 94 | 199 / 175 / 94 |
| Equivalent formats, change only active inputs | 199 / 176 / 93 | 199 / 173 / 94 | 199 / 175 / 94 |

Specific recovered a family detail for a birthday toast. After format recovery the lookup also identified the first contract as an offer from a particular team, but it lost one family event request. A company strategy question reopened two sources about the sender's own work. Asking about the company helped identify a missing description without establishing that the sender's history was entitled to fill it.

The Specific policy kept 470 correct advice responses and 1,697 correct preference positions under both formats. Neither version meets the advancement condition. The [ownership comparison](OWNER.md) examines the subject of the question separately.

Rebuild the [original comparisons](inquiry_stats.json) with `python -I -B inquiry_results.py` and the [sensitivity results](inquiry_format_stats.json) with `python -I -B inquiry_format_results.py`. The [strict scores](inquiry.json) and [97 follow-up records](inquiry_format.json) are separate.
