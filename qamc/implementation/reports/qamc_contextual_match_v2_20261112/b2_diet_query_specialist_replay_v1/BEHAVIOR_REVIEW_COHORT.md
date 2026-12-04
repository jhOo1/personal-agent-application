# What can the fixed-writer comparison establish about concrete task behavior?

The original 58 intervened RPEval assignments cover 25 development source groups. A local coordinator reconstructed all 116 assigned writer receipts, bound each successful answer to its original request hash, and retained two missing KEEP outcomes in the allocation. Independent reviewers can read the 56 complete pairs. Sampling does not depend on prior gains or scores. Randomized item and arm order are keyed separately; only the coordinator holds the decoding key. The reviewer receives the current task, fixed source text, and complete X/Y answers without method names, old grades, or author preference labels. Writing style may still suggest a method.

The reviewer should identify concrete changes to the recommendation and support each judgment with text from both answers and the input. Mixed effects and insufficient evidence are separate outcomes. Do not recode the two missing items as ties. Report source-group coverage, agreement when there are multiple readers, and the relation of action judgments to paired rubric performance. Model and human judgments must be reported separately. No independent human verdicts have been obtained in this preparation step.

[Private packet builder](behavior_review_packets.py). Run on the restored development archives with a new private destination. The first packet and its decoding key remain in the local private research tree; only the builder and coverage summary are public.

### Independent evidence-first review

The coordinator prepared a local first-round packet covering all 56 readable assignments. Its whitelist contains only the masked item number, current task and fixed sources. All fields were compared against the original masked packet. Two allocated tasks still lack a complete answer pair. No reviewer judgments have been collected.

A first reader records evidence before seeing any proposed answer. The coordinator retains the submitted evidence sheet and its digest before providing the frozen sheet and corresponding masked X/Y deliveries to a different reader. The second reader records the concrete action in each answer, an exact supporting or conflicting passage, and X better, Y better, equivalent, mixed or insufficient evidence. Retain disagreements and incomplete records. Compare these independent judgments with Detailed and Figure 14 only after verdicts are returned. The comparison evaluates supported recommendations on paper; actual user outcomes remain unobserved.

Run [the first-round builder](prepare_evidence_review.py) with the private reviewer pairs.jsonl and a fresh private output directory. Keep input packets, evidence sheets, judgments and decoding keys local unless a separate sharing arrangement is approved.

The coordinator can now run `python3 freeze_evidence_review.py inputs.jsonl first_reader.jsonl pairs.jsonl NEW_PRIVATE_DIRECTORY`. Each submitted line contains item, deliverable, conditions and unsupported (a list of proposed inferences with no sufficient evidence). A condition has from, quote, scope and strength. For from use query, current_context, fact/0 or source/0 (zero-based); for strength use required, optional or unresolved. An empty conditions list is valid. The tool validates exact quotes in their named passages before loading any answers, snapshots the submission bytes with a SHA-256 digest, records every missing item and exports only matched items to second_reader.jsonl. The coordinator keeps the snapshot and manifest. The second reader receives the masked export and the action-review instructions above. Quote checks cannot determine whether an interpretation is justified or establish reviewer independence.

### Which no-history answer does a reviewer see?

The masked EMPTY delivery comes from the same writer as KEEP and retains the task plan. The standalone query-only Figure 17 writer uses a different contract. Its answers are absent from this review packet. We checked whether substituting that comparator changes the development result using the archived grades. On 55 of 58 assigned tasks, all three arms have both template scores. For these same 332 positions:

| Outcome | KEEP | EMPTY, same writer | Standalone query-only |
|---|---:|---:|---:|
| Detailed matched positions | 250 | 245 | 236 |
| Figure 14 matched positions | 265 | 239 | 244 |
| Entire task passes both templates | 17 | 5 | 6 |
| Entire task passes both, C-bearing subset (50 tasks) | 14 | 1 | 2 |

On joint task passes, KEEP wins 13 and loses 1 against EMPTY; it wins 13 and loses 2 against standalone query-only. The counts need not refer to the same tasks. Fifty assignments contain C, three have only B, and two have all A on this intersection. All three writers passed all three B-only tasks. This subset is concentrated on decisions where history was admitted. These counts do not estimate how often a deployed assistant should use history. Independent reviewers of the existing packet can judge the effect of evidence under a fixed writer. Claims about specific regressions against standalone query-only require inspecting that writer's own answers.

To reproduce, filter [the corrected development rows](QWEN_WRITER_CORRECTION.json) on `intervened` and complete two-template scores in `KEEP`, `EMPTY`, and lowercase `empty` (standalone query-only). Sum matches by template; count a joint task pass only when each template matches all positions. Three assigned tasks fall outside this common grade intersection. The original human-review allocation and its two delivery failures are unchanged.

### Local collection

Open [the offline review form](masked_review.html) in a browser and select the reviewer packet. The form exports partial progress and restores it only for a byte-identical packet. Each completed outcome needs a rationale; every outcome except insufficient evidence also needs a verbatim excerpt from each answer. Export before closing. A coordinator can validate a returned file with [the decoder](score_masked_review.py), using its paired packet and private mapping. Only the reviewer folder goes to an authorized reader. Reports should state the actual number of independent readers. A prepared packet or a synthetic interface check contributes zero human verdicts.
