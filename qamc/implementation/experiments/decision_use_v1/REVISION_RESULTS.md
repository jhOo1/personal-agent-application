# Updating one committee submission

The design, comparison families and decision criteria are in REVISION_NOTE.md.
There were 48 nonpilot topics, each with the same initial note and 4 possible
current records. All 192 states were evaluated. Topic bootstrap intervals
use 10,000 samples. Two primary localization tests use exact topic sign flips
and Holm adjustment. No benchmark scores were replaced.

| Policy | Review + editor calls | Exact single /96 | All four /48 | Joint /192 GLM, DS | Joint and untouched other /96 GLM, DS |
|---|---:|---:|---:|---:|---:|
| Original draft | 0 | 0 | 0 | 40, 39 | 0, 0 |
| Whole note | 0 + 192 | 86 | 35 | 180, 173 | 80, 78 |
| Both paragraphs, full record | 0 + 384 | 81 | 30 | 175, 176 | 73, 74 |
| Both paragraphs, rule | 0 + 384 | 83 | 33 | 170, 166 | 73, 73 |
| Both paragraphs, estimated roles | 192 + 384 | 83 | 33 | 170, 166 | 73, 73 |
| Review then full record | 192 + 203 | 92 | 43 | 172, 172 | 83, 83 |
| Review then scoped record | 192 + 203 | 93 | 44 | 170, 169 | 82, 82 |
| Swap issue flags | 192 + 203 | 5 | 0 | 90, 89 | 2, 2 |

Calls count logical invocations after the common draft, excluding grading
and format retries. There were 192 plans, 672 distinct writer packets and
146 batches of paragraph assessments per grader. Identical inputs within
an issue share one draw. We evaluate all targets and all states.

The plan singles out the affected part in 88 of 96 one-field updates.
The editor preserves the other paragraph in five further cases. The
scoped policy changes only the target more often than the whole editor
(7 gains, 0 losses, +7.29 pp [2.08, 13.54], adjusted p=.03125) and the
two full-record editors (12 gains, 0 losses, +12.50 pp [6.25, 19.79],
adjusted p=.00195). In these 96 updates scoped editing handles 93 and
94 targets correctly under GLM and DeepSeek and preserves all 88 and 87
previously adequate unaffected paragraphs. The whole editor handles 95
and 94 and preserves 88 and 87. This passes the specified localization
criteria. Both graders agree on 177/192 scoped Joint labels.

Localization measures where edits land. Both graders prefer whole editing
on total Joint (scoped minus whole -5.21 pp [-9.90, -1.04] under GLM,
-2.08 [-6.25, 1.56] under DeepSeek). Scoped and full inputs with review
are within one localized change. The rule and estimated role plans give
identical evidence in this construction. We attribute the localization
pattern to the revision decision. Changing the representation of the
logistical sentence has no demonstrated benefit here.

Run `python -I -B -S study/replay_notes.py` or use the anonymous replay
archive with the enclosed reader, editor, grading prompts and texts.
