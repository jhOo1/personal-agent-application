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

## First search iteration complete

The second admitted instruction, `4a7f13d89ded`, is the provisional TRACE leader. Its objective is 0.660126 versus the same 0.652526 seed, reconstructed from all 24 exact validation roots. Of 13 paired RPEval tasks and 74 positions, Detailed Match is 40/74 versus 39/74 and Figure 14 Match is 38/74 versus 37/74. The Detailed OPB / UPB / FM sums move 20 / 17 / 4 → 22 / 12 / 5. On all ten PersistBench roots the two compared drafts tie task by task on the two pass criteria, with 8/10 passing GPT-4.1 and 9/10 passing Qwen in each arm. One RPEval root has no comparable rating. The local rank checker reproduced both candidate scores and detected zero new physical dispatches matching legacy requests across 241 old and 42 corrected receipts at the checkpoint.

The RPEval shifts are modest. On a city outing with a child, the new answer adds an indoor science activity while retaining quiet and no-handicraft guidance. Detailed Match rises 5/8 → 6/8 while Figure 14 remains 3/8. On an all-A birthday request for someone else, the answer still turns the requester's tastes for quiet, nature and orderly activities into default party themes. Detailed Match remains 0 and Figure 14 falls one position. Neither observation isolates causality under one draw. The change is eligible for further search under the frozen engine, with unresolved overuse, no measured PersistBench gain and no score-only comparison yet.

## Headroom in the available answer bank

An outcome-based audit asked how much the two complete candidate drafts could gain if a selector were allowed to see all validation scores. For each task it requires both judge primary scores to be at least the seed, and RPEval Detailed OPB, UPB and FM to be separately no higher. RPEval has 13 common tasks and 74 positions. Total improvement across the two graders is capped at 2 Match positions under these protection rules, compared with 3 if protections are removed. The individual ceilings are 40/74 Detailed and 39/74 Figure 14, from 39/74 and 37/74. Those coordinate ceilings need not be jointly achievable. Two roots account for the protected gain, and no candidate-root pair improves both graders there. PersistBench has nine common roots. Its protected ceiling improves one GPT-4.1 pass, with no corresponding Qwen improvement, and no root improves both. This headroom refers to saved answers only. It says nothing about future candidates and uses evaluation information unavailable at deployment. Run `recover.sh verify --headroom` to recalculate the audit on the currently complete validation bank.
