# Marginal effect of withdrawing use instructions

The existing projection result compares whole writer requests. On the 25 matched tasks, clipping records and their use instructions together changes Figure 14 Micro from 112 to 132 of 159. A prior-reader rule constrained to retain the same number of sources reconstructs every deployed request on these tasks. The existing result therefore supports a joint operation; separate attribution to agreement between readers remains open. [Existing comparisons](PROJECTION_ROLES.md)

The proposed intervention keeps the deployed source subset, plan, writer, generation parameters and stage order. The control would restore only the use-field entries attached to the withdrawn sources. It would preserve each selected record's own use fields. A restored use can contain record information or increase prompt length; any estimated effect would apply to withdrawing that field as implemented. The comparison belongs to the eligible development subset.

## Offline feasibility

The 25 assignments yield 25 distinct changed requests and span 14 conservative source groups (eight singletons, four pairs, one group of four and one of five). They have 159 preference positions. The intervention would restore use entries for 64 removed sources. Influence changes on 23 tasks, Grounding on 18 and Expression on 18. All 37 restored Grounding entries are record identifiers.

The original projection audit's nine-study archive (30 SQLite journals) contains no exact successful same-service writer receipt for the changed requests. For the deployed requests it already provides all 25 drafts and 25 grades per rubric. Coverage of other journals is unknown. Grades for the changed requests can be matched only after their draft text exists. A single-rubric study would need at most 25 new writer responses and 25 new Figure 14 grades. This note records feasibility; the changed arm has no measured score.

The private source manifests are the two existing development waves `dominant_packet_contrast_v1` and `dominant_packet_remainder_v1`. Their Writer, DetailedJudge and Figure14Judge manifests, terminal receipts and settlements bind the deployed arm. Group counts use the registration's group field for these 25 assignments. The original [archive search](narrowing_audit.py) lists the lookup scope, and the [projection implementation](../dominant_packet_contrast_v1/candidate.py) defines what is withdrawn.
