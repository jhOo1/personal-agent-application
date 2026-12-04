# Can the same answer satisfy both histories?

We examined all 15 confirmed KEEP gains from the fixed-writer comparison on 86 driving-history pairs. These 15 pairs cover 12 distinct applicable assignments and ten source groups. They are a subset selected for an observed gain. They do not estimate the prevalence of transfer across tasks.

| Fixed answer tested under both histories | Both histories fully match under both Qwen grading templates |
|---|---:|
| Actual applicable-side KEEP answer | 11/15 |
| Actual ignore-side answer, byte-identical to its Figure 17 control | 1/15 |
| Empty packet with task plan | 0/15 |

The one reverse success is included in the eleven forward successes. In four pairs neither observed answer transferred. Another answer could still satisfy both histories. In the eleven pairs a common answer exists under these rubrics, though the history-aware writer produced it. A transferable answer need not be discoverable at generation time without the applicable history. These observations concern preference-position matches under the development judges and do not establish complete real-world task fulfillment.

Exact repeated scoring requests were coalesced. All 26 new Qwen scoring requests succeeded, totaling 90,322 reported tokens. There were zero new writer calls. Reverse scores came from archived receipts bound to identical text. No formal evaluation items were accessed.

See the [protocol](GAIN_TRANSFER_PROTOCOL.md), [anonymous paired scores](GAIN_TRANSFER_RESULTS.json), [reverse provenance summary](GAIN_REVERSE.json) and [aggregation code](gain_transfer_summary.py).

## The other driving-history pairs

The 70 ties include four joint passes and 66 joint failures. One further pair was unresolved. A joint pass requires full position matches on both templates for both histories. Among the failures, 24 distinct applicable assignments in 14 source groups had an informative comparison: the ignore side passed under both arms, the applicable side failed under both, and its writer actually received a KEEP/EMPTY intervention. On these assignments Detailed credited KEEP with more/equal/fewer matching positions in 5/10/9 cases; Figure 14 did so in 11/9/4. A binary tie can conceal changes in either direction. Failure on a task containing C does not identify which preference failed. This post hoc cohort supplies counterexamples for inspecting task behavior; it cannot estimate an unconditional effect. No confirmed losing pair exists under this joint criterion. All eleven jointly failing supporting-only pairs had an unchanged applicable-side writer.

[Recompute from the public grades](pair_failure_location.py) · [All paired counts](PAIR_FAILURE_LOCATION.json)
