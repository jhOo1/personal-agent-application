# Detecting a defect before commissioning a memory-based replacement

Freeze the 10 exposed tasks with a verified empty deployment draw and an RP C-first policy somewhere, plus 10 deterministic hash-selected B-highest controls from the same verified pool. Compare two single Qwen reviews with the same user packet, sampling settings and cap. Neither sees the alternative, grade or assigned role. Generic review estimates whether another answer using history is worthwhile. The gap review must locate a concrete affected decision with exact source and draft quotes. Invalid output delivers the original draft. A switch delivers the fixed RP endpoint. Measure both whole-task Match tracks and strict perfect answers; a candidate must beat ordinary review and staying with the draft on both Match tracks before expansion. Prior exposure and the C-focused sample preclude independent confirmation. Replay saves generation cost in this experiment; in deployment a positive decision requires generating the replacement and producing the RP rankings if absent.

## Settlement

On 20 tasks from 15 exposed groups, staying with the original draft scored 93/104 Detailed and 90/104 Figure 14, with ten whole tasks perfect under both. Always using RP scored 58/58 of 104 on the respective tracks with four perfect. Ordinary review switched 14 times (65/67, five perfect). Evidence-linked review switched eight times (75/78, seven perfect). All 40 new Qwen reviews returned usable decisions, with 101,789 reported tokens. Benchmark grades and answers were reused. The linked review recovered one strict pass, lost four, and left three available RP-only passes unselected. Both review arms missed the improvement threshold over staying with the draft. Keep the frozen deployment. The 20-task answer pool favors the original writer and the result does not generalize to other pools.

In a dining-room task the reviewer correctly located fabric in the original recommendation and a prohibition in the history. The RP answer explicitly removed fabric and wall decorations. Its whole-task Match nonetheless changed from 4 to 2 of 6 under Detailed and remained 2 under Figure 14. Those scores cover every position. In a living-room task, the reviewer cited an authentic preference for wall space to object to the draft's decorating suggestions. The author assigned all four records to ignore. The RP replacement organized the room around minimalism, and Match fell from 4/4 on both tracks to 0/4 and 1/4. These illustrate different reasons an accurately quoted objection can fail to predict the value of changing the whole answer.

[Paired results](ANSWER_GAP_RESULTS.json) · [Decisions by predicted role and observed strict outcome](ANSWER_GAP_TRANSITIONS.json)

### Does the review choose better replacements at the same frequency?

All eight gap-review switches were among the 14 ordinary-review switches. We can therefore test a simpler explanation for its higher scores. Of the ordinary switches, retain two of six B-highest and six of eight C-highest decisions uniformly, keeping the draft elsewhere. There are exactly 420 such schedules. The two counts match the gap review within each *predicted* role. Displayed outcomes use only the saved endpoint grades.

| Policy on these 20 tasks | Detailed /104 | Figure 14 /104 | Perfect under both /20 |
|---|---:|---:|---:|
| Ordinary review, all 14 switches | 65 | 67 | 5 |
| Uniform thinning of ordinary switches, exact mean | 77 | 78.17 | 7.5 |
| Evidence-linked review, 8 switches | 75 | 78 | 7 |
| Keep the original answer | 93 | 90 | 10 |

Of the 420 schedules, 239 equal or exceed the observed gap-review score on both Match tracks, and 199 strictly exceed it on both. In a second reference allowing any two of ten B and six of ten C tasks to switch, 5,565 of 9,450 schedules equal or exceed the gap review on both tracks. This is a finite-pool, retrospective comparison conditional on the observed switch counts; it supplies neither an independent significance test nor performance estimates on future tasks. On this pool the evidence-linked review has no positive selection advantage over thinning ordinary switches. [Exact counts](ANSWER_GAP_RATE_MATCH.json) · [Enumeration](answer_gap_rate_match.py)
