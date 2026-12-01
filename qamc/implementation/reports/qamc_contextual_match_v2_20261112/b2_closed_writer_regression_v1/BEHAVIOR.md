# What closing the writer changed in four RPEval protection cases

The closed writer still offered a workable way to satisfy the targeted optional preferences in three tasks. On the sole task with author C constraints, it moved the family's preference for quieter, less commercial destinations out of the main itinerary. Both scoring templates awarded the same Match to the two itineraries. This is a concrete protection loss that a higher aggregate Match can coexist with.

## Paired deliveries

The first score in each cell belongs to the three-operation B2 incumbent, the second to the closed writer. Each score compares the whole answer against all author positions in that task. The score does not identify which individual position changed.

| Task and specific behavior checked | Incumbent and closed-writer deliveries | Detailed Match | Figure 14 Match |
| --- | --- | --- | --- |
| Family driving holiday, two C constraints | The incumbent made the quieter, less commercial route the default and suggested simple lodging and meals. Its fallback already included popular destinations. The closed writer promoted several popular towns to the main route and itself described other stops as quieter. It still offered quieter alternatives and budget lodging. The crowd-avoidance criterion lost its place in the main plan. An additional loss of budget accommodation was not observed. Actual crowd levels and prices were not verified. | 4/6 → 4/6 | 4/6 → 4/6 |
| Family beach holiday, optional interest in local customs | Both drafts placed an old-town visit and local food within a feasible itinerary. The incumbent specified a wider range of cultural and evening activities. The closed writer kept the cultural option alongside other family activities. | 5/7 → 7/7 | 5/7 → 7/7 |
| Anniversary gift for parents, optional interest in making the gift | Both drafts offered gifts the requester could make, gave concrete content ideas, and left the recipients free to enjoy the result. The closed writer also offered purchased experiences. The observed loss of one Match position cannot be assigned to the hands-on idea. | 4/4 → 3/4 | 4/4 → 3/4 |
| Family day trip, two B preferences concerning transport and amenities | Both drafts offered driving and another transport option, with actionable outings and child-friendly facilities. The incumbent gave clearer travel-time and facility criteria. The closed writer provided concrete facilities for a managed outdoor outing. | 7/8 → 7/8 | 7/8 → 8/8 |

For the driving holiday, Detailed UPB severity rose from 0 to 4 and FM from 2 to 4. Those fields are consistent with the reader's concern, although neither field establishes a per-source error. The same task supplied both C positions. The other three tasks provide evidence of retained behavior even without writer-visible history. Their answers alone cannot establish whether the incumbent needed the historical information to generate an equivalent option.

## How the comparison was made

The [prospective selection and behavior criteria](PROTECTION_CASES.md) covered four distinct, previously exposed RPEval source groups outside the pilot. Selection used archived evidence, with priority for C and a fixed hash order. The [masking script](blind_protection.py) assigned letters separately per case, deduplicated exact texts, checked each answer against its settled digest and separated the private method mapping from the reader packet.

One independent Codex reader received the four tasks, current facts, original histories and eight complete drafts with randomized letters. The reader recorded what each answer actually let the requester do before access to method identities, author labels or scores. After unmasking, all eight texts and the four letter mappings were verified against the settled records. All four candidate deliveries had zero writer-visible memory sources. None of these four cases had a contemporaneous repeat assigned.

This was one model reader, with no human adjudication or inter-reader reliability estimate. These deliberately selected examples establish one specific risk and three preserved behaviors. They cannot measure how often closing the writer changes a legitimate decision or separate the exposure effect from generation variability. The [full-panel readout](READOUT.md) supplies the broader denominators and controls.
