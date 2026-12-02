# RP comparator generation replay

The released replay endpoint reconstructs the project's RP-Reasoner comparator. The original experiment used its own prompts and strict three-rank output format. This comparison used the project's Qwen scoring adapters.

On all 151 exposed RPEval development tasks we rebuilt each MLE and IPE input from the task and ordered original sources. We fed their archived answers into the original rank-sum fusion, reconstructed the Actor request, and verified the archived delivered answer. Each winning policy accompanies its original source, including sources marked A. The original stable task ID seeds ties locally together with the source ID and rankings. The model receives no task ID. All 453 logical request digests and 151 delivered answers matched. The 146 formal trajectories and five inherited trajectories retain their respective protocol and stage identities. This is deterministic reconstruction with recorded model outputs. New generations and grades both total zero.

| Shared support | Candidate QAMC | Reconstructed RP |
|---|---:|---:|
| Detailed Match on 138 tasks | 603/746 | 493/746 |
| Figure 14 Match on the same tasks | 593/746 | 499/746 |
| Generation calls charged per required task-stage | 708 | 414 |
| Reported tokens on those calls | 4,075,533 | 2,781,439 |
| Distinct physical receipts | 584 | 411 |
| Tokens on distinct physical receipts | 3,950,857 | 2,761,686 |

Of 149 tasks with a score for both systems on both tracks, 138 across 32 development groups have fully traceable generation costs. The earlier formal same-root accounting covered 132. In the full 151-task replay, 423 of 453 stage assignments could be joined to an allowed physical receipt. For 21 assignments the recorded donor path was restricted and remained unopened. For nine others the donor root was outside the development roster. Their saved logical returns still establish which requests and answers the comparator used. Costs for the remaining 11 scored tasks are unknown. Costs exclude grading. Generation service fingerprints differ across methods even though both returned the same model alias.

Use `rp_generator.generate(task, sources, tie_id, complete)` with a callback returning raw text for each named stage. The public code and three prompts suffice to construct requests. To verify exact historical outputs with authorized private archives restored, run `python3 -B verify_rp_generation.py` from this report directory and compare its JSON with [the frozen result](RP_GENERATION_REPLAY.json). The replay reads only development assignments and does not contact a model. The [original narrower estimate](CANDIDATE_COST.json) remains available.
