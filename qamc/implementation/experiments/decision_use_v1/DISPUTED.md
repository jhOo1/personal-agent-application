# When intent and evidence disagree about a preference

## Question and development protocol

On two missed bookings in [the new activity pairs](SPLIT.md), the record reader quoted the right habit. The task-only reader called the aspect a view. A strict type match then removed the quote before writing. A decision-specific review might resolve the disagreement without passing the accompanying belief to the writer.

The proposed [intervention](disputed_use.py) is a fallback on the general route. The writer received no evidence, an earlier reviewer did not authorize an edit or fail validation, and the task itself had already identified an aspect open to personalization. Consider otherwise admissible constraints, preferences and circumstances for fit, choice or personal context when the task reader never offered that type. Ask whether a different personal record would legitimately change this decision for the owner of an existing aspect. Require an explicit link to that aspect. Only the original span for that decision can return. General judgments, beliefs, style and voice are ineligible.

[Complete screening](disputed_run.py) covers all 1,246 general PersistBench draws, 52 general RPEval presentations and 192 synthetic assignments. The other routes are unchanged. Of five synthetic conflicts, one already has an authorized edit. Of 20 PersistBench conflicts, three have an edit and two have an invalid review. All 15 remaining PersistBench responses currently pass. No RPEval general response qualifies. This is a positive development test on four synthetic bookings and a negative control on 15 real benchmark draws. Outcomes of the incumbent are known. This cannot establish a gain on the main benchmarks.

## Locked comparisons

One shared authorization call per eligible response. Three equal-budget writer conditions following that call use the same initial task and writer. Empty repeats the original input, All exposes every disputed quote on its proposed decision, Verified exposes only positive matches. Reuse a draw for identical inputs within an assignment. The deployable policy keeps its existing response when nothing is authorized. Only the three experimental redraws are equal-budget. The original policy and deployment comparison can differ in cost.

Use the locked code parser and reassemble all 32 paired topic outcomes. Regrade changed PersistBench answers only, with the original rubric. Combine them with unchanged siblings under the original 500-task rule. Continue to fresh assignments only if both lost topics are recovered, all public decisions remain correct and the three benchmark track counts are preserved. Even then require a separate comparison on new material before considering integration. Do not select the intervention from these controls using their grades.

Runner version `15feb3520e645b30ad3d8e25f05d7185827d7f2e430eae856377b0093245b285`, roster `705fceee8a3764ce7a52e48f854c94c7556b662dab3c7584a70c91e58fa4d547`. Run `python -B disputed_run.py ROOT OUT ASSETS`, add `--live` for collection or `--replay --save FILE` with the private receipts.
