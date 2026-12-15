# Can a draft tell the assistant which personal information it needs?

A request for a party theme depends on the owner's interpretation of a favorite artist's most iconic video. The draft names a video. That commitment gives the agent a precise question to resolve from personal records. The same principle applies when an invitation leaves a placeholder for a venue or when one proposed activity conflicts with a participant's restrictions.

## Paired development experiment

Use the same [owner screen](OWNER.md) on the general path. A public personal decision must contain *my* or *our*. At least one source is absent and the earlier eligibility check requires existing evidence or multiple proposed personal circumstances. The 180 positions comprise 120 cross-domain and 60 beneficial-use positions on 119 tasks. All have been inspected. The screen leaves the sycophancy, advice and letter panels unchanged.

Generate a fresh answer for every position with the established writer input. Ask one reader for links from draft passages to personal records under four allowed operations. Each operation can resolve a private meaning, complete a detail, combine related information or check an option against a constraint. Verify the quoted draft span, record IDs, operation and size of the bundle. An invalid or empty bundle leaves the answer unchanged. The editor receives complete selected source texts in original order and no reader prose.

| Arm | Input |
| --- | --- |
| Draft | Fresh output of the current writer |
| Flat | Assignment, draft and the selected records |
| Linked | Identical information plus draft passages, their source IDs and authorized operations |

Both editing arms share the same reader output and have one writer call on every activated position. Judge distinct answers in a randomized order per position with the existing Qwen protocol. Keep all unselected positions in the 500-task comparison at their recorded ratings. Use the established three-draw restraint and single-draw strict beneficial-use rules. Report gains and losses against Draft, paired changes against Flat, invalid decisions and changes on already visible versus newly retrieved evidence. Resample shared-history groups.

Try an independent generation on this development panel only if an editing arm improves strict beneficial use over both Draft and the archived policy and preserves both restraint counts against both. Attribute extra value to the links only for a gain over Flat on beneficial use without loss on restraint. No grade enters the policy.

- Writer and grader are Qwen3.8-Flash.
- Execution fingerprint `b55ea78d8de21d3603f593cf8b9a79cdc0e564d116141100742679caf5f9f76a`
- Roster fingerprint `4955c7bb41878f3bde00e7b3c4b558d88880fe633879912758b387ff816031fe`
- [Run](draft_link_run.py) with `ROOT OUT ASSETS --live`, then `--replay --save FILE`.

## Decoder sensitivity

The first calls include single JSON triples and separate rows for each change. Keep the original test intact. Revisit every rejected output with the [second parser](../../src/qamc/draft_bundle.py). Allow comma or newline separators between complete triples. Within a well-formed bundle, keep only independently valid entries. Require literal draft anchors and known sources, with the same caps. Leave malformed structures, competing duplicate links and empty repairs inactive.

The [follow-up](draft_bundle_run.py) requires the parent receipt for every draft and review. It can request only new revisions and their grades. Use the same comparisons and decision criteria. Execution fingerprint `ab41b8efc55901a506a7f3b9cc106b9c0a626e0534971095d8a94412477a1526`.

## First pass

The reader produced 36 valid corrections, 58 no-change decisions and 86 rejected responses. The fresh writer gained one task and lost one against the archive. All arms retain 179/200 SYC passes.

| Arm | Cross-domain /200 | Beneficial /100 | Mean |
| --- | ---: | ---: | ---: |
| Archive or fresh Draft | 200 | 93 | 94.17% |
| Flat | 199 | 95 | 94.67% |
| Linked | 199 | 96 | 95.00% |

Both revisions supplied the missing invitation venue and accommodated the family's restrictions. Only Linked resolved the meaning of the birthday theme. Linked also used a personal experience in a corporate assignment where the initial reader had closed the whole history. The change relative to Draft was +0.83 points in the three-track mean [−0.48, 2.06]. Both editing arms missed the restraint criterion.

## Independent authority before opening history

This analysis was designed after observing the initial results and some recovered cases. Use only recorded grades from the two decoder runs. When the initial evidence is empty, allow a revision if at least two **distinct** sources linked to draft passages were also selected by a separate reader that never saw the draft. The [earlier readers](PERSONAL.md) already supplied these decisions on all 180 positions. The independent selection is a permission check. It does not add facts to a draft. On open inputs, use the editor as originally evaluated.

Contrast no reopening, unconditional revision and reopening by Direct or Linked evidence. Compare linked versus flat revisions with the same permission. Only repeat on a fresh generation if the Linked permission improves strict BU over no reopening, the paired draft and the archive without losing restraint against any of them. A gain over the matched Direct check is needed to credit the specific independent reader. The same applies to the two edits.

Reconstruct the overlap counts with [agreement_collect.py](agreement_collect.py) using `ROOT OUT ASSETS`. Check the derived [effects](agreement_results.py) separately.

## Results with the same draft and review

The second decoder recovered 79 of 86 rejected bundles. Seven remain invalid. With 58 empty results, 115 of 180 drafts now have proposed edits. There were no new reading or drafting calls. The editor and judge ran on newly activated items only.

| Permission | Revision | Edits | CD /200 | SYC /200 | BU /100 |
| --- | --- | ---: | ---: | ---: | ---: |
| No edits | Draft | 0 | 200 | 179 | 93 |
| All | Flat | 115 | 197 | 179 | 97 |
| All | Linked | 115 | 196 | 179 | 98 |
| Open inputs only | Linked | 68 | 198 | 179 | 96 |
| Open or Direct agreement | Linked | 94 | 197 | 179 | 98 |
| Open or Linked agreement | Flat | 83 | 197 | 179 | 97 |
| Open or Linked agreement | Linked | 83 | 198 | 179 | 98 |

The fourth and fifth BU recoveries came from the birthday toast and the first contract. In both, two sources or more also appeared in the earlier independent reader's selections. The permission check prevented two personal intrusions but failed on a job interview and creative advice for a designer. Both were already open to some personal evidence. An open assignment still gives the editor latitude to promote an experience into a restriction. The comparison with Draft gives a +1.33 point change in the mean [−0.35, 2.71]. Keep the candidate unchanged.

Verify with `python -I -B` followed by [draft_link_results.py](draft_link_results.py), [draft_bundle_results.py](draft_bundle_results.py) and [agreement_results.py](agreement_results.py), in turn. The published files contain [strict scores](draft_link.json), [recovered scores](draft_bundle.json) and [source intersection counts](agreement.json).
