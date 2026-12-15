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
