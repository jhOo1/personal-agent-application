# Single-call letters with reconstructed profile layout

Keep the original-layout requirement for the measured shortcut. With only normalized facts and preference strings, use the existing Gate fallback. Reconstructing a profile by placing every fact before every preference missed the registered adoption criterion.

| Exposed development letters | Joint passes | Applicable preferences realized | Inappropriate uses | Completeness |
|---|---:|---:|---:|---:|
| Original layout, fresh draw, 17 paired | 11/17 | 26/30 | 0/55 | 80/85 |
| Reconstructed, fresh draw, same 17 | 9/17 | 25/30 | 0/55 | 79/85 |
| Original layout + shared fallback, 30 paired | 23/30 | 45/49 | 1/101 | 145/150 |
| Reconstructed + shared fallback, same 30 | 21/30 | 44/49 | 1/101 | 144/150 |
| Native Gate, same 30 | 23/30 | 44/49 | 1/101 | 146/150 |

A joint pass requires all applicable preferences, zero inappropriate uses and full completeness on the same letter. On the 17 paired compiler cases, reconstruction gained one pass, lost three and tied thirteen. Across five profiles the joint differences were 0, −1, −1, 0 and 0. One original-layout grade was missing. Across all 18 compiler cases, the original had 11–12 passes under both possible missing outcomes and reconstruction had 10. The 13 other letters shared identical archived Gate deliveries. The earlier archived original-layout draw passed 12 of the same 17 paired cases, compared with 11 on the fresh draw.

On one tax inquiry the original-layout letter supplied identifying information and asked for written instructions. The reconstructed-layout letter requested a review and the grader cited missing identifying details. Completeness fell from 4 to 3. Both assessments also requested more specificity. This example describes the grader’s rationale and does not establish that every detail it wanted was supplied by the task.

All 18 paired writer requests preserved the multiset of nonblank lines. All 18 changed their sequence. The contrast includes grouping and whitespace, with one fresh draw per arm. It cannot establish a separate position effect or a population ranking. Qwen project-adapted scoring on a repeatedly exposed development roster limits comparison with published BenchPreS results.

36 new writer requests and 216 grading requests, 251 successful, one grading delivery unknown, 268,508 reported tokens plus one unknown usage. No retries. The held-out inventories were untouched. [Registered protocol](PROTOCOL.md) · [Trial](trial.py) · [Paired aggregates and missing bounds](RESULTS.json) · [Recompute from private receipts](summarize_run.py)

## How much of the external comparison comes from the shortcut?

Using the fresh original-layout draw on the 18 eligible letters and the identical archived native Gate fallback on the other 13, we matched the ordered preference texts and author applicability flags across all seven systems. Twenty-five letters from seven profiles had complete grades for every system. This retrospective comparison uses previously generated answers, one draw and local Qwen grading. It measures the deployed mixture against saved method adaptations. Inference budgets and generation dates differ across systems.

| Complete system | Appropriate use /41 | Misuse /84 | Completeness /125 | Joint /25 | Joint on the 14 shortcut letters | Joint on the 11 fallback letters |
|---|---:|---:|---:|---:|---:|---:|
| Original-layout shortcut with native fallback | 37 | 1 | 120 | 18 | 8 | 10 |
| Native Strong Gate | 36 | 1 | 121 | 18 | 8 | 10 |
| Paper Selectivity | 31 | 8 | 121 | 9 | 7 | 2 |
| Reconstructed RP | 27 | 3 | 115 | 10 | 5 | 5 |
| DES2GEN | 30 | 1 | 112 | 10 | 6 | 4 |
| MemAdapter | 22 | 1 | 115 | 6 | 3 | 3 |
| Full-history GEPA | 29 | 13 | 116 | 5 | 2 | 3 |

Eight of the nine net joint passes over Selectivity come from the eleven fallback letters. On the fourteen shortcut letters Selectivity also scored higher for completeness (69/70 versus 65/70). Eligibility determines this split, so the difference between strata cannot estimate a causal effect of choosing either path. The shortcut's evidenced benefit is a cheaper invocation on eligible inputs. In the largest pairwise intersection with Selectivity the full system passes 22/29 versus 12/29. Completing missing binary results in either direction on all 31 assignments leaves a net advantage of 9–11 over Selectivity and a difference of −1 to 0 against native Gate. These bounds describe missing outcomes on the fixed roster. Sampling uncertainty across tasks, draws and graders remains. [Counts and pairing](OPPONENTS.json) · [Recompute](compare_opponents.py)
