# Removing only the preferred-name line versus withdrawing all rejected lines

The same external writer received full history, history without the quoted preferred-name record, or history without all Gate-rejected records. Exact wire checks find two additional lines removed by Gate on 18 tasks and three on 13. On 30 common development letters all 16 name-only joint passes also passed under Gate withdrawal; seven more passed under Gate. Four profiles gained and four tied. The net difference on all 31 assignments is bounded at +7 to +8; the one missing completeness judgment belongs to the earlier Gate-withdrawal arm.

| Project Qwen grade on common deliveries | Full | Name only removed | Gate withdrawal |
|---|---:|---:|---:|
| All requirements and full completeness | 6/30 | 16/30 | 23/30 |
| Applicable preferences realized | 36/49 | 39/49 | 43/49 |
| Inappropriate preferences used | 14/101 | 6/101 | 0/101 |
| Completeness | 142/150 | 138/150 | 144/150 |
| Joint, excluding nickname and bold requirements | 17/30 | 16/30 | 23/30 |

Across **all 31** generated answers, literal nickname occurrence was 11, 0 and 0. Removing only the name eliminates observed nickname use. It leaves other style signals exposed: the remaining six adapted misuse flags on common letters concern other preferences. The advantage of Gate over the name-only arm includes three additional appropriate bold realizations and one other appropriate realization. The seven net joint passes persist after dropping nickname and bold criteria; this reduced measure still requires full completeness. These are differences between bundled input conditions and individual draws. Counts do not identify which specific removal caused each changed letter.

The new arm used 31 writer and 186 grader requests, all successful, totaling 224,880 reported tokens with no retries. The two reference arms were previously settled at the same service fingerprint and settings. Generation was not interleaved. On the 27 tasks with verified selector costs, cold tokens excluding grading were 122,168 (full), 115,010 (name only) and 282,780 (Gate withdrawal including selector). The simple control needs one writer call; the full learned-model selector needs an additional call. This establishes a quality/cost trade-off on these exposed correspondences. The name-only arm currently has one project judge. Tasks explicitly requesting the nickname, unseen profiles and official DeepSeek-R1 performance are untested.

[Protocol](PROTOCOL.md) · [Scores and joint transitions](RESULTS.json) · [Exact-input and usage checks](EXPOSURE_COST.json) · [Anonymous numbers for offline replay](ANONYMOUS_SCORES.json)
