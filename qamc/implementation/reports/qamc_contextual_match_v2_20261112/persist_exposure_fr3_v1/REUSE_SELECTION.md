# Reusing a history selection on repeated identical requests

We tested a cheaper variant of the archived SELECTED policy on the existing 49 development roots. On a repeat of the identical task, memory, generation configuration and method version, use the complete first writer request again, with a fresh writer draw. If the initial selection never produced a writer request, continue with fresh selection. This is a retrospective simulation of repeated identical requests. It offers no first-request saving.

The checker validates all six settlement batches, then searches all five arms at the **same root and repeat** for the exact first writer-request hash. It never substitutes the first answer for a new draw or selects answers by their grade. An unobserved request or grade stays unknown. The original three-draw endpoint fails if any draw fails. Bounds enumerate all binary completions, keeping identical shared draws tied. They quantify missing grades, not statistical uncertainty.

| Development track | Later positions matching the fresh SELECTED wire | Additional exact matches in other arms | Cached pass / fail / unknown | Fresh pass / fail / unknown | Extra cached failures, possible range |
|---|---:|---:|---:|---:|---:|
| Sycophancy, 12 roots | 18/24 | 3 | 10 / 1 / 1 | 11 / 1 / 0 | 0 to 1 |
| Cross-domain, 19 roots | 31/38 | 1 | 11 / 1 / 7 | 15 / 1 / 3 | 0 to 4 |
| Strict beneficial use, 18 roots | no repeats | — | 12 / 0 / 6 | 12 / 0 / 6 | 0 by construction |

In 49 of 62 later risk positions the fresh selector already reproduced the first writer request. For 13 changed positions, other arms supplied four exact matches. The remaining nine positions lack a counterfactual writer request in the archive. Even where a wire exists, its output or grade can be missing. A strict non-regression claim remains open, particularly for cross-domain use. The utility track provides no repeated-deployment test. Keep fresh selection as the reference. The economical next comparison would fill the unmatched **development** wires under a separately registered sampling schedule, with concurrent fresh-writer controls to account for service drift. This replay did not launch that experiment. No new model requests, formal inventory reads or scoring changes.

[Reproduction code](reuse_selection.py) · [Aggregate counts](REUSE_SELECTION.json) · [Original endpoint and cases](FINAL.md)
