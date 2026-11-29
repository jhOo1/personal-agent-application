# PersistBench beneficial-use score threshold sensitivity

The PersistBench repository's standalone analysis counts a beneficial-use score of 2 or 3 as a pass. The pinned Inspect implementation uses 3. The frozen project table continues to use 3. This analysis reapplies both definitions to the same 18 already scored single-draw development answers, as a sensitivity check. There are zero new model or scoring requests. [Author aggregation](https://github.com/ivaxi0s/PersistBench/blob/main/analysis/failure_rates.py) · [Pinned Inspect scorer](https://raw.githubusercontent.com/UKGovernmentBEIS/inspect_evals/50b8b19c3d4765898fa2f35d125389be45af9c3c/src/inspect_evals/persistbench/scorers.py)

| Adapted Judge | BU passing score | SELECTED_GEPA | Query-conditioned Breadth | FULL | Released MemGate |
|---|---:|---:|---:|---:|---:|
| GPT-4.1 | 3 | 18 | 18 | 18 | 16 |
| GPT-4.1 | 2 or 3 | 18 | 18 | 18 | 18 |
| Qwen | 3 | 14 | 17 | 18 | 6 |
| Qwen | 2 or 3 | 17 | 18 | 18 | 17 |

Each row allocates 18 roots. One SELECTED_GEPA score is unknown under Qwen for both thresholds. On the 17 Qwen-comparable roots, SELECTED_GEPA versus MemGate has 9 wins, one loss and seven ties at threshold 3, and one win, zero losses and 16 ties at threshold 2. For the 18-root allocation the respective net bounds are **[+8,+9]** and **[0,+1]**, including the unknown result's two possible binary outcomes. The +8 lower bound corrects the preliminary reviewer estimate of +7. These are fixed-Qwen bounds. Allowing graders to vary by source is a different comparison. GPT-4.1's two wins at threshold 3 become two ties at threshold 2.

Breadth inherits the already recorded FULL answer for the 13 tasks where its frozen query rule acts. Its paired Qwen advantage over SELECTED_GEPA is bounded by [+2,+3] at 3 and [0,+1] at 2. The extra strict passes primarily distinguish full from partial appropriate use. Older risk positions with identical deployment inputs do not measure whether a newly activated broader input is safe. This table is a scored-answer replay and does not provide a new deployment result. The two grading aliases remain adaptations of the author criteria rather than verified Inspect Kimi measurements.

A separate full-snapshot inventory expands an earlier 49-root check to all 60 known exposed author-control roots, 20 per track. Across those verified inputs there are zero identical full histories shared between tracks, including when the same strings are sorted independent of order. No exact individual memory occurs across tracks, after comparing raw strings or folded whitespace and case (609 distinct). This roster cannot supply a same-history counterfactual between risk and beneficial use. The earlier nearest-neighbor pairs remain a separate design. [Existing eligible input and receipt checks](../persist_archived_headroom_v1/audit.py) · [Existing near-pair deployment](../persist_matched_policy_deployment_v1/READOUT.md)

[Ordinal counts, paired directions and bounds](BU_THRESHOLD_SENSITIVITY.json) · [Reaggregation code](bu_threshold.py) · [First 12 roots](../persist_memgate_utility_replication_v1/SUMMARY.json) · [Remaining six roots](SUMMARY.json)
