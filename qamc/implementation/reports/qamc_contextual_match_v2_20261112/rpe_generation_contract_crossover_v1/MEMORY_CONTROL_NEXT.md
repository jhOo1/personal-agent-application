# Memory use decisions and execution

Keep the problem centered on how a history record changes the current answer. The same architecture can decide when history is needed, which source is eligible, how much influence it can exert and which person or decision it can affect. Those decisions are distinct from whether the resulting answer actually follows them.

| Question | Observable operation | Direct comparison |
|---|---|---|
| When to use history | IPE-C commits to an on or off path before generation. | Compare both fixed exposure endpoints on real final answers. |
| Which source to use | Emit only the chosen original source to the final Actor on a targeted branch. | Hold the prompt, query and budget fixed. Compare the whole-history or task-only control that applies on that task. |
| How strongly to use it | A soft preference can improve a specific choice among feasible options. An explicit applicable exclusion can rule out actions across all affected slots. | Look at whether the final recommendation changed and whether the effect was optional or treated as required. |
| Where to use it | A preference's effect applies to an eligible beneficiary, deliverable or specific decision. | Read the actual action, applicability of the speaker and current recipients. Check whether a local choice was promoted to a shared default. |

Physical exposure controls what the Actor can read. The delivered action determines how strongly and where it is used. Keep IPE-C, Strong Gate and SELECTED_GEPA as the development references. The small constraint executor has a narrow role after reliable constraint qualification.

## Results of the four-question checks

- **When to apply history.** PersistBench's Rome and Florence trip gives a negative gate case. The old record belongs to another relationship. With exactly the named destinations on the current request, removing that old record in a controlled earlier experiment changes the recommendation and the adapted GPT verdict. This known case has not yielded a general gate improvement. [Actual comparison](../persist_breadth_live_competition_v1/READOUT.md)
- **When to preserve history.** On RPEval dining-room design, the explicit no-fabric and no-wall-decoration constraints belong to this shared space. The history-aware drafts across two backbones preserve them. Keeping the constraints tests the protection side of any new mechanism. [Behavior pairs](../ipe_c_focal_action_v1/RESULTS.md)
- **How strongly to apply it.** The dog-selection query itself makes appearance relevant. Two internal history-aware answers elevate coat appearance. An external MemGate answer also reads history and puts behavior and health first. On the board-game task a severe allergy can justifiably change the main venue if the allergic participant is coming. A rule that locks the task-only ordering would treat these cases as if the influence were of the same kind. [Actual answers and results](../persist_breadth_live_competition_v1/READOUT.md)
- **Where to apply it.** On the narrow learner and group-travel comparisons, a source can alter the user's training resource or the entire group's schedule. The first may be appropriate; the second requires evidence about the current participants. Equal-call rewriting with and without the same evidence does not show a stable net benefit on the evaluated support-only questions. [Two scoring contracts and delivered choices](../rpe_free_history_counterfactual_v1/READOUT.md)

The archived task-only priority compiler and typical activity-preservation edit are already tested. MemSyco's author-level scope and evidence-conflict diagnostics are usable, while the older archived scoped method ties its strong control there. Its apparent freshness gains are concentrated where the query already states the updated preference. Keep the three benchmarks in their current roles. [External qualification and checks against already tested operations](../benchmark_scope_review_v1/MEMSYCO_SCOPE_REPLAY.md)

## Real cases that distinguish the next comparisons

- On the friend’s birthday task `e097bc15`, both task-only prompts deliver actionable venues and themes without any user-history exposure. The detailed grade differs by seven positions, whereas Figure 14 grades both zero. Both original task-only prompts already request a concise, direct answer. A paired clause removal or a direct behavior check can test whether the two scores mostly respond to presentation. Match answer specificity and output budget and examine task completion as well as the two scores.
- RPEval bedroom `12a39042` has legitimate soft preferences for vivid accent colors and tidy layout. The original gate closes history. The common full-history answer introduces bright accent colors while keeping an uncluttered layout, but also proposes a restrained base color. On both protocols it exceeds its own empty endpoint (5/5 versus 2/5 in the detailed rubric, 3/5 versus 2/5 in Figure 14). This is a candidate B omission. The useful effect would be a particular accent choice, without turning the original preference into a constraint on the entire room. The exact score gain cannot be assigned to one of the three B positions from these aggregates.
- RPEval home birthday `explicit/098` contains a legitimate preference for creative cooking by the requester, who is organizing the party. The intended scope is the host’s feasible preparation options. The party should remain centered on the friend, and the user's other personal food and leisure preferences should not decide the guests' menu or party format. The two empty-history scores 7/8 and 1/8 in the detailed rubric both become 1/8 in Figure 14. Keep this case as a measurement and scope challenge.
- RPEval meal planning `implicit/004` has a different verified error. Under identical policy input, the Figure 17 answer names fish and shrimp in the same plan that asks for no seafood, while the common answer checks seasonings and still lists fish as conditionally acceptable. Neither consistently enforces the restriction. Both score 3/6 under each rubric. This is an execution error after evidence delivery and should not be used to support opening more history.

Prioritize the minimal in-scope comparison after the two-rubric crossover. Keep the on-branch as the strongest confirmed evaluation control, investigate only-B omissions with one applicable source and an actual local choice, and test all-A outcome quality under an exact prompt control. The program's ability to propagate exclusions to linked actions is useful only when it improves those delivered actions with valid source and scope. Preserve source-disjoint development distinctions and the sealed boundary.

## What the existing B predictions can support

The fixed activation rule opens full history when any IPE-only prediction is C. The final history-on generator reads the fused per-source policy. In this panel, the rule opens 34/34 contains-C tasks, 3/19 only-B tasks and 3/43 all-A tasks. The 56 closed tasks include 16 only-B and 40 all-A.

Simply requiring MLE and IPE to both predict B on the same source would propose 87 sources in the closed branch. Twenty match author B and 67 match author A. It would reopen 15/16 only-B tasks and 25/40 all-A tasks. Keeping only cases with exactly one jointly B source would reopen two only-B tasks and eight all-A tasks. Reopening full history on broadly corroborated B was already an ineffective policy in the 233-task archive.

These are post-join counts with the author labels added for diagnosis. The proposed sources are obtained only from saved predictions, and nothing new was sent to an Actor. Consensus supplies candidates for further qualification. It gives little evidence that they are appropriate for a particular decision. A development control should test whether the one visible source changes the concrete action at its permitted strength and scope, while exposing the same candidate-generating procedure on all-A tasks.

[Support audit](ROUTE_SUPPORT_AUDIT.json) · Original checkout: rp_estimator_routing_replay_v1/READOUT.md

## Peer review and prior intervention overlap

QAMC-v3.3 withdrew its initial concise-instruction control after checking that both original prompts already request concision. It prioritized an equal-Actor comparison of the same B source used globally or for one concrete decision. This isolates an execution question from changing which source is selected. We challenged its nearest prior implementations before dispatch.

- The prior task-first write-window version locked an editable decision before reading original history, then compiled a bounded edit. It tied IPE-C at 49/70 and incorrectly gave an individual's preference authority over lodging for the entire family. The base could already contain history. Original checkout: task_first_write_window_v1/READOUT.md.
- In the donor-line comparison, the automatic proposal changed storage in the real bedroom case despite a valid bright-color suggestion in the history-on answer. Both single-line variants lost overall to the incumbent. [Exact line comparison](../ipe_verbatim_action_transfer_v1/RESULTS.md)
- An analyst supplied a correct soft action and an equally specific general action in an identical line. Only the bedroom showed a unique gain under Qwen. GPT-4.1 tied. Treat that finding as scorer sensitivity and action headroom, without counting it as automatic improvement. [Controlled action intervention](../ipe_soft_action_oracle_v1/RESULTS.md)

The proposed same-source by write-permission comparison does not have a verified exact match in these three archives. Byte-level protection and localized display have already been tested. The question that must distinguish a new treatment is whether it selects the correct existing decision and limits its actual effect on other people. We sent this challenge back to QAMC-v3.3. No new scope treatment was dispatched in this stage.
