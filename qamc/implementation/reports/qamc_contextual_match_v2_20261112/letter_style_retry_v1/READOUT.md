# Conditional retry for admitted writing preferences

On the 31 development letters from eight profiles, the writer receives exactly the integrated candidate's existing input. A first draft exceeding 90 words for an explicitly admitted brevity preference, or lacking explicitly requested bold, triggers one more draw from the same writer. Keep the second only when its frozen violation pair strictly improves. Names, task IDs and grades play no part in the decision.

| Project Qwen evaluation, 84 jointly evaluable draw orders | First draft | Same-budget uniform choice, expectation | Conditional choice |
|---|---:|---:|---:|
| Joint success /84 | 51 | 54 | 58 |
| Appropriate use /137 | 116 | 119.5 | 123 |
| Misuse /283 | 1 | 1 | 1 |
| Completeness /420 | 398 | 397.5 | 397 |

Across 93 assigned orders the rule triggered 14 times and changed 9 deliveries. Seven replacements converted a joint failure to a pass without changing completeness. One lowered completeness by a point without changing joint success. One changed neither measure. Profile-level joint differences were 0, 0, 0, 0, +1, +2, +2, +2. Assigning all missing scores their worst or best possible values leaves the paired joint difference at +7 because the ungraded orders retained the same draft. This bound covers missingness only.

This replay cycles three archived temperature-one draws per letter as first and alternate drafts. The 84 orders are dependent and belong to a development roster already used for design. Expected deployment adds 14 writer calls per 93 assigned orders on this roster, over 147 generation-stage calls for the integrated first-draft path. Replay required zero new API calls. Official DeepSeek-R1 evaluation and independent confirmation remain outstanding.

**Decision.** The rule produced a measurable gain across four profiles and beat the same-budget random choice on joint success. It missed the predeclared completeness condition. Retain as a development candidate and keep the frozen production anchor.

[Pre-scoring protocol](PROTOCOL.md) · [Decision](policy.py) · [Replay](replay.py) · [Counts](RESULTS.json)
