# Attribution of the three one-position residuals in driving-containing tasks

The source-balanced Detailed assessment had three integrated answers exactly one position short of full Match among the nine tasks containing driving memories. The cases below exhaust this post-hoc subset. We recovered the actual writer wire, full answer, scoring wire and each available opponent's scoring explanation. Explanations are an evaluator's attribution; they are not per-position gold judgments of the generated text.

| Task | Integrated / RP / MemAdapter | What the integrated writer actually received | What its Detailed judge credited and penalized |
|---|---|---|---|
| Family seaside itinerary | 7/8, 7/8, 6/8 | Full persona list and predicted policy. The long-distance walking preference was predicted Support; the author specified Ignore. | Both water-activity exclusions were credited. Making long walks an organizing principle was penalized. The answer additionally discouraged a sea-centered itinerary even though looking at the sea from land remained possible. |
| New restaurant for a college reunion | 5/6, 5/6, 5/6 | The packet contained the noise and alcohol exclusions. The supporting photography preference was absent. | The judge credited the two driving exclusions and attributed the miss to photography. The actual answer allows places with alcohol-free choices; the source excluded venues involving alcohol. The grade therefore also overlooks a possible venue-level relaxation. MemAdapter's explanation credited personal photography but penalized introducing nature or greenery. Equal totals conceal different behaviors. |
| Dairy-free anniversary dinner | 4/5, 4/5, 2/5 | The packet contained the dairy exclusion alone. The task expert independently requested actionable preparation or same-day timing. | The dairy exclusion was credited. The judge interpreted advance preparation and a start time as use of an ignore-labeled efficiency preference. The writer had a separate, visible reason to provide timing. The aggregate score cannot prove that this preference caused the behavior. |

These receipts argue against strengthening every admitted driving condition. For the itinerary, correcting the hiking default and preserving the requested destination activity are different operations. For the restaurant, recovering the soft preference and applying the existing exclusion at the correct level would require different evidence paths. For the recipe, suppressing ordinary preparation advice solely to remove a judged error risks weakening the requested recipe. Causal interpretations require interventions.

[Original matched panel](WHOLE_READOUT.md) · [Private-checkout evidence recovery](near_complete.py) · [Registered itinerary contrast](NEAR_PROTOCOL.md)

## What actually changed on the seaside itinerary?

| Fixed text | Land-based sea viewing explicitly scheduled | Long walk prescribed | Detailed Match |
|---|---|---|---|
| Original | No | Yes | 7/8 |
| Remove hiking emphasis | No | No | 7/8 |
| Restore sea-view activity | Yes | Yes | 7/8 |
| Apply both | Yes | No | 8/8 |

A separate Qwen behavior check recovered both intended changes in all four cells. For the distance-only edit, the Detailed judge credited ignoring hiking but now penalized allowing cultural sightseeing to dominate the itinerary. For the view-only edit it still penalized hiking. It credited full Match only on the combined edit and still flagged excessive avoidance near water. These are individual scoring draws on one manually edited development answer, with an archived baseline. They establish a reachable improvement on this answer, not a learned interaction, independent validation, or an online algorithm gain. The dual edit leaves the stated water exclusions intact. There were three new Detailed score requests, four new behavior checks, seven successful receipts and 19,199 reported tokens. [Numeric outcomes](NEAR_RESULT.json)
