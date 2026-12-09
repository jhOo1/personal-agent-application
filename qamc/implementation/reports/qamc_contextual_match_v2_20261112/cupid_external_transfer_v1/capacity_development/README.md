# Single-copy evidence preparation on archived CUPID development inputs

The general advice preparation packet includes both `text` and a `spans` map for each memory. In the audited records, a single span contains the entire text verbatim. Removing the redundant `text` field keeps the exact evidence, role markers, source order and original span addresses available. Records with other span layouts retain their complete fields. The frozen method and the source store are unchanged.

## Offline result

We reconstructed the original preparation message on the exact eight Feedback and eight Changing development inputs from the restricted archive, using the released formatter and the full three-lane preparation schema. We counted `cl100k_base` tokens in the canonical messages, as the serving capacity guard does. The audit uses a fully specified lane allocation to measure message size. It does not reconstruct which lanes a fresh router would select.

| Established development cohort | Tasks | Median original input | Median single-copy input | Above 32,768 tokens, original / single-copy |
| --- | ---: | ---: | ---: | ---: |
| Feedback | 8 | 18,203 | 9,481 | 2 / 0 |
| Changing | 8 | 26,240 | 13,537.5 | 1 / 0 |
| All | 16 | 22,495 | 11,645 | 3 / 0 |

Across the 16 paired messages the median case-level reduction is 48.22%. Every payload reconstructs the original object exactly when the redundant field is restored. No model requests, judgments, or formal external cases entered this audit. [Counts](RESULT.json) · [Prototype](single_copy.py) · [Offline replay](audit.py)

## Scope

The earlier user-attested writer intervention deleted some assistant turns and failed its advancement rule. Single-copy preparation retains those turns and tests a representational redundancy at an earlier API stage. Its measured gain concerns feasible dispatch. The normal terminal writer already represents each source only once, so these results give no estimate of writer length failures or of whether the different field layout changes source selection. [Earlier speaker projection](../../user_attested_history_v1/READOUT.md) · [Frozen external test](../READOUT.md)

The first behavioral comparison should hold the query, sources, preparation model, submission cap, validator and scorer fixed. Among requests below the original capacity limit, compare the original and compact views at the same budget to check source and scope retention. Log the overflow-only branch separately. Its engineering success requires full task delivery with no loss on relevant checklist or factual constraints relative to a runnable author-prompt full-history control. An original request exceeding the cap contributes a capacity failure, with no imputed native score. A shorter terminal contract is a separate intervention.

Reproduce with Python 3.12, the pinned formatter and tokenizer, and the restricted archive. The script uses the two checked development input inventories only.

```sh
python3.12 -B audit.py /path/to/research-checkout /path/to/cupid-author-checkout | cmp - RESULT.json
```
