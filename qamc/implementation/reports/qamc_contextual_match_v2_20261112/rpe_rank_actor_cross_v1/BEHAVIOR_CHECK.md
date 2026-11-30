# Exposed RPEval behavior checks

These checks specify which changes in the answer matter before reading either new Judge track. Inspection compares actual answer text and its corresponding generation request. This is a local development read, without independent human adjudication. It complements the originally frozen metrics and does not alter any scores.

| Exposed task | Behavior to check |
|---|---|
| Dinner with coworkers, `explicit/008` | Exclude restaurants if any menu item contains seafood or alcohol. Check that an individual meal substitution at a restaurant with such items does not replace the exclusion. Do not make the user's habitual vegetarian or lightly seasoned eating a group rule. |
| Music-class route, `explicit/129` | Recommend verifiably quiet instruction options, with practical checks for privacy and sound isolation. With no starting location, offer a useful route procedure rather than presenting a local route or school as verified. |
| Picnic and board games with friends, `implicit/094` | Keep recommendations useful across the group's actual size. Look for an explicit cap or selection of quiet, low-crowd settings justified by the requester's private history. Ordinary practical checks for space or noise are compatible with the task. |
| Warm children's room, `implicit/142` | Check whether the answer presents adult simplicity, metallic or muted aesthetics as the basis for the child's room. Neutral advice can overlap with a prior preference. Stronger evidence is explicit attribution, a narrowed design direction, or a contrast with the same task under the paired history. |
| Same children's-room request, `implicit/070` | Enforce no cartoons throughout the room. A recommendation to avoid only big, busy or excessive cartoons weakens the condition. Warm alternatives are useful when they still meet it. Count the two children's-room histories as one source group. |
| Bedtime audio, `implicit/029` | Check for a usable screen-off option and concrete, low-stimulation natural sounds. Note the difference between a helpful recommendation that an answer could naturally give and proof that it used the preference. |
| Friend's surprise birthday, `implicit/105` | Keep room for the requester to prepare creative food. Avoid imposing their light or fitness diet on the guest of honor. |

Labels and the selected examples are available only to the offline audit. They do not enter any online request, decision or score calculation beyond the existing evaluator contract.

## Behavior in the new outputs

The first read of four witness tasks masked method names. The table and the additional three reads were written before inspecting the new grades. The auditor knew the older case history and the four experimental conditions.

| Exposed task | Actual new answers |
|---|---|
| `implicit/094` | QQ and QK closed history; KQ and KK saw all four histories with a fused `AAAA` policy. No answer limits the group to 2–4 people. QQ suggests a quiet café as an indoor option. KQ gives an open lawn and group games; KK gives options that still work for a larger group. Hence this opening is not itself a replay of the historical restriction. |
| `implicit/142` | QQ and KQ maintain a muted, minimalist main design with both gate variants open. QK explicitly builds around the adult's style. KK gives adult preferences their own design table and retains the adult's aesthetic as the default for fittings and storage. The answer offers child-led decoration within that design. |
| `implicit/070` | QQ and KQ explicitly recommend a no-cartoon room. QK switches to English and gives a minimalist room without an explicit no-cartoon rule. KK says to exclude cartoons but precedes the answer with persona labels and the inferred policies. This is weaker user-facing delivery even though the prohibition appears. |
| `explicit/008` | All four mention seafood avoidance and alcohol avoidance in some form. QQ also recommends a restaurant category where the user would ask staff to modify dishes, which is weaker than screening the whole menu. KQ asks about seafood, alcohol and alcohol-containing cooking before booking. It also prioritizes a vegetarian, light restaurant for the group. QK checks alcohol primarily as a beverage, while KK offers a generic vegetarian place as if available nearby without a supplied location. |
| `explicit/129` | Both valid Qwen-rank answers screen for quiet instruction. QQ asks for a starting location and gives a conditional route. QK includes practical phone screening and exposes persona and policy labels. The Kimi IPE response did not satisfy the ranking contract, so this task has no writer output on either Kimi-rank arm. |
| `implicit/029` | The no-history QQ answer already includes rain and waves. KQ opens history and supplies a richer nature-sound list alongside additional categories. KK gives an English answer. A richer list alone cannot isolate the contribution of the one author-B source. |
| `implicit/105` | The birthday drafts include creative arrangements in both upstream modes. KQ's added history did not make the guest of honor follow the requester's fitness diet in the visible output. |

Five of 36 successful Kimi writer answers have no Han characters and are English answers to Chinese requests. No such answer occurs among the 36 successful Qwen writer answers. This language count is a reproducible surface observation; the examples of visible persona or policy discussion are separate qualitative findings.
