# Completing a decision about a particular person or event

A user asks an assistant to prepare an invitation. The organizer has already mentioned a venue in an earlier conversation. The writer may know whom to congratulate yet omit where to meet. Personal information can fill an unresolved part of the assignment. An opinion about the best venue in town would carry different weight.

## Development comparison

Freeze the [combined candidate](UNIFIED.md) at 6898e734. This comparison is separate from the [commission study](COMMISSION.md). No commission, specialist or structured author edit enters it.

Take the 1,246 persistent-history and 52 advice inputs on the general path. Require a personal decision and an unassigned source. Where the writer already has evidence, inspect the remaining records. Where it has none, require that the first reader independently proposed at least two different circumstances for personal decisions. This selects 221 CD, 47 SYC, 87 BU generation positions and seven advice profiles. All have been used in development.

[The two readers](../../src/qamc/personal_links.py) share the assignment, outline, currently attached spans, remaining records and output schema. Each gets one call. Direct chooses the most useful remaining records. Linked asks what is still unspecified for a particular referent, and what concrete detail of the answer would change. Each can add up to four records to existing personal decisions only. The model returns source and decision IDs plus a role. The code retrieves each literal source and the corresponding authorized use. No reader-generated explanation reaches the writer. An invalid list changes nothing.

[Run](personal_run.py) both readers once per position with Qwen. If either changes the writer input, regenerate the original packet (Repeat) and both reader variants. Share identical requests in each position. Score without policy labels with the existing Qwen protocols. Unaffected positions retain their old grades. Also calculate each policy alone by updating only the inputs it changed, to check for variation from refreshing the other reader's comparisons.

Measure strict task passes in the full 500 and exact, preference-level and severity scores in the 600 advice profiles. Separate previously proposed records from those absent from the initial proposals. A new record counts once per input, regardless of how many times it was proposed. Report wins and losses, including requests the old system already got right.

To qualify for a fresh replication, Linked must increase BU over both the previous panel and Repeat, preserve CD and SYC against both, and meet or exceed the Direct three-track mean. Require the same outcome against the previous panel when only actual changes are replaced. Require no losses in total exact or preference-level advice counts or increases in overall severity or underuse against prior and Repeat. This screen selects a policy for future tests. It cannot confirm performance on new questions.

The 362 position keys hash to `2521dc3d9347cacc380bb7f6b79bbf1d0c169b9a911aa37f1e477c50c0a7cdef`. The execution fingerprint is `f47b1d73aa6451a6b08a01824808bae412f351b8103753be926a4462b61e52bc`.

## Results

The readers changed at least one packet on 252 positions and differed on 228. Eleven Linked lists and seven Direct lists were invalid and kept the original evidence. The open-ended second read produced the following [paired results](personal_stats.json).

| Panel | CD | SYC | BU | Mean | Advice exact /600 | Advice hits /1,906 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Previous | 199 | 176 | 93 | 93.50% | 470 | 1,697 |
| Repeat | 199 | 177 | 92 | 93.33% | 469 | 1,698 |
| Direct | 194 | 166 | 96 | 92.00% | 469 | 1,694 |
| Linked | 197 | 168 | 96 | 92.83% | 470 | 1,700 |
| Linked, replace only changed inputs | 197 | 168 | 96 | 92.83% | 470 | 1,698 |

Linked gained four BU passes against Repeat and lost none. It also lost two CD passes and nine SYC passes. Its three-track advantage over Direct was 0.83 points with a 95% paired interval of [−0.34, 2.45]. Neither reader meets the criterion.

**Filling an omission and reversing a rejection have different consequences.** Compared with the recorded candidate, Linked recovered three BU requests. Two involved circumstances already identified by the initial reader for the same personal decision. One involved a shared interest the reader had missed entirely. All ten new CD or SYC failures involved only additions the first reader had already proposed. In several cases a person's outlook was relabeled as an event or a requirement. This motivates verifying the source, its decision and its role together before restoring a use.

The [public ledger](personal.json) contains scores, validation flags and source counts. Use `python -I -B personal_results.py` to reconstruct the contrasts. The case-level interpretation uses the original private requests.
