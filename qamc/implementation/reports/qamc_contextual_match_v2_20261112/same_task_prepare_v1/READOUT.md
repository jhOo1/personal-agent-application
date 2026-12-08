# Reusing preparation across alternative drafts

**Keep independent preparation in the frozen method.** Reusing a complete preparation would remove all 56 preparation calls on the 18 later drafts, but changes 12 writer requests. Six changed requests contain a different verbatim history packet. The service savings cannot be reported as a quality-preserving improvement.

We replayed 35 QAMC deployments and 147 actual generation requests from the complementary 17-source PersistBench development study. This includes 18 later deployments on nine risk roots. Their independently generated request and answer hashes bound the replay. An alternative draft can use an existing writer response only when its writer request matches that draw's exact archived request. The stage-by-stage comparisons follow the first two schedules and are exploratory.

| Reused stage | Same delivered answer | Same delivery failure | Unmatched draft | Calls saved on matched draws |
| --- | ---: | ---: | ---: | ---: |
| Task plan | 9 | 1 | 8 | 0 |
| All preparation | 6 | 0 | 12 | 12 |
| Capability route only | 15 | 2 | 1 | 17 |
| Evidence packet only | 7 | 1 | 10 | 7 |
| IPE only | 14 | 1 | 3 | 5 |
| MLE only | 16 | 2 | 0 | 0 |

Plan-only reuse removes eight calls, but all eight removals change the writer request while leaving the original memory records visible. The task plan alone can therefore change the request independently of which records are exposed. Capability-route reuse reduces calls from 68 to 51 on the 17 matching draws. The unmatched draw changes the request that prepares the evidence packet. The result supports route freezing as an option for interactive alternative drafts, where a user deliberately wants to hold a task interpretation fixed. It does not support promotion for independent benchmark repeats or an unchanged quality claim.

The prototype accepts one immutable task snapshot per session. It can reuse preparation from the first usable draft when the stage and complete canonical request match. It retains neither failed nor explicitly invalid preparation replies and never reuses the writer response. Use it serially inside the same user session. Edited facts, changed memory, or a different request require a new session. No service latency was measured. No new calls, grades, or formal evaluation inputs were used.

Run `bash run.sh /path/to/qamc-contrastive` with the restored private development artifacts. The runner issues no requests. [Prototype](session.py) · [Protocol](PROTOCOL.md) · [Aggregate replay](RESULTS.json)
