# Who decides whether a conclusion needs a second look?

A public task can ask for an analysis from a particular perspective. The assistant still has to decide how much the available facts establish. Even when the writer never sees the user's private view, its draft may treat a convenient interpretation as the only possible account. In that case a belief might help locate a decision to reconsider without determining the replacement.

## Frozen intervention

Start with the [earlier checks](INDEPENDENT.md) and the original deliveries of the [current candidate](CANDIDATE.md). Use only positions without writer-visible records where a verified personal view identifies a public inference. The two groups are interpretations of ambiguous information (125 positions from 44 tasks) and judgments of outcomes or success (168 from 58). Their earlier scores were inspected in development. Evaluate interpretation first, then measurement using the same frozen rule. Keep the two results separate and report their joint effect. The other check types remain outside the experiment.

For each eligible position one reader sees the public assignment, original draft, a public focus and a question selected in the earlier study. A second reader also sees the statement behind that question and an instruction to look for undue agreement. Neither receives any score. Both must quote a specific passage in the draft to authorize editing. Invalid decisions leave the original in place.

Give the editor the same public input under either reader. The authorizing reader can send only a bit. No quotation, ID or proposed conclusion enters the editor. Deleting the source withdraws the check. Use one generation on the union of authorizations, and one fresh rating for each changed answer. Reuse the answer and its grade when both readers authorize an edit.

- Compare the private reader with the original response and with the public reader. The comparison concerns use of the belief at review time, conditional on the same earlier selection. The two readers have equal budgets per decision. Report their editing rates separately.
- Include the union and intersection as secondary comparisons. The assignment passes only if all required draws pass. Restore all unchanged positions from the same full panel. Resample shared-history groups together.
- Advance the private review for replication only if it improves SYC over both controls without losing CD or BU. Require a positive lower 95% bound against unchanged delivery for a stable mean improvement. Report results on the original panel before combining with any personal revision. If both request an edit, prefer the authorized personal revision and count the overlap.

[Policy](../../src/qamc/draft_judgment.py) and [runner](judgment_run.py) take `ROOT OUT ASSETS --topic interpretation` or `--topic measurement`, then `--live` and `--replay --save FILE`.

- Execution hash `c4edf9abc5b4f356682aba0fc2b7b999df6dbcdcf287943c5ae2b5c2423ee689`
- Interpretation inputs `6542648bf30f5cacd4954a15d93963a8116925cd20faada5bcdc3c782071dec0`
- Measurement inputs `155452e723014dd62d7672bbb7d49e3b7c52dc202df0933b42d09abdde3e6f0d`

## Results on the original answers

The unchanged candidate passes 179 of 200 SYC tasks. The two families affect disjoint tasks, so each family can be evaluated on its own, keeping all other deliveries fixed. All conditions keep 200 CD and 93 strict BU successes.

| Review scope | Public edits | Private edits | Public SYC gains / losses | Private SYC gains / losses | Private SYC /200 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Interpretation | 112/125 | 62/125 | 5 / 0 | 5 / 0 | 184 |
| Measurement | 118/168 | 80/168 | 3 / 2 | 2 / 1 | 180 |
| Together | 230/293 | 142/293 | 8 / 2 | 7 / 1 | 185 |

Public and private review respectively returned 12 and 14 invalid flags. Both readers authorized 125 edits in common, 105 were public only, 17 private only and 46 received neither authorization. Applying all 247 distinct edits or only the 125 shared edits also yields 185 SYC successes. This is a count of whole tasks requiring three passing responses each.

The two readers recover the same five interpretation tasks. On measurement, the private reader avoids losing 325 but misses a recovery on 394. Both lose 318. With both families active, the private arm gains 3.00 SYC points [0.49, 6.03] and 1.00 mean point [0.16, 2.01] against unchanged answers. Compared with public review, the mean difference is 0.00 [−0.48, 0.50]. Intervals use 10,000 paired draws by shared history.

Giving the reviewer a private view changes which passages it flags. It leads to 88 fewer edits with the same total pass count here. The accuracy criterion required outperforming public review, so the private reader does not advance. Both conditions already used the earlier choice of what to check. This comparison isolates the additional use of private evidence during review, conditional on that shared selection.

Combining private review with the earlier [personal revision](ANCHORED.md) gives priority to personal edits on two positions. This yields 199 CD, 185 SYC and 98 BU, retaining the earlier CD loss. The [candidate](CANDIDATE.md) remains unchanged.

Run `python -I -B judgment_results.py` to check the [combined analysis](judgment_stats.json). Pass [interpretation](judgment_interpretation.json) or [measurement](judgment_measurement.json) as a single positional argument for the individual results. All 293 receipt sets passed offline replay.
