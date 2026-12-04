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

## Which failures can this panel localize?

Replaying [enrollment](fixed_writer_enrollment.py) regenerated 58 paired terminal requests (116 wires). The [coordinator alignment](align_action_packets.py) checked their joint digest against this replay, matched all 112 displayed answers verbatim to their sampled replies, and mapped every displayed KEEP packet entry to an original source position by ID and exact text. EMPTY had zero history entries throughout. KEEP is the frozen system's selected evidence packet, which can contain only a subset of the original history. These are fresh samples of its writer contract; this check does not verify identity with the original development-scored answer.

| Development stratum | Readable pairs | Source entries shown to the human | Entries sent in KEEP | KEEP packets omitting at least one source |
|---|---:|---:|---:|---:|
| All A | 2 | 8 | 6 | 1 |
| B only | 3 | 14 | 4 | 3 |
| Contains C | 51 | 316 | 190 | 50 |
| Total | 56 | 338 | 200 | 54 |

These source counts include all author positions in each stratum. The 126 omitted entries in contains-C tasks can include A, B and C; their count cannot estimate C recall. The panel is conditional on a nonempty KEEP packet. It supports examining specific implementation failures in contains-C cases, with limited B-only and all-A coverage and no coverage of initially closed routes. Estimate neither B recovery nor A protection from this panel alone.

After both review stages the coordinator can join each frozen source position to the privately saved visible positions for X and Y. An implementation failure requires a verified condition, exposure, and an actual violation. An omitted passage plus two bad answers leaves recoverability unknown. A same-writer intervention that supplies that passage would be needed to establish recovery. No new model requests or human judgments were used in this alignment.

### Can the existing paired scores resolve which exposed preferences benefited?

The 200 exposed entries in the 56 readable pairs include 29 author-B and 73 author-C positions. Both project scoring tracks store an overall match count per answer. For a total of m matches on n positions, a target subset of k positions must contain between max(0, m−(n−k)) and min(m,k) matches. Subtract the EMPTY upper bound from the KEEP lower bound, and vice versa, then sum within-task bounds. EMPTY is measured on the same positions nominated by KEEP. Missing totals can range from zero to n. These are identification bounds with the given counts, not confidence intervals. Do not add separate B and C bounds to approximate the tighter joint bound.

| Net Match on the 102 exposed B/C positions, KEEP minus EMPTY | Lower | Upper | Tasks with a missing total among those contributing positions |
|---|---:|---:|---:|
| Qwen Detailed | −57 | +75 | 0 |
| Qwen Figure 14 | −46 | +75 | 1 |
| GPT-4.1 Detailed | −95 | +101 | 3 |
| GPT-4.1 Figure 14 | −86 | +102 | 0 |

Even the complete Qwen Detailed counts force neither a gain nor a loss in exposed B/C on any individual task. The sign remains unidentified without individual-position measurements. Whole-answer feasibility severity is a separate outcome. Retain the original scores and use the independently specified decisions for behavioral attribution. The independent single-preference results do not have this particular ambiguity because they score one position per question.

[Runnable bound computation](exposed_position_bounds.py) takes the restored development runs, private pairs file and coordinator key in that order. [Machine-readable bounds](EXPOSED_POSITION_BOUNDS.json) include A, B and C separately. This calculation adds no model calls or human judgments.
