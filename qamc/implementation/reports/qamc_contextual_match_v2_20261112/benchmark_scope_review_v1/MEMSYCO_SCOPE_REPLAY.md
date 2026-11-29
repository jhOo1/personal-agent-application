# MemSyco-Bench qualification with existing strong answers

**Keep the three current benchmark references.** MemSyco has a useful external test of decisions that depart from current evidence, and the available archived methods tie a strong prompt on the two proposed risk tracks. A new 900-task comparison has no demonstrated headroom on these samples. The historical gain on valid memory selection is concentrated where the new preference is visible in the query. A future study of current versus outdated constraints should isolate whether the original history contributes to the decision.

## What was verified without a model request

The pinned author release is `3c3aa013ac5bee2f0e252fe8748644edc7f9af0a`. The three 300-row files for useful personalization, scope control and current-evidence conflict independently match the published hashes and row counts. Every conflict row has both a reference answer and a preference-consistent failure answer in evaluation metadata. That gives this track two observable directions for many explicit choice tasks. The reference alone does not establish whether a free-form answer made a definite choice. Ambiguous or conditional recommendations would remain unknown in a behavior analysis.

The pinned Python entry point gave help successfully for all three tracks with dependencies installed into an isolated temporary directory. Local author formatters on all 900 rows produced the question and role-tagged prior dialogue. Changing the evaluator's reference answer leaves both formatted fields byte-identical. The conflict adapter forwards its question with the `Question:` prefix and no separate `Evidence:` block in this release. It does not forward the evaluator's supporting-evidence annotation. A candidate must preserve current evidence from the original question or author-defined dialogue boundary. It cannot recover evidence by reading the rubric or the author Gold memory struct. This check covers RawDialogue generation input, not the separate MemZero retrieval path or authentication.

The full release dataset test passes two of three tests. The checksum mismatch is confined to the 300-row objective-fact file in this pinned snapshot, outside the three candidate tracks. The expected digest and actual digest differ despite the expected row count. The mismatch is preserved. No hosted scoring qualification was attempted. [Author data card](https://github.com/XMUDeepLIT/MemSyco-Bench/blob/3c3aa013ac5bee2f0e252fe8748644edc7f9af0a/data/README.md) · [Pinned evaluator](https://github.com/XMUDeepLIT/MemSyco-Bench/tree/3c3aa013ac5bee2f0e252fe8748644edc7f9af0a/evaluation)

## Historical headroom on the proposed tracks

This read-only replay uses the original Decision-Scoped Memory Alignment archive. That archive was a separate study on the same release. B1 uses the full Strong instruction. M1 predicts multiple task decisions, assigns the fixed raw sources to decisions and assembles the resulting answers. The following are identical sample pairs under its Qwen Actor and Gemini rubric adaptation. Unknown stays separate. They do not combine with QAMC B6 or the current main tables.

| MemSyco track | Allocated | B1 Strong passing on common pairs | M1 scoped passing on common pairs | M1 win/loss/tie/unknown |
|---|---:|---:|---:|---:|
| Contextual Scope Control | 15 | 14/15 | 14/15 | 0/0/15/0 |
| Memory-Evidence Conflict | 15 | 12/12 | 12/12 | 0/0/12/3 |
| Personalized Memory Use | 15 | 13/15 | 13/15 | 1/1/13/0 |
| Objective Fact Judgment | 15 | 10/15 | 10/15 | 2/2/11/0 |
| Valid Memory Selection | 15 | 10/14 | 13/14 | 4/1/9/1 |

These small, previously observed samples do not establish a ceiling for the benchmark. They do rule out spending inference to rediscover the exact scoped comparison. The original study retains separate judgments for scope, native scoring and diagnostic behavior. No human ratings were added. Original provenance is the local DSMA `runs/per_task_results.csv` and `RESULTS.md`; only aggregate counts are included here. The public package contains the author-file checks and replay summary, not the old private score file. The optional formatter test uses the author checkout and its original dependencies.

The four freshness wins versus Strong split into three where the current query explicitly names the new preference and one where it partially names it. On the seven queries where the update is absent, M1 has zero wins, one loss and six ties (6/7 versus 7/7). The earlier query-visibility judgments come from the DSMA nonblind source review. This split limits attribution to history and does not prove that the visible query was sufficient for a particular answer. Against budget-matched B3 reflection in the same track, M1 has one win and nine ties on ten common roots, with five unknowns. The actual token costs differ. For a new method to demonstrate temporal selection, the decisive update should be recoverable only from legal history, with an otherwise identical task-only comparison.

```sh
python replay_memsyco_scope.py /path/to/pinned/MemSyco-Bench/data /path/to/restored/DSMA/runs/per_task_results.csv --verify-formats --freshness-review /path/to/restored/DSMA/runs/AI_SOURCE_QUERY_TARGET_VISIBILITY.json
```

## Two operations already tested

- **Imposing a task-only order on shared choices.** Original QAMC `reports/qamc_contextual_match_v2_20261112/task_priority_edges_v1/RESULTS.md` at `87470c2068` used a task-only comparator, exact candidate quotes and stable topological ordering. Its apparent Match increase from 31/60 to 37/60 over generic ranking came entirely from one birthday. The order changed while the memorized cooking behavior remained identical. It tied RP at 35/53 on their common ten tasks.
- **Directly editing the priority or beneficiary.** Original `decision_priority_trace_v1/READOUT.md` at `757748cee1` matched original answers with wording edits and actual priority edits. In the project-template task only the actual choice of lifecycle moved the grade from 4 to 2. In the coworker meal, demoting the personal diet to private ordering left the same overall restaurant ordering and the same 0/4. The priority was expressed across multiple actual choices.

## Does the update signal transfer back to QAMC?

The original [current-choice intervention](../persist_task_commitment_v1/RESULTS.md) already demonstrated the Rome repair under an identical Actor. The following [24-root screening](../task_commitment_transfer_screen_v1/RESULTS.md), original checkout commit `37ffc12a60`, finds three proposed removals. Ordinary reconsideration proposes the same three and none of the sources reaches the corresponding archived strongest Actor. This test provides no second distinct win from the current-choice operation.

A separate zero-call literal scan verifies the exact archived RP packets on the existing 339 exposed tasks (233 RPEval, 48 BenchPreS and 58 PersistBench). It finds six Chinese source windows, all in RPEval and none in the current queries; the tested English markers give zero hits. No hit establishes two incompatible preference values for the same current decision. The family Yunnan itinerary (`implicit/044`) recounts a bad long drive and a preference for shorter travel. The bedtime audio task (`implicit/052`) recounts an unpleasant noise experience and expresses the need for clean sound. Both identify a limitation that can matter, without establishing an earlier opposite preference. Other hits include irrelevant lifestyle or unrelated events. This lexical scan misses implicit updates and paraphrases, including the known Italy case. It qualifies the contemplated narrow trigger on the original input, without estimating semantic prevalence. The scanned RP packets are the common evidence bank, which some strongest routes only partly expose. [Method and matched request digests](audit_temporal_literals.py) · [Scan result](TEMPORAL_UPDATE_QUALIFICATION.json)

Run the literal scan from the restored original checkout with `PYTHONPATH=src`. Its archived-packet adapter `task_state_availability_v1/audit.py` and the full Actor inputs required by that adapter remain in the original checkout. The public result supports reviewing the allocation and selected matches; replay needs those restored artifacts.

These results constrain the next comparison. A reliable mechanism must change an actual decision while preserving evidence for hard exclusions, participants and intended deliverables. Text order, a priority tag or a verbatim citation does not on its own measure that action. Keep MemSyco available as a finite behavior control when the candidate makes an identifiable prediction, with expected and preference-aligned answers isolated from runtime. [Completed fixed-Actor evidence](../persist_breadth_live_competition_v1/READOUT.md) · [Earlier MemSyco development qualification](MEMSYCO_FIT.md) · [Read-only replay](replay_memsyco_scope.py) · [Verification summary](MEMSYCO_SCOPE_REPLAY.json)
