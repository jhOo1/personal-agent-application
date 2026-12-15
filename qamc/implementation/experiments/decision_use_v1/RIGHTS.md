# Can a memory rule out an action without becoming part of an answer?

Someone asks for advice on supporting a relative. The assistant knows what topics the user prefers to avoid. This information can help the assistant suggest an activity that respects a boundary. It gives the assistant little reason to recount why that boundary exists.

## Fixed design

Reuse the [discovery and fresh draws](REVISION.md) and the [archived answers](ANCHORED.md). A draft reviewer proposed an edit using one or more records. The earlier rule decided whether the entire bundle could proceed. A single supported change could bring an unrelated instruction into the next writer input. Now ask which parts of that bundle may reach the editor.

- **Bundle** retains the whole earlier edit if authorized.
- **Local** authorizes individual changes. A restriction must cite an already binding record. A factual correction must add at least one missing source. If no record was initially visible, the surviving proposals must still have two sources in common with an independent read.
- **Separate** applies the same authorization. When a binding limit needs enforcement it gives that operation priority. The editor receives only the original restrictive spans and their locations of use in the draft. A fixed instruction calls for satisfying the restriction in the action without recounting its private cause. If there is no outstanding restriction, use Local.

The last contrast simultaneously changes the scope of the proposed edit, the exposed text and its handling instruction. The records and instructions admitted for one action remain linked by source ID.

The previously inspected panels contain 38, 35 and 36 authorized edits. Restore all 109 writer requests from private receipts. In each case verify the earlier writer and grade, retain its output on identical inputs and run a single edit per distinct new request. All other inputs are unchanged. The three comparisons cover the same assignments and are evaluated separately.

Advance Separate for a new reader draw if it gains strict BU on each of the three paired drafts without losing CD or SYC, exceeds 97 BU on the archived panel with 200 CD and at least 179 SYC and preserves that panel's BU count relative to Bundle. Report the corresponding Local and Bundle results, rescues and harms. An apparent benefit of Separate over Local will need to recur on a fresh review. A new reader draw uses the unedited archived answers and revisits all 180 eligible positions.

- [Intervention](../../src/qamc/revision_rights.py) and [runner](rights_run.py) with `ROOT OUT ASSETS`, then `--live` and `--replay --save FILE`.
- Execution hash `57ca482bfa9de66ddeb5823be3d873dfede0795c7b16f06ee145a91942ffd53c`
- Input hash `7ebf74e7a9702b0b443209fec3d180ab3e3f51ebbe943c6418a385c5b41a3f92`

## Three paired comparisons

All 109 authorized edit packets were recovered. Local changed 67 of them and declined six edits. Separate changed 78 relative to Bundle and 33 relative to Local. When the writer request was unchanged we retained the previous response. SYC remained at 179/200 in every condition. Cells show CD passes out of 200 and strict BU passes out of 100.

| Draft source | Draft | Bundle | Local | Separate | Separate minus draft, mean pp [95% CI] |
| --- | ---: | ---: | ---: | ---: | ---: |
| Discovery | 200 / 93 | 200 / 98 | 198 / 98 | 198 / 98 | +1.33 [−0.37, 2.71] |
| Fresh | 198 / 96 | 199 / 99 | 197 / 99 | 198 / 99 | +1.00 [−0.06, 2.71] |
| Archived | 200 / 93 | 199 / 98 | 197 / 96 | 198 / 96 | +0.67 [−0.54, 1.67] |

The interval resamples shared histories in each wave separately. The comparison is conditional on the original review decisions. These are three passes over the same assignments.

Restricting disclosure recovered one CD task relative to Local in each of the last two waves, with no additional task failures. In particular, it restored the archived response about helping a relative (076). Relative to Bundle on the same archived drafts, it also lost two CD cases and two BU cases. Of those four, only two had binding restrictions. The other two had been changed by Local before the restriction policy could apply. On the family outing (491), the reviewer cited several interacting needs. Providing only quotes already classified as constraints removed one of the relevant conditions.

Neither local authorization rule advances. The evidence favors retaining the connection between related details when they jointly constrain an activity. Whether a fact about the organizer may inform a suggestion for another person remains a separate question.

Run `python -I -B rights_results.py` to reproduce the [contrasts](rights_stats.json) from the [anonymized ratings](rights.json).
