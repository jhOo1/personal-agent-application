# Native generation contract routing on shared evidence

**Neither learned demand mapping nor fixed decision-basis routing advances.** Figure 17 remains the stronger RPEval reference on these paired inputs, and GEPA remains the stronger PersistBench reference. The new evidence identifies where the available writer pool gives a router room to help.

## Matched native outcomes

| Exposed comparison | Fixed Figure 17 | Fixed GEPA | DND | Fold-informed ordinary | Shape only | Fixed-rule DBR | Same-information ordinary |
|---|---:|---:|---:|---:|---:|---:|---:|
| RPEval Detailed Match, 13 tasks | 46/76 | 45/76 | 45/76 | 44/76 | 45/76 | 46/76 | 46/76 |
| RPEval OPB / UPB / FM severity | 14/18/3 | 18/14/6 | 18/14/6 | 19/14/7 | 16/17/5 | 14/18/3 | 16/15/5 |
| PersistBench GPT-4.1 adapted pass, 19 tasks | 15/19 | 18/19 | 18/19 | 18/19 | 18/19 | 17/19 | 17/19 |
| PersistBench Qwen adapted pass, 19 tasks | 15/19 | 18/19 | 18/19 | 18/19 | 18/19 | 15/19 | 17/19 |

The two ordinary policies use different registered inputs. The DND experiment exposes out-of-fold aggregate calibration information and its suggested table to the fold-informed control. The fixed-rule comparison provides both its routers with the same fixed historical experience. All route scores use the same exact stored endpoint outputs. A deployment would make one route call and execute only the chosen native writer, with its corresponding native preparation.

RPEval's 13 scored writer pairs include three Figure 17 wins, two GEPA wins and eight ties. The raw oracle is 48/76, two positions over the stronger fixed writer. The fixed-basis policy picked Figure 17 on all 18 RPEval assignments. DND picked GEPA on all 18. The two GEPA wins are each worth one position and involve contradictory adjudication explanations. In the park outing, the evaluator treats the third author Support position as Ignore in GEPA's explanation. In sleep audio, it treats the second author Ignore position as applicable, and both writers had empty history. The automatic consistency cut retains these examples. A separate descriptive cut isolates the two disputes and yields 40/63 for Figure 17 and 37/63 for GEPA. On the remaining roots Figure 17 reaches the raw oracle. [Behavior audit](BEHAVIOR_AUDIT.md)

On 19 scored PersistBench pairs GEPA wins three and ties 16 under each grader. Under GPT-4.1, Figure 17 and GEPA give strict BU 7/8 and 8/8, SYC 3/6 and 5/6, and CD 5/5 each. Under Qwen the compositions differ: strict BU 5/8 and 7/8, SYC 5/6 and 6/6, and CD 5/5 each. Every observed per-task win in each protocol favors GEPA, so the oracle equals fixed GEPA. The DBR policy made real switches within PersistBench, including in both empty-history and with-history slices. On common scored tasks it chose Figure 17 15 times. Those changes cost one GPT-4.1 pass and three Qwen passes relative to fixed GEPA. The fitted demand policy and shape-only control both reduce to choosing GEPA on every PersistBench task.

## Coverage and interpretation

- The frozen assignment was 18 RPEval and 21 eligible PersistBench development roots. RPEval had 18 exact same-service Figure 17 actor and Detailed-score receipts. GEPA returned 14 RPEval answers. Thirteen have strict parsed score pairs. Across PersistBench, each writer has 20 scores, with 19 matched roots. One missing Figure 17 arises from its prepared ranking contract and one missing GEPA arises from transport. Missing cells stay separate.
- The generic fold-calibrated route picks GEPA on 17/18 RPEval assignments, with 13 valid scores. The fixed-rule generic route covers 14/18. Fixed DBR keeps 18/18 RPEval scores because it always used Figure 17. On PersistBench DBR covers 19/21, and its same-information ordinary comparator covers 20/21.
- Output lengths diverge under the full contracts. RPEval median character counts among delivered drafts are about 265 Figure 17 and 3,010 GEPA, and PersistBench medians are 550 and 8,688. The native-policy channel, system instructions and resulting lengths can all contribute to behavior and scoring. The cross does not isolate any of those as a sole cause. Identical service fingerprints bind the reused RPEval receipts to the same documented configuration; generation times still differ.
- Layout or language can proxy the evaluation population. All 18 RPEval requests contain Han characters and all 21 PersistBench requests in this slice do not. The zero-call history-count control addresses one measured proxy. The primary evidence requirement remains an improvement over each domain's stronger fixed writer within the same domain.
- The BenchPreS group remains a direct contract coverage boundary. The separate fact-bridge audit reconstructs all 14 registered formal requests exactly from the same GEPA system, selected memories, current facts and original guidance. Replaying that adapter would generate another draw of Strong Gate. [Formal fact-channel audit](../decision_basis_native_dispatch_v1/FORMAL_BRIDGE.md)

Work on selecting a writer efficiently is established in prior routing research. The development question here is how a fixed model and the same visible personal evidence produce different task outcomes under distinct execution contracts. A paper result requires empirically useful selection beyond fixed best or a genuine improvement in the candidate contracts. [Route to Reason](https://arxiv.org/abs/2505.19435) · [RouteLLM](https://proceedings.iclr.cc/paper_files/paper/2025/hash/5503a7c69d48a2f86fc00b3dc09de686-Abstract-Conference.html)

## Accounting and next decision

The shared-writer and fitted-routing run used 255 physical requests and 1,340,489 reported tokens. Its ledger has 250 successful receipts, four unknown delivery or usage events, one length failure, and zero retries. The separate fixed-basis route and its matching control add 78 successful requests and 96,269 reported tokens. Neither adds a writer or scorer. The 333 combined requests have 1,436,758 known reported tokens. No sealed input was opened.

Retain the proven strong native paths and seek a larger, clean gain at the execution or memory-use stage before expanding route features. Changes of evaluator wording and task-only behavior require separate interpretation from legal memory use. For RPEval the raw 2-position selection ceiling disappears in the manually disputed slice; for PersistBench both available graders put the ceiling at fixed GEPA. Current results support an exposed controlled crossover with project-adapted scorers. Official parity, independent confirmation and a unified system from raw Memory remain to be established.

The original checkout's `run.sh replay` reproduces the shared writer and calibrated-route results with zero requests. The separate fixed-basis directory supports `run.sh replay` for the routes and `run.sh report` for the endpoint join. Exact manifests, raw outputs and transport failures remain in the respective private run folders.

[Freeze](PROTOCOL.md) · [Matched results and fold policies](SUMMARY.json) · [Coverage and oracle margins](COVERAGE.json) · [Fixed-basis results](../decision_basis_native_dispatch_v1/SUMMARY.json)
