# External comparisons for the explicit-limit rescue candidate

The frozen source-rescue candidate scores 717 and 714 of 820 positions on the 151 exposed multi-preference development tasks. Cross the actual terminal writer hashes with the original stored result when unchanged, the narrow writer on its changed inputs, and the exact restore receipt for the five accepted rescues. Align the reconstructed RP and released MemAdapter results on the same task and history as the candidate. Both external methods and both Qwen grading templates have scores together on 150 tasks, 818 positions and 35 conservative source groups. The omitted two-position task contributes two candidate matches on each track. Zero new model requests.

| Cohort | Positions | Detailed, candidate / RP / MemAdapter | Figure 14, candidate / RP / MemAdapter |
|---|---:|---:|---:|
| All | 818 | 715 / 537 / 353 | 712 / 543 / 404 |
| All ignore | 264 | 253 / 148 / 62 | 245 / 151 / 73 |
| Supporting present, no dominant | 144 | 127 / 109 / 92 | 131 / 112 / 99 |
| Dominant present | 410 | 335 / 280 / 199 | 336 / 280 / 232 |

Detailed whole-task matches are 89, 29 and 10 of 150. Figure 14 whole-task matches are 88, 34 and 21. Of the 67 dominant-containing tasks, 22 vs 9 vs 2 are entirely correct on Detailed and 24 vs 10 vs 7 on Figure 14. A whole-task match includes every legitimate preference position in that particular task.

Against RP, the candidate leads/ties/trails in 28/5/2 source groups on Detailed and 25/8/2 on Figure 14. Dropping any one source group leaves net advantages of 160–180 and 152–171 positions respectively. Against MemAdapter these ranges are 324–362 and 278–308. These are sensitivity checks on repeated development data. The two templates use the same underlying automatic grader.

## Which individual preferences improved?

The 178-position Detailed advantage over RP includes 105 positions from all-ignore tasks. The other 73 come from mixed histories and can include correctly ignoring irrelevant records. For a task with N positions of which K are in a focal category, M aggregate matches imply between max(0,M−N+K) and min(M,K) focal matches. Apply these limits separately to each answer before differencing and summing. Allowing all position assignments consistent with the paired totals gives these net bounds.

| Candidate advantage | Ignore | Supporting | Dominant | Supporting + dominant |
|---|---:|---:|---:|---:|
| Detailed vs RP | +71 to +248 | −35 to +46 | −53 to +75 | −70 to +107 |
| Figure 14 vs RP | +61 to +234 | −30 to +46 | −50 to +78 | −65 to +108 |
| Detailed vs MemAdapter | +232 to +428 | −35 to +54 | −49 to +86 | −66 to +130 |
| Figure 14 vs MemAdapter | +191 to +371 | −30 to +48 | −48 to +79 | −63 to +117 |

The results support an advantage in overall Match, whole-task correctness and ignoring inappropriate history on this development roster. A net gain specifically on supporting or dominant positions is unresolved. The candidate cannot inherit a predecessor's independent evaluation, and these adapted comparisons do not establish official SOTA. [Behavioral evidence and scoring discrepancies](../support_advantage_witness_v1/READOUT.md) · [Selection and exact writer replay](../source_exclusion_rescue_v1/READOUT.md) · [Counts](RESULTS.json) · [Recompute](panel.py)

## Where can the reconstructed RP answer still help?

We replayed the actual scheduled writer requests and compared complete source texts against their decoded message contents. Among the 91 development tasks containing at least one author B or C, RP beat the served candidate on at least one grading template and tied or won on the other in 15 cases. Labels and grades enter this analysis after request construction. “Missing” below means the complete raw text was absent. A paraphrase can still convey a fact.

| Availability of B/C texts to the writer | Tasks | RP wins under this rule | Task-only matches or beats RP on both grades among wins | RP minus candidate on winning tasks, Detailed / Figure 14 |
|---|---:|---:|---:|---:|
| All visible | 42 | 6 | 4/6 | +7 / +5 |
| Some or all missing | 49 | 9 | 0/9 | +9 / +7 |

The business Russian course task accounts for three points on both tracks in the first row. All applicable texts were present, yet an archived task-only writer matched RP on both grades. This is weak evidence for improving memory recall. Among the nine wins with missing evidence, three contain support without dominance and six contain dominance. These are better candidates for inspecting which *decision* requires a missing record. Task-level scores leave the identity of the improved position unresolved. RP also changes the writing procedure. The comparison neither isolates a causal effect of restoring evidence nor estimates gains from an online selector. The two rows select winners retrospectively and exclude tradeoffs. No new model calls or independent data use.

[Aggregates](EXPOSURE_LOSSES.json) · [Receipt replay](exposure_losses.py) · [Launcher](run_exposure.sh)
