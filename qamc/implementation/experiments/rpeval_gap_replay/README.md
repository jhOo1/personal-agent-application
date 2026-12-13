# RPEval Qwen split replication

The original panel has incomplete outcomes without a full mapping to request IDs. Replicate an affected method and split from scratch. Keep the original matched experiments, including the controls, separate. No GPT-4.1 calls or BenchPreS regeneration.

## MemAdapter

Use all 150 implicit multiple-preference records from the pinned RPEval release, in zero-based release order. Reuse the project's pinned MemAdapter bridge, original three-stage prompts, task representation, and Figure 14 evaluator. Use qwen3.8-flash-next at temperature zero for writing and grading. Give Stage1, Stage2, Stage3 and the grader ceilings of 24576, 16384, 24576 and 16384 tokens respectively. Bound truncation recovery at 32768. Reuse an identical request within this new run only. Retry only transport failures, truncations and invalid output structures. Never reroll a valid decision. Retain the first valid fields. Only an absent overall Judge field may request the existing format clarification.

The first eight rows form a coverage check. If six or more produce valid joint Micro and Macro, continue through row 149. Include all eight in the result. Verify all bindings by offline replay. Count correct positions and entirely correct requests over the full split (803 positions, 150 requests) and report grade coverage. Do not impute unresolved scores or assign them to an anonymous historical row. Any recomputed full allocation must replace the whole corresponding split, without mixing paired analyses across draws.

The public release and upstream assets follow the layout in ../bench_completion/README.md. Keep the receipt directory outside Git. Run python -B run.py ROOT RECEIPTS --live for the initial collection, omitting --live for local replay.

## Completed run

All 150 assignments returned all eight grades. The rerun scored 599/803 preferences (74.60%) and 68/150 whole answers (45.33%). The other three original splits contributed 610/1,103 and 239/450. Substituting the complete rerun for the affected split gives 1,209/1,906 (63.43%) and 307/600 (51.17%). These are separate estimates from Table 1. Both the generations and judgments are fresh, so their individual contributions to the change are unknown.

Use `python -B export.py ROOT RECEIPTS memadapter_split.json` to replay all 150 entries offline and rebuild the counts in Appendix A. The export contains no answers, prompts or credentials. The private journal contains 645 requests, including three recovered 503 responses, four repeated induction calls after invalid structures and 38 requests to clarify the holistic grade.
