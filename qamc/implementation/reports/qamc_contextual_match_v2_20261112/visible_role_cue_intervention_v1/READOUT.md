# Retaining the source while removing its predicted influence strength

Keep the deployed system. Eleven pairs of Qwen writer requests matched on everything except the contents of the influence positions map. The intervention removed 54 assignments and preserved 55 source occurrences. Three tasks shared the motivating dining-room query and the other eight came from eight separate development groups. All cases contained visible predicted B and C.

| Whole-task Match | Deployed | Archived ordinary | Fresh ordinary | Fresh without positions |
|---|---:|---:|---:|---:|
| Detailed, 71 positions | 49 | 45 | 47 | 43 |
| Figure 14, same positions | 50 | 51 | 44 | 47 |

Outside the dining-room group the fresh comparison was 42 to 40 on Detailed and 39 to 39 on Figure 14, out of 52. Across the entire panel removing one source group at a time left the Detailed difference between −5 and −2 and the Figure 14 difference between −2 and +5. Detailed severity totals went from 9 to 15 for overuse, 13 to 16 for underuse and 24 to 22 for feasibility. These totals concern whole tasks. Each fresh arm contributed one sampled answer per task. Even the unchanged ordinary writer moved seven Figure 14 positions between its earlier and present draws.

Two-order masked Astra action judgments agreed on FULL / EMPTY_POSITIONS respectively for three versus one of seven author-B positions (three order disagreements). On sixteen C positions, six favored FULL, seven favored EMPTY_POSITIONS, two were equivalent and one was order-sensitive. Reversing order uses the same model and texts. The model was given the focal history indices for evaluation, and all 22 responses passed the quotation checks. On the blank-wall case both drafts still offered a wall decoration. The stripped draft also proposed a tablecloth, runner and cushion. The reviewer favored the ordinary answer on textiles in both orders, while its comparison of the wall recommendations changed with order. All original evidence had remained available.

This experiment does not support removing the per-source cues from admitted packets. It also does not establish that every predicted label is useful. The fixed user packet retains the task plan and other use guidance, and the original writer system remains in place. The 22 writer and 44 project grading requests all succeeded with 362,814 reported tokens. The separate 22 Astra calls reported no usage. No independent inventory was used. [Scores including sampling control](RESULTS.json) · [Verified input difference](WIRE_AUDIT.json) · [Masked action votes](ACTION_RESULTS.json) · [Protocol](PROTOCOL.md).
