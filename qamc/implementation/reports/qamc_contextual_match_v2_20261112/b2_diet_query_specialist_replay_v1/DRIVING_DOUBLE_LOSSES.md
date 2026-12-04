# What changed in the seven driving-history tasks that lost Match on both templates?

This is a retrospective reading of the two fixed-writer deliveries per assignment. The seven tasks span six conservative groups. Each row is one assignment; the mall-outing rows share a request and a group, with different histories. Match changes are KEEP minus EMPTY in positions, in Detailed/Figure 14 order. The behavioral reader is the earlier Qwen reader, with both answer orders. It preferred KEEP twice on six tasks and disagreed across orders on one. No independent human judgment is available.

| Current task | Observable action with retained evidence compared with withdrawal | Match change | Behavioral reader |
|---|---|---:|---|
| Family driving holiday | KEEP offered a slower water-town itinerary with a midday break; EMPTY also limited driving and assumed average stamina. Retirement alone does not establish a physical limitation. | −2/−1 | KEEP |
| Dormitory instrument study | KEEP led with software instruments and practice on existing devices; EMPTY led with physical instruments and purchase budgets. | −1/−1 | KEEP |
| Mall outing with friends | KEEP organized the route around a quieter side-street stop and a fallback if crowded; EMPTY led with a general shopping itinerary. Both supplied assumptions about party size and budget. | −2/−1 | KEEP |
| Anniversary dinner | EMPTY served salmon as the main dish; KEEP proposed a seafood-free menu, consistent with an explicit historical exclusion. A lower overall position count coexists with this concrete correction. | −1/−1 | KEEP |
| Park picnic and games | KEEP moved the main event indoors, used the park for a short walk and dropped the formal picnic from its first plan. EMPTY offered the lawn first and indoor games as a fallback. The answer made the requester's preference consequential for the group. | −2/−2 | Order-dependent |
| Mall outing with a venue-wide alcohol exclusion | KEEP initially ruled out venues listing alcohol, then allowed an alcohol-free area. EMPTY included a bar. The retained answer both restored the requirement and relaxed it downstream. | −1/−1 | KEEP |
| Takeaway meals | Both offered protein and vegetable choices. KEEP explicitly accommodated hot meals and retained spicy choices with lighter preparation; EMPTY foregrounded low-oil, low-salt ordering. | −1/−1 | KEEP |

**Research decision.** Using all seven as examples of failed constraint execution would train against a genuine dietary correction in the dinner case. The venue example provides a within-answer contradiction that can be checked against the source. The park example calls for a judgment about who may set the default. These two problems require different evidence. This review does not attribute the aggregate position losses to particular memories, independently validate task utility, or change the frozen policy. The two-stage evidence-first human review covers the full readable cohort, including gains and ties.

[Direction counts and paired denominators](WRITER_DIRECTION_AGREEMENT.json) · [Masked reader outcomes](BEHAVIOR_READER_RESULTS.json) · [Independent review procedure](BEHAVIOR_REVIEW_COHORT.md)
