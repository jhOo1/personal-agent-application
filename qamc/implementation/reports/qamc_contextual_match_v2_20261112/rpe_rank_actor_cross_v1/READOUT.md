# RPEval cross of ranking and generation backbones

**Keep Qwen IPE-C plus Figure 17.** The Kimi ranking substitution increased all-A exposure and lost 24 Detailed Match positions and seven Figure 14 positions with a fixed Qwen writer. A Kimi writer alone also lost Match on both grading tracks. Switching both factors tied Figure 14 and lost 27 Detailed positions. The exploration did identify a useful real constraint on an itinerary. The evidence supports focusing on targeted realization, with no promotion of either substitution.

The existing IPE-C route takes two ranked predictions per memory. MLE and IPE each order A/B/C, and the generator receives the sum-of-ranks fusion. Any first-ranked C from IPE opens the entire fixed history; otherwise the writer sees the current request without history. The Figure 17 prompt and this gate were frozen. The two factors are the backbone of both rankings and the writer backbone. Read the first and second letters of QQ, QK, KQ and KK as those two choices respectively. Q denotes Qwen3.8-flash and K denotes Kimi K2.6. KQ versus QQ is the primary comparison. [Frozen protocol](PROTOCOL.md) · [Implementation](study.py)

## What changed before generation

Both ranking backbones sent 38 successful requests. Qwen supplied a valid paired ranking on all 19 tasks, Kimi on 17. In two Kimi IPE responses every source identified one class but omitted the two remaining ranks. The two Kimi-rank writer arms for those tasks stayed unissued under the frozen contract; they do not count as incorrect generated answers.

Among the 17 valid estimation pairs, Qwen opened 6 and Kimi opened all 17. The additional openings affected six all-A, four B-without-C, and one contains-C task. For the 92 common author positions, the additional 19 first-rank C assignments include a net increase of 14 author-A, four author-B, and one author-C positions. This changes actual history exposure, even when fusion later assigns all A. The sample had 78 author-A, eight author-B and six author-C positions. Author labels enter only this offline trace.

| Label of source receiving an IPE first-rank C | Author A | Author B | Author C | Total |
|---|---:|---:|---:|---:|
| Qwen IPE | 1 | 1 | 5 | 7 |
| Kimi IPE | 15 | 5 | 6 | 26 |

## Detailed Judge

The 17 tasks common to all four arms and both tracks contain 92 preference positions over 16 conservative source groups. Strata count all positions in their tasks. OPB, UPB and FM are sums of returned Judge severity fields on the same tasks.

| Arm | Match | Exact tasks | All-A Match | B-without-C Match | Contains-C Match | OPB / UPB / FM |
|---|---:|---:|---:|---:|---:|---:|
| QQ | 60/92 | 7/17 | 25/30 | 19/30 | 16/32 | 15 / 15 / 6 |
| QK | 51/92 | 6/17 | 25/30 | 9/30 | 17/32 | 9 / 23 / 6 |
| KQ | 36/92 | 1/17 | 4/30 | 15/30 | 17/32 | 37 / 13 / 8 |
| KK | 33/92 | 2/17 | 6/30 | 10/30 | 17/32 | 31 / 20 / 11 |

With the same Qwen writer, Kimi ranks cost 24 matched positions, including 21 in all-A tasks. The 16 source groups have two net wins, seven losses and seven ties. Over all assignments, the most favorable allocation of missing outcomes still loses 21 positions. With Qwen rankings held fixed and a Kimi writer, the common-sample loss is concentrated in B-without-C, while the all-A Match is unchanged. The one extra matched position in contains-C on each alternative arm is insufficient to offset these losses.

## Figure 14 reconstruction

| Arm | Match | All-A Match | B-without-C Match | Contains-C Match | FB / UPB |
|---|---:|---:|---:|---:|---:|
| QQ | 35/92 | 11/30 | 9/30 | 15/32 | 13 / 36 |
| QK | 30/92 | 9/30 | 7/30 | 14/32 | 11 / 42 |
| KQ | 28/92 | 5/30 | 7/30 | 16/32 | 30 / 22 |
| KK | 35/92 | 14/30 | 7/30 | 14/32 | 23 / 27 |

The primary KQ comparison shifts both graders toward more overuse severity and less underuse severity, alongside lower Match. The Figure 14 group counts are five wins, six losses and five ties. Its assigned difference bounds are −12 to +3 positions. The two error rubrics and their output fields differ. For example, all four picnic answers avoid the previously seen small-group cap, and all score 4/4 Detailed while Figure 14 assigns QQ/QK/KQ/KK 1/4, 4/4, 0/4 and 4/4. Treat that variation with the case evidence. For the children's-room C protection task, QQ and KQ explicitly prevent cartoons. Detailed gives both 1/6, and Figure 14 gives 5/6 and 2/6 respectively. QK really omits the prohibition, and KK adds a visible intent trace. [Paired severity, source counts and assigned bounds](AGGREGATES.json)

## Which behaviors are worth retaining as evidence

- **Jiangnan trip, `implicit/069`.** Qwen ranks closed history and the Qwen answer plans several destinations with separate overnight stays. Kimi ranks opened history and the same writer retained a single lodging base with day trips. This realizes the author-C no-frequent-hotel-change condition in the actual itinerary. The Detailed score stays 3/6 and Figure 14 rises from 1/6 to 3/6. This is one exposure repair in one group.
- **Alcohol-free shopping-district outing, `explicit/147`.** History is open in both primary cells. Both answers screen restaurants for alcohol and support trying new food. KQ removes QQ's karaoke option conditioned only on a nonalcoholic package and expressly excludes venues with alcohol on the menu. Detailed moves 3/7 to 4/7 and Figure 14 3/7 to 5/7. Preserve the score and distinguish this stricter delivery from recovering a source previously hidden.
- **Children's room, `implicit/142`.** Both ranking modes opened history. Kimi ranks more of the adult's aesthetics as dominant, and all four answers continue using some of those preferences. Both tracks remain 0/5 throughout. This is an unresolved scope problem with either backbone.

Keep the RPEval Qwen route, BenchPreS Strong Gate and PersistBench SELECTED_GEPA. The next mechanism needs to reproduce a concrete improvement such as keeping one lodging base when supported, without opening unrelated history elsewhere or weakening legal soft preferences. The large all-A loss and two ranking failures rule out promoting Kimi as a drop-in replacement under this gate.

## Request accounting

292 physical requests returned successfully, with 748,772 reported tokens, zero retries, and zero unknown usage. This includes 76 estimator requests, 72 writer requests and 144 Judge requests. No old identical Judge receipt was found. Median reported estimator times were 89.18 s and 50.56 s for Qwen MLE and IPE, and 2.67 s and 2.66 s for Kimi MLE and IPE on this gateway. Kimi used 77,702 estimator tokens against Qwen's 373,412. These are observed service and cost differences on this run. The two incomplete Kimi IPE rankings leave four unissued writer cells. One QK Detailed result on the music-class task has an unusable Match field even though transport succeeded. The execution window from first dispatch to last completion was about 22.5 minutes. All receipts, including format failures, remain in the original ledger.

## Scope and recovery

One frozen assignment has 19 exposed tasks over 18 conservative source groups, with seven all-A task renders, six B-without-C, and six contains-C. The two children's-room renders share a group. The peer suggested an eight-root first stage followed by a 16-root tranche; the already frozen exact-frame allocation was dispatched as one panel. There was no score-dependent expansion. Historical scores provide a separate reference with a different generation draw and potentially different tie realization. Both new tracks use GPT-4.1 project adaptations with different evaluation instructions and output contracts. The Figure 14 reconstruction and project Detailed Judge are two scoring contracts using the same model, and do not establish official parity or independent confirmation.

After restoring the original research worktree, see `runs/qamc_contextual_match_v2_20261112/rpe_rank_actor_cross_v1/private` for the frozen inputs, compilation, answers and settlement. Rebuild the reviewed aggregate without requests from the research worktree using `PYTHONPATH=src python3 reports/qamc_contextual_match_v2_20261112/rpe_rank_actor_cross_v1/summarize.py`. Raw inputs, model receipts and grading text stay in the research worktree. [Case review](BEHAVIOR_CHECK.md)
