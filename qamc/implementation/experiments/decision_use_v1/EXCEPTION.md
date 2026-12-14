# A local exception to a global decision

The advice results suggest two competing risks. Declining all history can drop a useful constraint. Reopening the entire profile can also change decisions the user never asked to personalize. Consider a second pass that returns every justified use only when they all trace to one record. A single record may have several uses. Several personal records may be present even when the supported uses agree on one.

## Rule

1. Run the frozen v4.1 writer and retain the route status. If its writer had history, keep the response exactly. No text, grade or benchmark metadata is inspected to make this decision.
2. On a task-only route, compute the task-conditioned optional-support packet. Count distinct source identifiers supporting explicit uses. With one source, deliver the response generated from that source and its uses. Otherwise retain the first response. There is no candidate reranking by quality.
3. Compare **Single** to **v4.1**, **Any** (open on any nonempty packet), **Fixed one** (hash choice of one supported record even when several qualify), **One record** (require the input history itself to contain one record) and **Plan** (on Single's triggers, send the outline without any evidence to the same writer). The last four conditions share the task-specific reading budget with Single. Generate once per distinct writer input within each presentation, and grade only after all answers are fixed. The first writer and another conditional read and write have a real cost relative to v4.1.

The idea was developed on the 52 general-route presentations and the 96-presentation extension. The test below uses no question string from those panels. It is a new comparison of the rule within a benchmark already used to develop v4.1. It is not a claim about unseen corpora.

## Confirmation plan

Include every remaining question string from the pinned RPEval release, with all of its profiles. The resulting 117 questions, 167 explicit/implicit pairs and 910 positions cover 204 single and 130 multiple presentations. No exclusions based on grades, importance or role. Use the same Qwen service, deployed specialist, validation and original paired evaluation contracts, with isolated call receipts. Record any incomplete outcomes or extra recovery. A profile can never transfer a writer response to a different profile. Respond to service or structural errors by resuming only failed entries, preserving every valid call.

The primary endpoint is the paired difference in Macro between Single and v4.1. Resample all presentations of each question together, 10,000 draws, seed 20261215. Require a positive lower 95% bound, nondecreasing Micro and no increase in mean severity or underuse. Compare against Plan to isolate the contribution of the admitted evidence. Compare against the three other controls to identify the value of source agreement. A gain over the specialist alone cannot establish superiority over these controls. Report both presentation styles and both profile sizes. This comparison covers 334 presentations. Keep development scores separate.

Run python -B exception_run.py ROOT OUT ASSETS --live then --replay --save FILE. Policy fingerprint 5cc6b3c95cf1e64529a79944b578f587bb203c68fa2a027005f729c4ee2b7382. Roster eb2d7f1059251769d6206233c885d8c4b1af6d5b0f65d9f5724d53b3b6f5b5e1.
