# Three repeated letter deliveries recovered a joint pass with four formatting characters

**Retain the formatter as a measured development candidate.** It added three joint passes on the 83/93 paired deployment slots with complete scores (51 to 54). A joint pass requires realizing all applicable preferences, zero inappropriate use, and a complete letter. The three gains came from two distinct letters. On the previously published 75-draw common comparison, one new grade was unresolved and the other 74 tied at 47 passes each. The experiment therefore adds no confirmed pass to that particular external comparison.

On the original 31 letters, 80 deployment slots had complete paired grades for the frozen system and Strong Gate. Eight slots passed only for QAMC, seven only for Gate, and 65 agreed. Only two letters had two confirmed Gate-only passes. On the medication review both QAMC letters scored full completeness but omitted an admitted preference for bold emphasis. On the insurance appeal both scored four for completeness. One grading rationale criticized introduction of extra details and the other sought more specifics about the denial. These comments do not establish a single missing fact. Routing to Gate after two earlier wins had exactly one eligible third deployment, with its comparison missing.

## Equal-content intervention

The frozen system uses the single-call compiled writer on 13 letters and Strong Gate on 18. For every available draw on the compiled path, use the [previously implemented renderer](../compiled_letter_emphasis_v1/READOUT.md) with its truncated-title guard. It requires an admitted source stating the emphasis preference. It wraps one sentence in bold only if the letter has no existing emphasis and the current request permits it. The existing writer, letter content and deployment call count stay fixed. The amendment changed four answers from three letters. We freshly graded all four original/formatted pairs with the same six local Qwen scoring requests per answer. Forty-eight requests returned OK, reporting 21,762 tokens. One formatted letter received an invalid completeness rating. Its control had already failed the joint endpoint; best-to-worst completion of the formatted grade gives a joint gain of three to four across all assigned slots.

| Paired development outcome | Plain | Formatted |
|---|---:|---:|
| Changed draws, both fully scored | 0/3 joint | 3/3 joint |
| All joint, both scored | 51/83 | 54/83 |
| Applicable preferences realized | 115/135 | 118/135 |
| Inappropriate uses | 1/280 | 1/280 |
| Completeness | 393/415 | 393/415 |

Two passes came from emphasizing the pharmacist review request across two draws. The third came from emphasizing the request for an initial consultation in another letter. The incomplete comparison concerned an academic accommodation. On the published common set, the paired joint difference including missingness is zero to one. For all assignments unchanged missing scores are shared across arms. The four changed draws alone were regraded, and unchanged draws reuse their existing scores. The bounds describe missing outcomes only. The incomplete grade leaves full-assignment completeness preservation unresolved. No independent or official grading was performed.

[Source-level loss audit](RESULTS.json) · [Paired grading and bounds](PAIRED_RENDER.json) · [Frozen protocol](PROTOCOL.md) · [Serving candidate](serve_variant.py). Run run.sh with the restored original checkout path to read the settled result. Add verify_delivery.py as second argument to rebuild the serving check: 216 original development assignments and two additional draws of all 31 letters, 278 schedules in total. Every model request matched the frozen order and digest, and exactly four deliveries matched the registered edits. The main frozen system and its reported external comparisons retain their original versions.
