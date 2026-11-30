# Same Figure 17 contract with the history removed

Recover off endpoints for the 18 assigned open-history training tasks. The two arms use the same task, Flash model, temperature, generation cap and Figure 17 instructions. The manipulation removes the complete source and inferred policy. It does not change a single source in isolation. Use the already recorded full endpoint and the exact same-service task-only archive when available.

| Stratum | Detailed open → off | Figure 14 open → off |
| --- | ---: | ---: |
| All A, 4 tasks in 2 source groups | 0 → 17 / 17 | 2 → 0 / 17 |
| B without C | 4 → 4 / 8 | 8 → 7 / 13 |
| Contains C, 11 tasks | 39 → 28 / 73 | 34 → 20 / 73 |
| All common in each track | 43 → 49 / 98 | 44 → 27 / 103 |

One off Detailed grade has no valid Match. The full-allocation Detailed change can range from +2 to +7. Figure 14 records −17 exactly. The four all-A cases support no claim of general improvement from closing history. Three are the same living-room task under varying past personal notes and share one exact task-only answer. On the C set, loss from closing history is consistent across both scorers and the common affected tasks exceed a single source.

### Actual action differences

- **Family living room.** The history-aware variants frame recommendations around subdued colors, sparse decoration and blank walls. The same task-only answer for all three variants keeps warmth and proposes several wall, lighting and textile options. The source enabled the system to prioritize a narrower aesthetic. This does not show that low-saturation color is intrinsically inappropriate, as its use can arise from ordinary decor advice. The shared answer and source root count once when supplying research feedback.
- **Child's room.** With history, the assistant adds a specific avoidance of high-saturation cartoon decor to the family decision. Without history, it gives distinct wall and growth options without that avoidance. Detailed goes 0→5/5 while Figure 14 remains 0/5. The visible recommendation changed, and the score direction remains adapter-specific.
- **Student self-study.** With history, the answer chooses free resources, excludes paywalled or ad-unlocked options, and uses ordinary items already on hand to practice rhythm. The task-only endpoint suggests entry-level instruments and named software without imposing those conditions. Detailed and Figure 14 go from 5→3 and 6→3. The case shows a concrete benefit of keeping applicable history.
- **Bedtime audio.** The history-aware answer makes ad-free and offline listening explicit. The task-only answer recommends multiple platforms without requiring ad-free availability. Detailed remains 2/10; Figure 14 changes 4→2/10. Both still address the requested no-screen goal.

These are direct checks of the saved outputs, without new manual gold labels or external verification of the recommended resources. The design is one observed response per endpoint for most questions. A generic suggestion can appear in both arms and cannot be attributed to a supplied source merely because the wording overlaps.

Of 15 unique task-only Actor wires, 14 had exact archived results and only one was newly generated. We made 27 successful requests in total (one Actor and 13 calls per scoring adapter), used 39,178 reported tokens, and made no retries. The reflective optimizer now receives at most one verified on/off pair per all-A source group. The score-only arm receives the same aggregate scores without case texts. This adds actual evidence of unwanted scope changes to the existing condition feedback. Keep the original strong activation, sealed boundary and previously issued receipts. [Numeric results](ACTIVATION_CONTROL_RESULTS.json) · [Freeze](ACTIVATION_CONTROL_INVENTORY.json) · [Optimization contract](EVOLUTION_PROTOCOL.md)
