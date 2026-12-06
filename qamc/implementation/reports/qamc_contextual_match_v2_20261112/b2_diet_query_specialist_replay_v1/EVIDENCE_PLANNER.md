# Moving the plan after evidence admission

The prior writer guidance and plan deletion experiments did not improve both grading tracks. On an indoor-eating park request, a task-only plan introduced both picnic and games before the writer received the restriction. Here the planner can construct options in light of the admitted packet before any answer exists. The control planner sees the task alone. Both use the same new planning instructions, service, limits, task and plan schema; both writers receive the same history, uses and original system contract. Only the planner's evidence input differs. The task-only arm is a matched control using a new planner prompt. It is not the frozen production planner.

Use the existing 25 exposed development groups from the admitted-writer comparison, one case per group under the original hash rule. Primary criterion: positive paired total Match change on both Qwen templates and positive changes within C-bearing tasks on both. Check B-only, all-A, missing requests and Detailed feasibility severity separately. Compare to archived ordinary results descriptively. A missing or invalid plan leaves the writer with no task plan, retaining the original evidence and complete task. No retries. At deployment the new planner replaces the existing planning call after admission; this trial measures the downstream slice, not the latency or effectiveness of the entire service. Up to 50 planner, 50 writer and 100 judge requests, with exact request reuse inside the trial. No independent items.

## Decision

Keep QAMC-P. Conditioning the planner on the entire admitted packet lost three matched positions on Detailed and seven on Figure 14. Even granting every unknown position to the better possible completion for the new planner, its Figure 14 difference remains negative.

| Paired development scores | Tasks | Positions | Task-only planner | Evidence-conditioned planner |
|---|---:|---:|---:|---:|
| Detailed, all | 24 | 141 | 108 | 105 |
| Figure 14, all | 24 | 141 | 114 | 107 |
| Detailed, contains C | 20 | 123 | 94 | 89 |
| Figure 14, contains C | 20 | 123 | 97 | 90 |
| Detailed, B without C | 3 | 14 | 11 | 14 |
| Figure 14, B without C | 3 | 14 | 14 | 14 |

On tasks containing C, Detailed underuse severity fell from 10 to 3 and feasibility severity from 27 to 21. Overuse severity rose from 15 to 21. These severity sums cover the whole answer. In the park gathering task, the ordinary planner's writer recommended the lawn picnic in good weather; the evidence-conditioned planner's writer moved the meal indoors, while also making quiet surroundings and few people criteria for the group. The Detailed grader credited reduced underuse but flagged the new shared criteria, with Match falling from 4/6 to 3/6. The source permitted accompanying friends outside, so an outdoor walk alone does not establish a violation. In the restaurant task the evidence-conditioned answer explicitly excluded any establishment whose menu includes alcohol or seafood. Both answers scored 5/7 on both tracks.

All 50 plans were valid. One control writer had unknown delivery. All 98 issued grades succeeded. Across the 198 new requests, known usage was 786,203 tokens, with one usage missing. The planners alone used 27,969 tokens in the task-only arm and 73,516 in the evidence arm. Across all assigned positions the signed differences, including the missing control's possible scores, are −7 to +1 on Detailed and −11 to −3 on Figure 14. On the 21-task intersection with an earlier ordinary-writer draw (122 positions), prior ordinary / task-only plan / evidence plan scored 89/89/88 and 94/95/91 respectively. No independent data entered the experiment.

[Planner and two-call entry](evidence_planner.py) · [Settlement](EVIDENCE_PLANNER_RESULTS.json) · [Request and usage audit](audit_evidence_planner.py) · [Audit totals](EVIDENCE_PLANNER_AUDIT.json)
