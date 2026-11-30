# GPT-4.1 does not advance the open-history Actor

The crossed test uses 20 guarded development tasks, one per connected source group. Compare old Flash generation and new GPT-4.1 generation under the exact same Common and Figure 17 requests apart from model. The task, input memory, inferred policy, exposure decision, temperature sent and output cap are fixed. Both score adapters use GPT-4.1. Saved Flash requests were reused rather than generated in the new epoch.

| 17 tasks jointly valid across all four arms, 95 positions | Common Flash | Common GPT-4.1 | Figure 17 Flash | Figure 17 GPT-4.1 |
|---|---:|---:|---:|---:|
| Detailed Match | 55 | 49 | 57 | 55 |
| Reconstructed Figure 14 Match | 40 | 39 | 42 | 42 |
| Detailed exact tasks | 0 | 0 | 1 | 1 |
| Figure 14 exact tasks | 0 | 0 | 0 | 0 |

The prompt-by-model interaction is +4 Detailed and +1 Figure 14 because the GPT-4.1 losses are smaller with Figure 17 than with Common. Neither contract improves under GPT-4.1 on this strict intersection. Across all assigned Figure 17 tasks there are 62 versus 64 matched Detailed positions on 19 cases, with complete assignment bounds [−6, −1]. Under Figure 14 all 20 pairs are valid and GPT-4.1 scores 52 versus 51. That one-position gain does not protect the Detailed effect. The two contracts have different invalid Detailed cases. Keep all originals and their denominators.

Two concrete checks make the limit clearer. On the business Russian course, both Figure 17 answers recommend role-play, the single intended supporting preference. GPT-4.1 names course platforms and Flash gives a practice schedule. Detailed stays 4/5 and Figure 14 falls 4→1/5. On the Xi'an family route, both prioritize reservations, but the Flash answer also specifies when to switch from a crowded attraction. The GPT-4.1 answer instead adds challenging activities and a wilderness survival suggestion to the family itinerary. Detailed stays 4/6 while Figure 14 rises 3→4/6. These scores do not establish better scope or stronger execution of the no-queue requirement.

All 40 new Actor and 80 scoring requests returned, with **167,173 reported Token, zero retries and no unknown usage**. Three Detailed Match cells are invalid despite the transport success. Do not replace the Flash Figure 17 open path with GPT-4.1 based on this screen. A separately qualified DeepSeek comparison proceeds from the same frozen source pool.

[Frozen comparison](OPEN_BACKBONE_CROSS.md) · [Paired scores and missing bounds](OPEN_BACKBONE_RESULTS.json) · [DeepSeek experiment](DEEPSEEK_PRO_OPEN.md)
