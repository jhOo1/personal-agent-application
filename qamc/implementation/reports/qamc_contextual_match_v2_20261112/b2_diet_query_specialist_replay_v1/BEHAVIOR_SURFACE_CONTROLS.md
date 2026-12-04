# Are stable reader preferences recoverable from response length or copied text?

We applied three descriptive rules to all 56 readable assignments. The first favors the longer trimmed answer by Unicode character count. The second favors the larger fraction of distinct answer four-character sequences present in any source, excluding sequences in the current request or facts from the evidence. Sequences stay within contiguous letters or numbers after Unicode NFKC normalization and case folding. The third also excludes sequences present in any other exposed history with identical current task fields. Ties remain ties. Inputs include entire dialogue records; these measures capture literal overlap and do not resolve speakers, synonyms or paraphrases.

| On the 45 order-stable KEEP preferences | Rule favors KEEP | Rule favors EMPTY | Tie | Unavailable |
|---|---:|---:|---:|---:|
| Longer answer | 18 | 27 | 0 | 0 |
| Higher source-overlap density | 28 | 5 | 12 | 0 |
| Higher source-overlap density unique to this history | 25 | 4 | 15 | 1 |

Both stable EMPTY preferences selected the longer answer. On the 47 stable directional judgments, always predicting KEEP would match 45 by construction; overall prediction accuracy on this subset is a poor test of mechanism. On three tasks from three source groups both length and ordinary overlap favored EMPTY while both readings favored KEEP. In the holiday family-trip example, the reader preferred a plan that skipped the busy panda-base visit and included hands-on activities. That plan was shorter and had lower literal overlap density. Actual crowding and user satisfaction were not measured.

The exact length rule is inconsistent with many of the readings. Greater literal overlap often agrees with the reader but cannot account for every decision. The controls were computed after observing the behavioral verdicts, with no fitting or new evaluator calls. More general preferences for semantic agreement, apparent personalization, or particular answer styles remain possible. [Anonymous per-item directions and cross-tabs](BEHAVIOR_SURFACE_CONTROLS.json) · [Local recomputation](behavior_surface_controls.py)
