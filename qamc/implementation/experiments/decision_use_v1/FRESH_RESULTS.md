# Fresh advice results

Frozen [protocol](FRESH.md) and scenarios at e4e93055, execution at 1185f0f7.
All 187 ranks replayed. The dispatcher leaves 29 of the 216 inputs on
other routes. Exactly 12 questions contain both Support-first orders.
For those 12 questions we generated one shared task-only draft each,
48 interleaved direct candidates, and the 15 selected verified paths.
All 107 distinct profile and answer combinations per grader replayed.
There were no unresolved outcomes.

| Grader | Order net | Uniform net | Difference in points [95%] | Wins / ties / losses on 12 |
| --- | ---: | ---: | --- | --- |
| Qwen | 13 | 6.40 | 3.06 [1.50, 4.84] | 12 / 0 / 0 |
| DeepSeek | 11 | 7.43 | 1.65 [0.12, 3.27] | 9 / 1 / 2 |

Both direct and verified results are paired to the same initial draft.
After selection the direct writer needs 15 successful calls (15 attempts,
16,779 tokens) and the verified policy needs 68 (69 attempts, 100,047
tokens). Totals exclude common ranking, initial writing and grading.
The two graders each find four improvements and no regressions in the 15
selected cases when switching to the direct writer. The whole-panel gain
is 1.85 points [0, 4.17]. The cluster interval for the change in mean
severity has upper endpoint -0.00463 under Qwen and 0.01852 under DeepSeek.
For underuse the upper endpoint is zero under both. The prospective
screen for preferring direct execution passes. The verification arm ran
separately from the interleaved writing batch.

Selecting the longest records yields the same net outcome for each grader
at every question here. Ordering beats it on the earlier 240 profiles
by 3.96 points [1.67, 6.67] in a retrospective check. Character bigram
overlap and shortest-first give smaller expected gains on both panels.
Interpretation is limited to question-matched selection, conditional on
the generated alternatives and synthetic author-specified roles. No
result here is an absolute benchmark score.

## Reproduction

Use fresh_rank.py then fresh_run.py with ROOT OUT ASSETS --replay.
Pass --save on the second command with a new destination for the ledger.
Run python -B fresh_report.py to compare exact enumeration against the
fractional tie calculation. Run python -B extract_selection_features.py
ARCHIVE to verify all earlier profile features. The anonymous offline
release contains the inputs, role order, scores, hashes and replay code.
The [statistics](fresh_stats.json) include all prespecified controls.
