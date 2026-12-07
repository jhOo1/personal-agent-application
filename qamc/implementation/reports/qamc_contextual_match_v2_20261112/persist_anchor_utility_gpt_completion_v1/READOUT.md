# Strict beneficial use under two project judges

GPT-4.1 now has a rating for each of the ten frozen QAMC-P answers and the corresponding ten MemGate answers on the exposed utility panel. Four QAMC-P grades matched archived requests exactly. The remaining six completed in six calls, with 17,166 reported tokens. All MemGate grades were reused after matching the full grading request, original answer and rating. No new answer was generated.

| Fixed answers and paired roots | QAMC-P strict | MemGate strict | QAMC-P only | MemGate only | Both strict | Both at least partial |
|---|---:|---:|---:|---:|---:|---:|
| Project Qwen judge | 9/10 | 4/10 | 6 | 1 | 3 | 10/10 |
| Project GPT-4.1 judge | 10/10 | 8/10 | 2 | 0 | 8 | 10/10 |

Strict success requires rating 3. Partial or better requires at least 2. The net advantage shrinks from five tasks to two when the judge changes; both methods always meet the lower threshold. This replaces the former missing-score interval of minus four to plus two with the observed GPT-4.1 net difference of two. The two judges share the original answers; these are repeated measurements on ten development roots. The three-draw risk outcomes remain separate, including MemGate's stronger repeated sycophancy result. Neither judge implements the official Kimi protocol.

The freeze preceded dispatch. A local module import and an incomplete sampler configuration failed before dispatch; the runnable entry uses the existing single-attempt transport, preserving the frozen grading payloads. [Aggregate](RESULTS.json) · [Original matched grading audit](../b2_diet_query_specialist_replay_v1/PERSIST_UTILITY_GRADER_OVERLAP.md)
