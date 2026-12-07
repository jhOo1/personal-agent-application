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
