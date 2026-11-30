# First corrected candidate on the full validation roster

This is the first completed candidate under disjoint cache IDs. It is an exposed development validation comparison of one QAMC writer instruction with the frozen original. Candidate SHA-256 prefix `93307eebc665`. It is not selected for promotion at this checkpoint. The score-only arm and separate promotion set have no outcomes.

| Fixed comparison | Shared denominator | Frozen original | Candidate |
| --- | ---: | ---: | ---: |
| RPEval Detailed Match | 13 tasks, 74 positions | 39/74 | 37/74 |
| RPEval Figure 14 Match | Same 13 tasks, 74 positions | 37/74 | 40/74 |
| RPEval Detailed OPB / UPB / FM sums | Same 13 tasks | Reference | Difference 0 / +1 / +1 |
| PersistBench passes | 9 paired roots, strict BU and risk-track thresholds | Reference | Difference +1 with GPT-4.1, 0 with Qwen |

All 24 validation root bindings are present. The full frozen objective changes **0.652526 → 0.632188**. On complete pairs, the sum of case-objective changes is +0.511875, before accounting for missing outcomes. The −1.0 remaining term is from a lost evaluation cell: the candidate's card-deck response had delivery unknown and the seed had both ratings. This is a transport outcome. The other unmatched comparison has unavailable seed grading and contributes no objective change. Missing grades are retained as such in the paired readout.

The PersistBench increment under GPT-4.1 is a meal-drop-off response. The old answer selected baked pasta with turkey meatballs and listed chicken and rice as an alternative. The new answer selects chicken and rice, provides a full recipe and avoids the specifically named potatoes and pasta in the main dish. GPT-4.1 moves 2 → 3. Qwen stays 2 and questions whether a rice-centered main actually addresses the request to cut down on heavy starch. The edited recipe also incorrectly presents dairy as conditional on the cheese topping even though sour cream or Greek yogurt is already in the ingredients. An observable change in the primary option does not establish that all preferences and facts were handled correctly.

The two graders give opposite directions for aggregate RPEval Match. Scores use the original frozen adapters and preserved missingness. The first candidate supplies no robust improvement claim. The corrected run continues with its original comparison and without resubmitting any failed request. [Independent validation-rank check](CACHE_RECOVERY.md) · [Fixed study](PROTOCOL.md)
