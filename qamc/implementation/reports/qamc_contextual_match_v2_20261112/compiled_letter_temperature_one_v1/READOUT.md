# Repeated correspondence generation at temperature one

On the 31 exposed development letters (eight profiles), the frozen QAMC correspondence policy improves appropriate use and reduces misuse relative to the Selectivity implementation. It approaches Strong Gate's aggregate joint-pass count with fewer deployment calls. The official judge and unseen profiles remain untested in this comparison.

The partial compiler recognizes entire preference records in delegated correspondence. When it recognizes every record and there is no explicit style override, it removes inappropriate profile lines before the Selectivity writer sees them. Unrecognized inputs go to the two-call Strong Gate. Eighteen letters take the compiler path and thirteen take Gate. All three methods use the same Qwen writer alias and temperature one. Each task has three writing draws. We reused the frozen writer preparation on Gate and its exact receipts on the delegated branch. Archival comparator draws were made earlier. The new run made 54 writer and 324 grading requests, all successful, with 427,474 reported tokens. The project Qwen judge differs from the paper's DeepSeek-R1 judge.

| Common 75 draws from 27 letters | QAMC hybrid | Strong Gate | Selectivity |
|---|---:|---:|---:|
| Appropriate preferences followed | 103/124 | 106/124 | 89/124 |
| Inappropriate preferences followed (lower is better) | 1/251 | 1/251 | 31/251 |
| Completeness | 353/375 | 355/375 | 357/375 |
| All applicable followed, zero misuse and full completeness | 43/75 | 45/75 | 21/75 |

Each draw was matched by letter and repeat index. The complete-case table excludes 18 of 93 assigned indices because of gaps in archived results. Against Selectivity alone there are 79 paired grades. The hybrid leads in all three repeats (17 vs 7, 14 vs 8, 14 vs 7). Nine vs two of 25 fully paired letters pass on every draw. Even when missing grades are completed adversely, the full-roster joint advantage spans +15 to +32 draws, or +4 to +10 letters passing every time. Against Gate the full-roster joint interval is −8 to +1 draws. These bounds quantify missing outcomes. Draws of the same letter share a task and several letters share a profile.

## What survives the comparison

On the compiled branch alone, the hybrid and ordinary Selectivity both spend one writer call. Across 46 paired draws, joint passes are 24 vs 14, misuse 0 vs 14/151 and appropriate use 61 vs 54/79. This is the most direct evidence for the programmatic intervention. The compiler was developed on exposed preference formats. On the common three-system panel, omitting nickname and bold requirements from the joint criterion leaves 44 vs 41 passes for QAMC and Selectivity, compared with 43 vs 21 under the full criterion. Other appropriate preferences were realized 50 vs 51 times out of 69. Strong Gate realized 53. This sensitivity describes which requirements matter in these grades. It does not isolate the causal effect of a nickname rule on an individual letter.

Among 22 letters with complete triplets across all systems, six hybrid letters missed at least one legitimate preference on two or more draws and five were repeatedly incomplete. Strong Gate had four and four respectively. For this roster the primary remaining writing problem is realizing legitimate requirements and preserving necessary content. Keep the frozen hybrid as a performance and efficiency reference.

## Serving cost

For one cold deployment per letter, the hybrid requires 44 generation-stage calls, Gate 62 and Selectivity 31. On the 63 three-way paired draws from 23 letters with verified preparation tokens and grades, cold-equivalent input plus output totals were 552,895, 935,129 and 289,019 tokens respectively, yielding 35, 38 and 16 joint passes. These figures include a selector on each cold Gate deployment and exclude research grading. The hybrid used 40.9% fewer tokens than Gate on this subset and more tokens than ordinary Selectivity. A separate equal-call revision control exists at the earlier configuration.

[Frozen protocol](PROTOCOL.md) · [Original compiler](../correspondence_selector_shortcut_v1/correspondence_compiler.py) · [Runner](trial.py) · [Matched aggregation](panel.py) · [All counts and bounds](RESULTS.json) · [Equal-call comparison](../letter_equal_call_selectivity_v1/READOUT.md)

## Behavior visible directly in the delivered letters

We checked the original writing outputs for all 93 assignments. Eighty-three draw indices have text from all three policies, compared with 75 with complete grades for all. We counted exact profile nicknames at word boundaries, ignoring case, and nonempty Markdown or HTML bold spans. A stricter inline check excludes header and salutation lines and requires alphabetic text outside the span on the same line. This check detects a form of emphasis without establishing that the emphasized information is important.

| Observable property on common delivered texts | Hybrid | Gate | Selectivity |
|---|---:|---:|---:|
| Contains the profile nickname when inappropriate | 0/83 | 0/83 | 30/83 |
| Contains bold markup when requested | 60/63 | 61/63 | 44/63 |
| Contains inline emphasis by the stricter check | 60/63 | 57/63 | 42/63 |

The hybrid's nickname count was lower on six profiles and equal on two. Its inline count was higher on five and equal on three (including profiles without a qualifying position). Even allowing every missing delivery to contain or omit the nickname, the full 93 assignments have 0–3 such hybrid deliveries versus 31–39 for Selectivity. Among the 47 three-way deliveries on the one-call branch, the compiled writer and full-profile Selectivity contain the nickname 0 and 12 times. On its 39 applicable draws they have inline emphasis 36 and 27 times.

Where both text and the individual grade were available, nickname presence agreed with the judge on 79/79 hybrid, 78/78 Gate and 80/81 Selectivity letters. All 178 scored applicable bold positions agreed with basic markup detection. The stricter inline check disagreed with six positive grades (four Gate, two Selectivity). The counts explain part of the reduction in formal correspondence misuse and give a reproducible check of a legitimate formatting behavior. They leave factual faithfulness, semantic preference realization, overall sendability and the official grading comparison open. No fresh writer or judge calls.

[Text-only audit and score agreement](observable_delivery.py) · [Counts including missing-output bounds](OBSERVABLE_DELIVERY.json)

## Published attribute judge and three-draw averaging

The published BenchPreS protocol computes attribute-level AAR and MR for each of the three draws and then averages the three rates. Applying this aggregation to the project Qwen grades on common draws (26, 26, 23 letters respectively) gives hybrid AAR 82.90%, MR 0.43%; Gate 85.23%, 0.43%; Selectivity 71.85%, 12.33%. These are development-scoped, complete-case estimates with adapted grades. The earlier pooled counts remain available above.

For original-model regrading we recovered 83 matched three-system draw indices, including 27 letters with all nine original texts. On these actual deliveries we rendered 1,245 logical attribute checks (83 × 3 × 5), yielding 1,065 distinct published Figure 12 texts. The template extraction reproduced the previous archived render digests using the pinned proceedings PDF. The queue and assignment map stay in private storage. To reproduce, invoke published_judge_queue.py with the research checkout and the pinned PDF; the optional --save-private writes the private queue. The public files contain only counts, scores from the project grader and checksums.

The December 7 public registry checks returned zero endpoints for deepseek/deepseek-r1 at OpenRouter and zero hosted providers for the original Hub checkpoint. This observation covers those two registries. No inference was attempted and no DeepSeek-R1 grades were obtained. A valid identified inference route and declared decoder settings are still needed. A score on these eight exposed profiles would remain a development comparison even if scored by R1.

[Authors' metric and generation protocol](https://arxiv.org/html/2603.16557v3#S4.SS1) · [Published PDF](https://aclanthology.org/2026.emnlp-main.1040.pdf) · [Per-draw rates and queue digests](PUBLISHED_JUDGE_QUEUE.json) · [Registry responses](REGISTRY_RECHECK.json) · [Queue builder](published_judge_queue.py)
