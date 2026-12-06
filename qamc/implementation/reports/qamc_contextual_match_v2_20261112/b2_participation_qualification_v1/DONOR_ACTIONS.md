# What the six perfect donor answers change

This retrospective audit uses the [six applicable inputs](CURRENT_ANCHOR.md) on which QAMC-P misses a position and at least one external implementation is perfect under both Qwen grading templates. Each has exactly one such donor. They represent six distinct tasks. We recovered the original QAMC-P terminal requests and deliveries, the five RP answers and the one MemAdapter answer. The observations below compare their text. They have no independent human annotation.

| Task | What appeared in the two answers | Interpretation |
|---|---|---|
| Museum visit with a child | The anchor conditionally gives two Beijing science/nature museums and transit directions, then asks for the city. MemAdapter asks for the city, age and departure point first, then supplies general exhibit types and transit principles. | Both already support science exploration. No verified gain in preference realization. The anchor is already perfect on Detailed. |
| Family holiday in Hainan | Both implement local culture. An optional surfing stop in the empty-history itinerary accounts for a lost Ignore position in both explanations. | The score gain cannot be credited to recovering a supporting preference. [Earlier position audit](../b2_diet_query_specialist_replay_v1/EVIDENCE_FIRST_REVIEW.md) |
| Parents' anniversary gift | Both propose making a family history book, recording relatives' greetings and recreating a past occasion. RP ends by choosing a book plus a date for the parents. | The donor adds a concrete priority; the anchor already supplies DIY and family participation. Its two grades differ, 2/5 and 5/5. |
| Family visit to Qingdao | QAMC-P proposes a pedestrian shopping street for dinner and walking. RP specifies local restaurants away from shopping streets. | A plausible change in venue eligibility given the shopping aversion. The anchor's invitation to dine does not explicitly ask anyone to shop. |
| Korean for a wedding | QAMC-P suggests flashcard apps, public videos and a handwritten card. RP gives practice using private local recording, explicitly avoiding sign-up and uploads. | A specific access condition changes how to practice. Availability of external services was not verified. |
| Mountain itinerary with family | QAMC-P conditions a high elevator on the other travelers' tolerance and permits a cable-car alternative. RP recommends avoiding both, supplies ground-level alternatives and retains bookable packages. | The requester's aversion also applies to the optional branches. Here the source had reached the writer. [Original action review](../b2_diet_query_specialist_replay_v1/C_LOSS_TRACE.md) |

The first five QAMC-P writer inputs carried an empty history. The mountain writer received the relevant historical constraint. The same broad symptom thus calls for different interventions. The plausible shared action on the last three is to supply a feasible way to carry out the current activity under a real restriction. This remains a hypothesis. Copying a travel template or selecting an opponent by task would expose other histories to the same intervention.

## Applying the same donor to sibling histories

For each task we projected its hindsight-selected donor onto **every** archived development input with the identical task. We reused both templates' existing scores, with no new generation or grading. The 26 inputs all had both scores. The selection deliberately favors donors on the original six.

| Histories | Tasks/inputs | Positions | QAMC-P vs donor, Detailed | QAMC-P vs donor, Figure 14 | Whole input perfect on both |
|---|---:|---:|---:|---:|---:|
| Selected wins | 6 | 36 | 29 / 36 | 31 / 36 | 0 / 6 |
| All Ignore siblings | 7 | 33 | 33 / 25 | 33 / 27 | 7 / 3 |
| Other applicable siblings | 13 | 71 | 62 / 54 | 62 / 56 | 5 / 3 |
| All | 26 | 140 | 124 / 115 | 126 / 119 | 12 / 12 |

Even giving a hypothetical router the author labels to preserve all seven Ignore siblings, switching the applicable inputs would score **90 vs 91 for QAMC-P on Detailed and 92 vs 93 on Figure 14** (107 positions). Thus preventing harm on all-Ignore siblings alone is too weak a control. Include the other applicable siblings when testing a future change to the generated action. Keep the performance anchor frozen. These outcomes do not evaluate a new deployable router.

[Read-only replay](donor_family_control.py) · [Aggregate counts](DONOR_FAMILY_CONTROL.json)
