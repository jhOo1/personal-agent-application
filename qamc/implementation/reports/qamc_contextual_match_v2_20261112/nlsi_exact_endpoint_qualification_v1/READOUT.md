# Exact-action benchmark qualification on public NLSI validation

NLSI provides standing instructions as a fixed profile with a current dialogue, and evaluates whether the correct tool arguments were selected. This is a possible auxiliary check on using memory to change actual decisions when language-model judging is disputed. It measures fulfillment of standing instructions in designed API tasks. It has limited coverage of implicit personal taste, disclosures to other people and third-party prose. The three current benchmark results and frozen allocations remain the main research scope. No NLSI model was called, and the NLSI test split was not accessed. [NLSI paper](https://aclanthology.org/2024.findings-naacl.255/) · [Author code](https://github.com/nikitacs16/nlsi/tree/82a2b01c3c64ca6e20bba8bc50206b475c14b000) · [Public development data](https://huggingface.co/datasets/nikitam/nlsi)

The exact public validation file has 251 tasks across 211 dialogue IDs. The validation split contains one reference call for 160 tasks, two for 74 and three for 17. There are both applicable and inapplicable instructions in 206 validation profiles, and every gold selection is contained in its candidate profile. These counts come from validation only.

TAPS is a published tuning-free external method with public code and an OpenAI path for its uncertainty detector. Its default interpretation input uses gold applicable instructions. A complete-profile setting requires an end-to-end selector comparison or a separate oracle-interpretation table. Its least-confidence detector requires token log probabilities on the generated response, which the current benchmark gateway has not been verified to return. [TAPS paper](https://aclanthology.org/2025.emnlp-main.1200/) · [Pinned implementation](https://github.com/grill-lab/taps/tree/c38ecf54fd25b6f92a7bd1295538fd49b6a2fc96)

## What the deterministic scoring code actually measures

The unmodified author functions were isolated from plotting and model dependencies and run on the public validation file. These are scorer smoke results with known inputs, not predictions or system performance.

| Replay | Author NLSI exact with call-count check | Author TAPS slot-set exact | TAPS slot F1 |
|---|---:|---:|---:|
| Exact reference strings as predictions | 236/251 | 247/251 | 99.74% |
| Remove the final gold call | — | 0/251 | 27.19% |
| No calls | — | 0/251 | 0.00% |

The 15 original-scoring discrepancies all involve an unmatched gold event-category slot when the gold answer itself is supplied. The TAPS scorer's four misses involve the literal value `any`: the reference slots retain it, while the prediction normalizer removes it. Counting empties or modifying the normalization after seeing method predictions would change the protocol. Report both published variants with their limitations if a trial is run. A separate exact normalized-call check can expose membership errors without either asymmetry, with no claim of equivalence to the released scores.

TAPS validates the central technical idea that tagging and realization can be separable when there is an actual output grammar. Its published improvement is in the setting of selected standing instructions. It does not supply evidence that QAMC should add another free-text tag pipeline. The next scope decision is whether verifiable action correctness is a substantial enough new capability to add a bounded development comparison against prompt-only full profile, original NLSI baseline, and a protocol-matched TAPS implementation. Keep oracle context, same-model comparisons and released-model comparisons distinct.

The [exact replay](inspect_validation.py) and [aggregate](QUALIFICATION.json) store commit IDs, data digests and code digests. To reproduce, clone the pinned data, NLSI and TAPS repositories, extract TAPS's `data/locations.json` and pass those three repository paths and that file to `inspect_validation.py`. The script always reads only the pinned validation blob.
