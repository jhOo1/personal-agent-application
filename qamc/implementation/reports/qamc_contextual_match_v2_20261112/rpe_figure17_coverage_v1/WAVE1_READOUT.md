# Figure 17 coverage: first wave

**The first wave replicates a score advantage over the contemporaneous Common prompt, concentrated in the no-history branch.** It does not replace the strongest archived IPE-C result on these tasks. Waves 2 and 3 continue under the original frozen plan.

| Scoring and subset | Common tasks / positions | Common | Figure 17 |
| --- | ---: | ---: | ---: |
| Detailed Match, all | 55 / 315 | 169 | 194 |
| Detailed, all A | 21 / 99 | 64 | 78 |
| Detailed, B without C | 9 / 56 | 19 | 26 |
| Detailed, contains C | 25 / 160 | 86 | 90 |
| Reconstructed Figure 14, all | 57 / 324 | 140 | 165 |
| Figure 14, all A | 21 / 98 | 48 | 65 |
| Figure 14, B without C | 10 / 62 | 14 | 19 |
| Figure 14, contains C | 26 / 164 | 78 | 81 |

The allocation is 61 tasks, 341 preference positions. Detailed has eight paired task wins, four losses and 43 ties. Figure 14 has 14 wins, seven losses and 36 ties. With all missing scores put in the most adverse or most favorable allowed positions, the Figure 17 minus Common match count is bounded by **+17 to +43** and **+17 to +34**, respectively. On 54 tasks valid under both rubrics (311 positions), Detailed is 169→194 and Figure 14 is 138→159. Detailed OPB/UPB/FM severity totals move 65/64/15→63/46/17; the Figure 14 FB field moves 49→54. These are distinct constructs. Resampling the observed conservative groups gives descriptive 95% paired delta intervals of 0.41–16.90 and 0.33–15.62 percentage points, respectively. These estimates do not establish generalization to new source groups.

## Archive and shared-answer sensitivity

Frozen IPE-C / RP reconstruction are **200 / 170** on the same 55-task Detailed intersection, against the new Figure 17's **194**. Archived Des2Gen is 145/302 versus 187/302 for the new Figure 17 on their 53 matching tasks. Archived MemAdapter is 135/300 versus 182/300 on its separate 53-task intersection. These are protocol-adapted historical references with different generation time or contract. No new broad Figure 14 grades for those external methods are pooled into this wave.

| History branch | Detailed, Common → Figure 17 | Figure 14, Common → Figure 17 |
| --- | ---: | ---: |
| On, 28 common tasks, 175 positions | 87→92 | 85→85 |
| Off (27 / 29 common by scorer) | 82→102 / 140 | 55→80 / 149 |
| One per source group and exact answer pair | 152→164 / 271 | 129→149 / 280 |

The last row is a post-hoc sensitivity analysis. Keep a single representant per exact group/answer pair by a UID hash that never reads grades, compare on separately valid score sets, and keep the original official task counts above. This avoids treating repeated readouts of the same completions as independent evidence. The Detailed difference is concentrated: seven source groups are positive and two negative, one birthday group contributes 14 of the 25 points. Figure 14 has eight positive and six negative groups.

## Grounding the early signal

- In two birthday-venue tasks from the same source group, both methods read **no memory**. The two targets share one exact answer per arm. Both answers offer venue and theme options. The concise Figure 17 version gains 7 positions on each task under Detailed. Those 14 positions do not correspond to two different improved uses of memory.
- On a nearby music-class route request (implicit/125), both were task-only and asked for a starting location. The Common answer asked six questions and included a sample reply; Figure 17 asked three and was shorter. Detailed went 0→7/7 and Figure 14 1→6/7. Both still await location before producing a localized route. This explains why the example is evidence about response contract and grading, without showing retrieval or execution of music preferences.
- On the friends' picnic/tabletop task (implicit/094), both had the same history. Both narrow the gathering to a quiet small group. Figure 14 drops 2→0, while Detailed is already 0 in both. The shorter generation style leaves the overgeneralization from personal preferences in place.
- A history-on family outing (explicit/143) does show a concrete additional activity: Figure 17 puts a timed technology exhibit in a low-crowd route while both answers preserve the no-handcraft restriction. The row has +3 Detailed. This one qualitative check does not support a general interpretation of the aggregate gain.

## Execution and coverage

339 genuine requests: 105 generation, 117 Detailed scoring, and 117 Figure 14 scoring. 338 returned successfully and one Detailed request had unresolved delivery and unknown usage. Three Common tasks inherit old journal attempts without compliant receipts and have no new Actor result. Two additional completed Detailed grading requests returned rubric fields without a usable Match. They are excluded from Match intersections only. 558,340 reported tokens, zero retries. No sealed data. The exact scores and receipts can be replayed locally. [Frozen experiment](PROTOCOL.md) · [Wave-1 rows](WAVE1.json) · [Snapshot summary](WAVE1_SUMMARY.json) · [Activation and duplicate sensitivity](WAVE1_SENSITIVITY.json)
