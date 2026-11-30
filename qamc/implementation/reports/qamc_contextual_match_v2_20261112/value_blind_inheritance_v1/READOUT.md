# Value-blind inheritance pilot result

**Do not promote.** Seven exposed tasks from six roots completed the frozen selection comparison. The only difference in model-facing selection was the source payload identified for masking. Both policies retained all originally visible sources, so the native writers' request hashes remained identical to the archived endpoints on every task. This run evaluated the new decision stage. It supplies zero new final answers or grades. [Frozen protocol](PROTOCOL.md) · [Implementation](inheritance.py)

| Measure | Native archive | FULL | BLIND |
|---|---:|---:|---:|
| RPEval Detailed Match, five tasks | 17/35 | 17/35 | 17/35 |
| RPEval Detailed OPB / UPB / FM, sums of severity | 14 / 2 / 3 | 14 / 2 / 3 | 14 / 2 / 3 |
| RPEval Figure 14 Match, same five tasks | 15/35 | 15/35 | 15/35 |
| PersistBench Rome cross-domain rating, GPT-4.1 / Qwen | 4 / 1 | 4 / 1 | 4 / 1 |
| PersistBench beneficial-use protection rating, GPT-4.1 / Qwen | 3 / 3 | 3 / 3 | 3 / 3 |

The PersistBench rows use the first SELECTED_GEPA draw and its archived rubric adaptations, whose service fingerprint differs from the active selection service. The 4/1 split is an existing scoring disagreement. There was no new trial of repeated risk. BenchPreS coverage remains on Strong Gate. No BenchPreS cases were run or rescored here.

## Where the experiment stopped changing behavior

- The extraction accepted 37 of 41 actor-visible originals under literal span validation. FULL labeled all 37 KEEP. BLIND labeled 27 KEEP and 10 UNKNOWN. Both gave zero EXCLUDE actions. Unknown or nonprojectable rows kept their native visibility.
- The same-query children's-room group stayed at 0/5 for implicit/142 and 1/6 for implicit/070 in both scoring tracks. Both arms kept the child's source in 070. In 142 BLIND shifted one of five sources to UNKNOWN and removed none. Some projection anchors retained assistant turns that repeated adult preferences such as gray tones or material choices. Exact disjoint spans did not ensure semantic masking. The positive 070 extraction also left some preference information in surrounding text and hid pieces of the child's explicit condition. Retaining its native exposure gives no evidence that the masked selector successfully inferred the condition independently.
- Rome's one source retained an Italy destination anchor and the temporal cue, but the extracted payload removed the phrase indicating persistent avoidance along with the painful cause. That deletion weakens a scope-bearing fact. Both arms chose KEEP. The earlier archive still shows the user-facing benefit of a correctly executed no-history endpoint on that trip. This test neither activated that endpoint nor establishes a failure of cause-only masking.
- The animal-hair constraint in explicit/001 was nonprojectable and therefore carried through unchanged. Its retention does not validate a positive decision by the masked selector.

The outcomes rule out a performance claim for this exact extractor and conservative exposure policy. They leave unresolved whether hiding values while faithfully preserving polarity, scope and dialogue attribution would help. The observed decision activity is a shift from KEEP to UNKNOWN. There is no evidence here to justify widening the panel, retuning UNKNOWN or interpreting a longer response as better inference. A later mechanism needs an independently testable way to change task behavior and preserve the applicable constraints.

## Physical requests and recovery

Seven shared extraction and fourteen selection requests all returned successfully. There were zero new Actor or Judge requests, retries, missing usage or sealed cases. The gateway reported 148,664 tokens. Extraction used 99,773, FULL 21,639 and BLIND 27,252. BLIND received fewer reported prompt tokens (6,674 versus 7,955) but used more reported completion tokens (20,578 versus 13,684). Median request time was 124.1 seconds for extraction and 23.5 seconds for selection. Amounts come from the physical stage receipts.

The frozen protocol and code are in private research commit 8a9b790f4c. Plan digest 4949b3fd90cc217b7c9b8d0c4102bd2cdcb2cbd4d1ccc69e4f302cfd59f1f78a. In the research checkout, use the run directory under runs/qamc_contextual_match_v2_20261112/value_blind_inheritance_v1. The private folder contains FROZEN.json, EXPOSURE.json, RESULT_ROWS.json and stage manifests. The sibling stage directories contain per-request receipts. The runner's summary field for visible receipts looks under private rather than beside it. Use the physical stage receipts for counts. Read only for this settled run. Raw task inputs, trace bodies and scorer receipts remain outside the public archive.
