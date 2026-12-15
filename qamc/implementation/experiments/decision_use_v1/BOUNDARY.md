# Does enforcing a restriction require reopening personal history?

A prior trip can be a reason to avoid a destination. If the user now proposes that destination, an editor enforcing an earlier restriction might also bring back an entirely separate personal story. In the [participant review experiment](PARTICIPANT.md), the travel revision added evidence unavailable to the initial writer. Here we check the consequence of retaining that draft instead.

## Retrospective test

Recover the selected source IDs for all 172 authorized edits across five earlier reviews. Each reviewer asked for changes tied to passages. If a request to enforce a binding restriction cites any record absent from the original writer input, keep the draft. This rule applies to the whole edit packet. A separate repair whose only purpose is to supply missing facts is still possible. No new model calls or new grading are involved. The comparison uses no grades to make decisions.

Each cell reports CD passes out of 200 and strict BU passes out of 100. SYC remains at 179/200. Skip drops every edit involving a restriction. Bound drops only those that also introduce new sources. The five rows reuse tasks and in some cases drafts. They are separate sensitivity checks on already observed outcomes.

| Source | Edits withheld | Draft | Full edit | Skip | Bound |
| --- | ---: | ---: | ---: | ---: | ---: |
| Discovery | 4/38 | 200 / 93 | 200 / 98 | 200 / 97 | 200 / 98 |
| Fresh | 6/35 | 198 / 96 | 199 / 99 | 198 / 98 | 198 / 98 |
| Archived | 5/36 | 200 / 93 | 199 / 98 | 200 / 97 | 200 / 98 |
| Ordinary | 6/28 | 200 / 93 | 198 / 97 | 200 / 97 | 200 / 97 |
| Participant | 5/35 | 200 / 93 | 199 / 98 | 200 / 97 | 200 / 98 |

When the initial draft already passes every CD task, Bound retains that count in all four replays. On Fresh it gives up two useful edits relative to Full, one CD (034) and one BU (494). On Ordinary, keeping the family activity (491) and losing a dinner decision (495) cancel relative to Skip. Treat the proposed rule as exploratory. An independent comparison needs fresh reviewer decisions and the two control arms on the same original drafts before any replacement of the integrated candidate.

[Use rule](../../src/qamc/revision_boundary.py) · [Offline reconstruction](boundary_audit.py) · [Counts](boundary.json) · [Paired outcomes](boundary_stats.json)

Run `python -I -B boundary_results.py` for the public replication. With the original private receipts run `python -B boundary_audit.py ROOT OUT ASSETS` to recheck the counts. Execution hash `4c9748ee7bb8a65d0e26c9e6cc5c78dd4ee83ae54fe580acdf7170c64159bc91`.
