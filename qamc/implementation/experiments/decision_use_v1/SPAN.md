# Can a simple check preserve facts while shortening a message?

Use all 234 original and edited pairs in the three-round [letter panel](LETTER.md). A personal preference for brevity licenses a change in wording. The underlying assignment still determines what the recipient has to know.

[Identify](../../src/qamc/factual_spans.py) numbers, contact addresses and probable proper names shared by the original letter and the task's supplied facts. Normalize case, apostrophes, number separators and Unicode forms. If any of these spans disappears, return the original message. Test a narrower variant that protects numbers and contact addresses only. This is a conservative diagnostic. A shared token need not be essential to the recipient, and a correct paraphrase may change the surface form.

[Recover each draft and edit](span_audit.py) and its existing grades by replay. Use all six grade fields with all 1,170 positions. No outcome is supplied to the editing rule. Consider the broad check for further study only if it restores at least the original full-completeness count, keeps all 676 Joint successes in aggregate and does not increase misuse relative to the current editor. Check each author profile and use uniform fallback at the same count within each profile and round as a reference. This is development on the same letters.

- Policy digest `9f9044098a3f06381e4ff785bddac6fa3737185ed51edbf004f0a109027a88a2`
- Counts digest `e383e9353ef14f5e642a7f65a67a5ec806d942e29f01943893e8f0c3e293de64`

## The presence of a token is a poor proxy for a recipient's need

| Delivery | Restored drafts /234 | Joint /1,170 | Full content /1,170 | Misuses /3,861 |
| --- | ---: | ---: | ---: | ---: |
| v4.1 | 234 | 631 | 962 | 33 |
| Current editor | 0 | 676 | 954 | 32 |
| Numbers and addresses | 174 | 648 | 956 | 33 |
| Also protect probable names | 205 | 637 | 960 | 33 |

The broad check restores six full-content messages at a cost of 39 Joint passes. With the same number of fallbacks per profile and round, uniform replacement yields 960.69 full messages and 637.08 Joint passes in expectation. Under both the selective and uniform procedures, many useful edits get reverted. Keep the current editor. A more targeted intervention would identify the specific fact that enables the recipient to act.

The [removed-token counts](span.json) contain no text. Reconstruct the [scores](span_stats.json) with `python -I -B span_results.py`. With private local receipts, `python -B span_audit.py LETTER_ROOT OUT --save FILE` verifies the original 234 drafts, their edits and grading fields.
