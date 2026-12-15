# When is it worth checking a preference?

## Locked comparison

On the [40 questions with 240 new profiles](INTENT.md), the initial reader withheld 108 profiles with optional use first. For every one of these, the archive already contains the original response and the outcome of requesting a second reading. Some second readings yield no change. This lets us compare how the agent chooses where to look without sampling new writers.

Compare a decision-specific question about what could go wrong if the writer missed a preference against the existing order rule and revisiting all eligible records. The new check receives only the request and the record. No role names, order, profile identifier, answer or annotation are in its input. A positive result requires two literal spans and a proposed decision. A malformed output keeps the original. This tests whether an additional model can locate useful reads inside the shared pool. Eligibility still comes from the initial reader.

For each screen report total reads, rewrites, original failures corrected, new failures, correct answers and severity on the full 240. Compare changes across the three equally represented reference roles and resample all 40 complete questions 10,000 times (seed 20261215). Also evaluate agreement (both screens required), union (either suffices) and the two disagreements. These combinations are exploratory. As an allocation comparison, choose exactly 20 rereads, taking uniform subsets of the positive set or filling uniformly from the rest. Use exact expectations and central 95% allocation ranges. Equal numbers of rereads do not equalize inference cost. The probe itself adds 108 calls. No new prompt selection or grading from reference roles.

Code fingerprint `f093d84133ad7cebdeac8d4bea737008f05e9082f7093616dc7d039f74d79b8a`. Input fingerprint `b0152eb16f3fd23087eea1a50f37493f85cb379e7e638d430c0035fc9fd65911`.
