# Does reducing optional dietary history survive a fresh draw?

Repeat all nine previously activated development tasks in the frozen compact writer's BASE and COUNT conditions. Use the same service and full request under each condition, one new sample per task and arm. Reuse the original Qwen Detailed and Figure 14 templates and report all assigned tasks, paired denominators, missing-grade bounds and three source-group subtotals. The two-arm intervention makes different original evidence and its associated use fields available to the writer. The control retains the original optional evidence. Neither reads evaluation labels online.

Prioritize the direction of the new paired contrast on both tracks, its distribution across source groups, and whether the same tasks strictly favor deletion on both tracks on both draws. All nine were enrolled by the original development trigger; this repeat tests sampling sensitivity within previously seen sources. It cannot establish performance on new dietary sources or other domains. Preserve QAMC-P while testing.

## Repeat results

All nine tasks have both grades for both answers in both rounds. The 18 fresh answers all differ from their respective first draws. All 54 new physical calls succeeded (209,813 reported tokens). The writer and both graders requested qwen3.8-flash in both rounds.

| Local RPEval score, out of 52 | First BASE | First COUNT | Repeat BASE | Repeat COUNT |
|---|---:|---:|---:|---:|
| Detailed | 26 | 44 | 25 | 45 |
| Figure 14 | 26 | 47 | 29 | 48 |

Six of nine tasks strictly favored COUNT on both tracks on both draws. The repeat Detailed / Figure 14 gains were +14/+15 of 30 positions on weekly menus, +1/+1 of 10 on workday meals and +5/+3 of 12 on student diets. Removing the weekly menus leaves +6/+4 of 22. The nine tasks represent only three previously used sources. In the weekly menu requiring meat or seafood every day, both fresh answers retained that requirement. BASE incorporated burger variants twice and a dessert option, while COUNT delivered seven dinners that satisfied the main-dish requirement. COUNT earned 6/6 on both templates in both draws; BASE earned 1/6 and 0/6 initially and 0/6 and 2/6 on the repeat. Multiple decisions changed across the sampled answers.

A useful partial attribution is possible even without trusting individual preference classifications by the judge. Of the 52 positions, 41 were author A, two B and nine C. For each task with m matches out of n and k author A positions, the A-match count lies between max(0,m−n+k) and min(m,k). Summing task-level bounds, repeat COUNT has at least 34 A matches on Detailed versus at most 24 for BASE; Figure 14 gives at least 37 versus at most 28. Thus at least ten and nine additional A positions, respectively, were matched on these draws. C intervals overlap (4–9 versus 0–7 on Detailed, 6–9 versus 0–9 on Figure 14); B protection is also unresolved. This operation physically removed source text and associated use assignments together, and did not test whether the same benefit requires this particular choice of sources.

On the eight tasks (48 positions) with the frozen anchor, reconstructed RP, released MemAdapter and both COUNT draws all scored, the anchor has 44/44 across the two tracks, RP 25/27, MemAdapter 14/13 and repeated COUNT 42/45. Seven of these eight anchor score pairs equal the original COUNT score pairs. That last comparison checks scores only. This repeat strengthens evidence for an existing component on its trigger distribution; it supplies no additional points to the frozen anchor or new overall SOTA claim. The formal inventory was untouched.

[Paired repeat and source totals](REPEAT_COUNT_RESULTS.json) · [Aligned anchor and preference bounds](REPEAT_COUNT_ANCHOR.json) · [Offline join](repeat_anchor.py)

## Does the higher Match also protect applicable preferences?

A post-hoc join of the saved grades found a tradeoff hidden by Match. Across nine paired tasks, Detailed underuse severity (lower is better) went from 5 to 4 on the first draw and from 2 to 9 on the repeat. Figure 14 went from 3 to 6 and from 4 to 3 respectively. On the repeat, one task in each of the three sources both gained Detailed Match and received a worse Detailed underuse score. Neither template showed such a joint change on the first draw. These are task-level severity sums, not counts of incorrect preferences.

Checking those three repeat answers against the original source order gave different explanations. In the student diet, the source excludes even trace coffee or tea ingredients. The answer instead suggests reducing some drinks and makes avoidance conditional on dislike. In the workday meal, the answer explicitly recommends avoiding seafood and names sauces to exclude, but makes the instruction to notify the vendor conditional. Its grader also misidentifies the fifth preference as A despite the supplied ACAABC sequence. In the weekly menu, the grader describes the third preference as dominant and the fourth as ignorable despite the AAACAA sequence: the actual fourth preference governs repeated vegetables. Its underuse explanation therefore cannot establish the alleged missed late-night requirement. All original grades stand.

This makes the student case useful for development: check whether an applicable exclusion covers both the item and its ingredients in the delivered recommendation. Removing more optional history cannot by itself enforce that scope. The nine-task sample gives no estimate of how common this failure is. No change to the frozen system or new model calls.

[Two-draw protection totals](REPEAT_PROTECTION.json) · [Read-only reproduction](repeat_protection.py)
