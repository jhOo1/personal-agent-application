# Explicit role assignments in the matched RPEval rationales

The archive contains 278 project Qwen grading receipts for QAMC, reconstructed RP, MemAdapter and Des2Gen over two templates. The same 35 exposed groups were assigned to each arm, with one unavailable Des2Gen answer. We checked explicit repetitions of the expected role sequence and statements that directly assign a numbered preference to an intended role. The check compares them with the author role map in the frozen task frame. It does not interpret a statement about what the answer did as a claim about what the benchmark intended.

| Grading template | Stored grades | Detected explicit role assignments | Grades containing a conflict |
|---|---:|---:|---:|
| Detailed | 139 | 93 | 1 |
| Reconstructed Figure 14 | 139 | 13 | 1 |

In Figure 14, a bedroom-furnishing rationale treats three supporting preferences as Ignore on QAMC's answer. In Detailed, a MemAdapter rationale includes a Drive position in its explicit list of preferences meant to be ignored. These instances concern the role map stated by the automatic explanation. They do not by themselves identify whether the stored total was calculated using that map.

As a post hoc sensitivity check, drop each affected source group for every arm on its corresponding template. On the four-arm intersection QAMC, Des2Gen, RP and MemAdapter have Detailed totals of 146, 108, 89 and 64 of 163 after exclusion. Figure 14 gives 148, 109, 90 and 67 of 165. The retained ordering is unchanged. The screening rules are selective, particularly for the English rationale template. The counts neither estimate all misattribution nor clear unflagged judgments. No grade was rewritten.

The parser checks exact archived judging frames around their answer slots, fingerprints and service references. It uses the score reasons only for offline appraisal and publishes aggregate counts, without reasons or task keys. No models were called. Run `python3.12 label_check.py /path/to/qamc-contrastive` on the restored development archive. [Aggregate results](RESULT.json)
