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
