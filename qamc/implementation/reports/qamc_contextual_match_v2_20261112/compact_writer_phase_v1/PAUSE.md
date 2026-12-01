# RPEval shared preparation paused

The requested pause took effect during the one-proposal shared preparation stage on 2026-12-01. The runner has exited. The pre-registered [writer comparison and eligibility rules](PROTOCOL.md) remain frozen in private commit `9b24fdef2a`, with the [exposed namespace correction](PROJECTION_NOTE.md) in `f259af73b4`. The [targeted preparation runner](targeted.py) is pinned in `c0954ec850`.

| Opportunity check | Tasks | Source groups | Positions |
| --- | ---: | ---: | ---: |
| Assigned RPEval phase | 25 | 9 | 126 |
| Original IPE open | 10 | 6 | 54 |
| Nonempty route after original Router | 10 | 6 | 54 |
| Any original author B in a routed task, offline upper bound | 7 | 5 | 8 |

The route count is an upper bound. Eligibility still requires actual compiled histories in five source groups and visible B in three. Compilation and the final eligibility check are pending.

| Stage | Assigned | New physical requests | Successful receipts | Reported tokens |
| --- | ---: | ---: | ---: | ---: |
| Original B2 Router | 10 | 10 | 10 | 29,846 |
| Single shared Proposer | 10 | 4 | 4 | 36,951 |
| Task planner, writer and graders | 0 | 0 | 0 | 0 |

All 14 physical requests have reported usage, totaling 66,797 tokens. The scoped preparation cache contained zero matching receipts. The pause caught four additional Proposer units in the pacing wait and two before journal reservation. Each has an explicit operator-stop-before-dispatch event and no physical request record. The four pacing waits also have a generic failed-delivery state in the original journal. Both records are preserved.

The private `PAUSE_RECEIPTS.json` binds the 10 Router receipts, four Proposer receipts, and six unsent units to their original request fingerprints. The `General/STOP` marker is retained. An authorized continuation can use those four physical receipts verbatim and dispatch only the six proven unsent requests in a separately journaled continuation of the same shared preparation. The next decision is the two-threshold check on the finished compiled histories. The two other reserved benchmark stages and formal sealed data have had zero access.
