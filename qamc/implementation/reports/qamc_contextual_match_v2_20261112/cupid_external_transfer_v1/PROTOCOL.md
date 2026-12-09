# Frozen CUPID Contrastive transfer assessment

## Question

Can the frozen integrated system implement contextual preferences in unseen English persona groups while completing the user request? The comparison concerns the native English routes, principally general advice. It cannot by itself establish transfer of the Chinese advice specialist, resolve RPEval's independent role gap, or establish how often a single draft suits multiple histories. [Prior behavior audit](../integrated_fresh_rpeval_v1/BEHAVIOR_REVIEW.md) · [External preflight](../integrated_fresh_rpeval_v1/EXTERNAL_VALIDATION_PREFLIGHT.md)

## Recruitment and generation

Use the pinned CUPID Contrastive release, one task per distinct persona, 30 tasks. Exclude the 23 documented previous persona groups and the two examples viewed during external preflight. Project the release to persona IDs and strata to form the candidate population. Exclude exact normalized-query or ordered source-dialogue duplicates with earlier examined personas. Assign the remainder in SHA-256 order salted with `QAMC-CUPID-CONTRASTIVE-20261209-v1`. Retain exclusions and all 30 assigned rows. Do not redraw after routing, generation or scoring. The source screen cannot rule out training exposure or unavailable prior access.

All methods use the same served Qwen3.8-Flash alias. The official generator receives eight sessions verbatim in the source's own serialization and the exact current request. QAMC receives the identical utterances and speaker labels in eight ordered source records, with an unchanged current request, empty facts and empty current-context fields. The strict projection excludes evaluator-only fields from each generation request. The official controls use temperature zero and an 8,192-token cap. QAMC uses its frozen stage settings including any lower writer cap. Compare cost and report the actual routing and successful writer-request structure.

| Arm | Output path |
| --- | --- |
| O-FULL | Published CUPID generation contract with full dialogue history. |
| O-EMPTY | Identical official generator, with an empty interaction log. |
| Q-DEPLOY | Exact frozen integrated serving entry, including any deterministic answer treatment. |
| Q-FULL | Where the original QAMC structured writer request is eligible, expose all eight sources in the same writer, with the already available use instructions, retaining task, plan, system and decoding. |
| Q-WITHDRAW | On the same eligible requests, withdraw source records and associated uses, retaining the same writer, plan and task. The resulting request can retain history-derived state. |

The conditional comparison requires a structured writer request with explicit source records and the known use schema. Both options use the same eligibility rule. A terminal contract that cannot accept these interventions, a missing terminal writer or an additional post-writer change to the deployed answer makes the fixed-writer contrast unavailable. These units retain their assigned positions in the overall flow and are marked ineligible in the conditional estimand. When an intervention request exactly equals deployment for that task, reuse the original writer response and retain the exact tie. Identical native judge wires within a task share one judgment. Each distinct scheduled request is attempted once.

## Grading and decision

The primary external measure uses the published CUPID generation judge input and rubric with the exact requested `gpt-4o-2024-11-20` alias at temperature zero. Parse a single 1–10 integer after the published heading and retain formatting failures. Report network, model alias and contract failures, physical request counts and provider-reported usage. The verified gateway label is a route identity and does not independently certify model weights or provider equivalence.

On the three system arms, a separate GPT-4o behavioral rubric sees the current task, applicable checklist, historical context and preferences as evaluator-only inputs. It marks actual implementation of all applicable items, any clear application of an incompatible preference from a different context, and complete task delivery. Report per-field unknowns, and count joint success when all three criteria support the answer. Each rubric returns supporting spans for applicable implementation, conflicting use or complete delivery. Their quoted spans are mechanically checked. This exercise uses model judgments with no claim of human validation.

Compute paired means and win/tie/loss for the three system arms and separately for each fixed-writer contrast. Preserve assigned-cohort finite bounds using [1, 10] for missing native scores and [0, 1] for unresolved binary outcomes. A verified shared judge request yields an exact paired zero even when its score is missing. Report percentile intervals from 10,000 resamples of paired source differences with a fixed seed. These apply to observed pairs and do not eliminate missingness or establish that the public release is representative.

A positive system result requires Q-DEPLOY's native mean to exceed each official control by at least 0.5 points on paired cases, joint behavioral success to gain at least three cases, no drop in task completion against either control, and direction preserved under missingness bounds. If intervals include zero, label the magnitude provisional. The controlled writer contrasts assess the incremental value of compiled evidence exposure on their eligible cohort. A gain against the official arms alone does not isolate an algorithm component. Do not change the algorithm or evaluation when inspecting this confirmation panel. Positive, null and negative evidence are all retained.

## Budget and isolation

One QAMC execution per source. At most eight staged QAMC calls per source, four additional writer requests per source, five native grading and three behavioral grading calls per source. Exact request reuse and ineligible comparisons lower that ceiling. Use the established research gateway and its minimum 3.2-second dispatch spacing across all requests. Use up to eight concurrent in-flight calls, with no request retries. Raw dialogues, answers, prompt receipts and release-reference files are held in a restricted directory outside the public checkout. The public report contains code, aggregate results and provenance counts. Existing RPEval, PersistBench and BenchPreS cohorts are outside this assessment.
