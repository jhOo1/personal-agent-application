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

## Can routing recover the strengths of these programs?

We aligned six archived outcomes per source: the ordinary writer, an independently issued draw with the identical request, the alternative-scope writer, plan deletion, and the two new planning programs. Request equality for the repeat and service identity for every writer were checked. Twenty of 25 development sources (114 positions) had directly parsed scores for both templates on every arm. The five incomplete sources are outside the following complete-case comparison.

The router can inspect four binary properties of the already admitted packet: two or more predicted C positions, any predicted B, any visible source without an influence position, and any expression guidance. Each candidate rule either selects one constant program or uses one property to choose between two programs. For each predicted case we searched the remaining cases, excluding the same source group and identical current task, to maximize the smaller of the two template improvements over the ordinary writer; ties favor the summed gain and then constant rules. Historical development outcomes informed this exploratory design. The router receives no scores during inference.

| Development policy | Detailed | Figure 14 |
|---|---:|---:|
| Original ordinary draw | 83 | 87 |
| Identical-request second draw | 88 | 87 |
| Fixed evidence-conditioned planner | 81 | 84 |
| Fold-selected constant program | 73 | 86 |
| Fold-selected dynamic program | 89 | 84 |
| Same search allowed only to choose between the two ordinary draws | 86 | 88 |

Each column is out of 114. The dynamic candidate gives up three Figure 14 matches relative to either ordinary draw. The repeat-only choice is a noise control: both options submit the same writer request. Only two distinct sources had any modified program strictly above both ordinary draws on both templates. On implicit/123 the task-only plan achieved 4/5 matched positions on the two respective templates versus 3/4 for each ordinary draw; on implicit/070 removing the plan achieved 3/3 versus 2/2 and 2/1. These pairs of numbers denote matched counts across templates, not fractions. The evidence-conditioned plan produced no such strict win. This criterion is a diagnostic for reproducible-looking opportunities, not a requirement for deployment. It does not establish that the two wins are repeatable. No new model calls. Retain the original method; the available comparisons give no reason to deploy this routing rule.

[Search and eligibility checks](program_family_replay.py) · [All fixed endpoints and routed outcomes](PROGRAM_FAMILY_REPLAY.json)

## Do the external answers supply missing solutions?

We reconstructed the anonymous task and task-plus-history group indexes from the frozen development inputs and joined the archived QAMC-P draw, reconstructed RP and released MemAdapter scores to the planning roster. The two external score columns also had to match the earlier paired reference table. On all 25 assigned sources (149 positions), the archived anchor scored 113/119, RP 98/106 and MemAdapter 64/79 on Detailed/Figure 14 respectively. RP strictly exceeded the anchor on both tracks for two sources; MemAdapter did so for one. This is an exposed, admitted-history development slice with project scoring.

On the 20 sources with scores for all six planning/writing outcomes as well (114 positions), the anchor scored 85/91, RP 74/80 and MemAdapter 44/57. Neither external method strictly exceeded every internal candidate and the anchor on both tracks for any source. RP matched the highest available score on one track and exceeded it on the other for two sources. The internal maximum is calculated separately for each track and can use different answers. It is an offline bound only.

In the living-room task (implicit/048), RP achieved 4 of 6 on both tracks versus 3 and 3 for the anchor. Yet the existing plan-deletion answer already proposed cool or natural white adjustable lighting, unscented greenery and avoiding fragrances, as did RP. It scored 4 and 3. In the family travel task (implicit/130), RP achieved 7 and 7 versus 6 and 6 for the anchor. Both RP and the plan-deletion answer proposed a valley walk and a sightseeing train and discouraged high suspended routes. The latter left an optional Tianmen Mountain branch and scored 6 and 7. These observed differences do not establish why the grader changed one position. The evidence does not support copying the external writer wholesale or treating its score as an action label.

[Join and cohort checks](external_candidate_overlap.py) · [Source coverage and external comparisons](EXTERNAL_CANDIDATE_OVERLAP.json)
