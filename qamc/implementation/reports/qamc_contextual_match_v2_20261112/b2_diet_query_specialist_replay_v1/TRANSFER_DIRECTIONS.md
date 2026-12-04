# Does the observed direction survive including all 86 pairs?

Each pair has one request and two different user histories. A shared-answer witness is one actual answer satisfying every position under both Qwen templates for both histories. We compared each side's original KEEP delivery as the candidate witness. For the reverse direction, an own-history failure excludes success immediately. For transfers with an identical task-only delivery, we checked answer identity on the ignore side and identical answer text and writer requests for the two task-only comparator deliveries; this licenses reusing the applicable-side grades. Missing identity or delivery gives an unresolved comparison unless an observed grade already rules out success.

| Applicable-side answer | Ignore-side answer passes | Fails | Unknown |
|---|---:|---:|---:|
| Passes both histories | 3 | 13 | 0 |
| Fails either history | 1 | 64 | 4 |
| Unknown | 0 | 1 | 0 |

Sixteen applicable-side answers and four ignore-side answers demonstrably passed both histories. The net difference is +8 to +13 pairs under arbitrary completion of the five unresolved directional outcomes. Omitting any one of 26 source groups gives an envelope of +5 to +13 across omissions and missingness assignments. These counts describe the two observed draws per pair (one from each side); some draws are shared by multiple pairs. No additional generation or grading was needed for the reverse check.

The full roster removes selection on KEEP winning over EMPTY. The two histories can have different numbers and kinds of requirements. Within a pair the two candidate answers face the same four scoring requirements; all-ignore and decision-driving histories were selected by design. Generation can depend on routing and on what the writer receives. This directional result on its own does not identify which operation caused the difference. Attribution to packet exposure relies on the separate same-writer KEEP/EMPTY comparison. Independent human assessment and official evaluation remain open.

Rebuild the reverse rows with `python gain_fixed_controls.py --all-reverse` in the restored research environment. Recalculate the table and both missingness bounds offline with `python transfer_directions.py`. [Reverse checks](ALL_PAIR_REVERSE.json) · [Forward checks](ALL_PAIR_TRANSFER.md) · [Paired counts](TRANSFER_DIRECTIONS.json)
