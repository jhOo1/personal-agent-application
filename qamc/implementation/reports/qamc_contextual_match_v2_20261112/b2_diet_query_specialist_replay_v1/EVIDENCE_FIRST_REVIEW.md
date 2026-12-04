# Evidence-first review of fixed-writer development answers

The existing [paired review](behavior_review_packets.py) displays history and both answers at once. It cannot establish that a reader identified a condition before seeing a violation. Keep its returns separate. The new [two-stage export](evidence_first_review.py) uses the same 56 readable pairs of 58 assigned. It found 338 displayed source entries including repetitions, and 27 distinct task packets by exact query, current context and facts (8 tasks occur once, 11 twice, 6 three times, 2 four times). These counts measure coverage, not independent effects. No formal cases, scores or model calls are needed.

Give each reader only their own first-stage file. Withhold both original answers and the coordinator key. For each item record assessment as specified, no_change or unknown. For specified items record each evidenced decision as an object with source (one-based position), quote (exact passage), person (affected party), choice (specific decision), and effect (required, optional or out_of_scope). Assess the scope of the current request before inspecting either answer. For the other assessments leave decisions empty. Preserve task and sources. Return this first file before receiving stage two. Keep each reader's original return and its digest.

In stage two judge each frozen decision against each complete answer. Quote the action from the main proposal and any conflicting fallback. For required decisions record whether every offered option meets the condition. For optional decisions record the concrete benefit and who gains it. Record adverse effects, already adequate ordinary advice and unresolved cases, even when one answer is more appealing overall. Allow open-text additional observations and report them separately from the frozen decisions.

Coordinator commands (use new private output paths):

```sh
python3 evidence_first_review.py pairs.jsonl stage1.jsonl
python3 evidence_first_review.py pairs.jsonl stage2.jsonl --returned completed-stage1.jsonl
```

Only after both returns are frozen, reveal KEEP/EMPTY. Their comparison describes these fixed answers. To attribute a QAMC-P failure to admission or execution, separately match its actual writer request and final answer, check if the relevant passage was exposed, and verify the observed action. Leave attribution unknown without that linkage. KEEP can expose other relevant or harmful sources simultaneously. Match changes by themselves cannot identify the responsible passage.

The private first-stage file was generated; a synthetic in-memory all-unknown return verified the second-stage answer alignment. An untouched blank return was rejected. No human returns or effect estimates were produced by this preparation.
