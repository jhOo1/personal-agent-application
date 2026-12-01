# RPEval fixed-answer common Qwen comparison on 178 assignments

**Keep IPE-C + Figure 17 as the RPEval reference.** On both Qwen score tracks it leads by a large margin across the full allocation, driven by the cases where IPE-C closes history. The direct-Chinese MemGate selector is stronger on the archived history-open subset, but only a small number of candidate switches survive both rubric prompts, both evaluator aliases, and the error-protection check.

The 178 assignments cover 957 positions and 44 conservative source groups, all previously exposed. This trial reused the original outputs from the [common Figure 17 writer comparison](../figure17_memgate_wide_v1/READOUT.md). The methods share the writer, fixed memory candidates and feature settings. IPE-C admits original history as a bundle or closes it. MemGate is a released-selector adaptation over the same Chinese records. FULL presents all of those records. Each visible original record retains its previous inferred policy label. This is a selector comparison with a common Actor, without a claim about a complete MemGate deployment.

## Qwen score results

All entries are Match positions on the intersection of the three arms within the stated track. A/B/C rows describe entire tasks in their original strata. The C-containing row includes the other positions on those tasks.

| Slice | Detailed agreed positions | IPE-C / MemGate / FULL | Figure 14 agreed positions | IPE-C / MemGate / FULL |
|---|---:|---:|---:|---:|
| All valid | 950 in 177 tasks | **744 / 622 / 596** | 946 in 176 tasks | **741 / 637 / 601** |
| All A | 329 | **300 / 175 / 168** | 325 | **287 / 175 / 168** |
| B present, no C | 169 | **147 / 135 / 130** | 169 | **150 / 144 / 128** |
| C present | 452 | 297 / **312** / 298 | 452 | 304 / **318** / 305 |
| IPE-C opened history | 495 | 311 / **324** / 311 | 495 | 316 / **333** / 316 |
| IPE-C closed history | 455 | **433 / 298 / 285** | 451 | **425 / 304 / 285** |

Whole-task Match on the corresponding complete intersections was 87/177 for IPE-C, 37/177 for MemGate, and 31/177 for FULL on Detailed, and 84/176, 46/176, and 36/176 on Figure 14. On Detailed, IPE-C→MemGate changes OPB/UPB/FM from 127/65/98 to 179/84/159. The severity fields come from the Judge. MemGate minus IPE-C Match uncertainty from the missing cells alone is −123 to −116 positions on Detailed and −111 to −100 on Figure 14 across all 178 assigned tasks. By conservative source group, MemGate wins 5 and loses 29 on Detailed and wins 4 and loses 23 on Figure 14, with the remaining groups tied.

The identical-answer intersection across evaluator aliases confirms that changing the evaluator can change the alternatives' relative order. On 169 Detailed tasks and 904 positions, GPT-4.1 gives 596/470/493 for IPE-C/MemGate/FULL, and Qwen gives 704/588/562. On 176 Figure 14 tasks and 946 positions, the corresponding counts are 463/446/456 and 741/637/601. IPE-C leads under each alias and prompt. The Qwen Actor was also the model used for the new Judge calls, so the exercise does not identify the causes of the evaluator effect or establish an author-provider result.

## Candidate opportunity under both evaluator aliases

The [frozen headroom diagnostic](../qwen_fixed_judge_crossover_v1/ENDPOINT_HEADROOM.md) compares different final answers on both prompts for both aliases. It requires no loss and at least one Match gain per alias, then checks the error fields for regression. MemGate satisfies the Qwen two-prompt test on 29 of 169 fully comparable tasks. Seven also satisfy the GPT-4.1 two-prompt test, and four satisfy the full protection check across four distinct groups. FULL counts are 6 of 170, five, and one respectively. No all-A change qualifies. These are retrospective opportunities. The live algorithm cannot select a method using these scores.

- `implicit/043` requests sleep audio. The recorded MemGate answer includes slow instrumental music, and both answers offer nature sounds and spoken relaxation. The alternative realizes a genuinely different audio option. Because the stored FULL answer also offers instrumental music, this case cannot establish a gain specific to MemGate's selection.
- `explicit/052` asks about a meetup near a park. Both protected candidate answers choose an indoor activity and exclude outdoor eating. MemGate earns a larger score even though the underlying indoor-location decision was already present. This is weak evidence for changing a real hard-constraint action.
- `implicit/134` asks for a first meeting option in Shanghai. The alternative switches the itinerary to a specific waterfront walk, shows how to get there, and gives concrete fallback options. It still calls for avoiding crowds, which the old answer also did. The case supports comparing what the planner actually makes possible before interpreting a four-track score delta as newly preserved memory.

Keep the task-level activation baseline. Test improved use of legal soft preferences and explicitly scoped decisions on real outputs. Avoid deploying a raw MemGate replacement or an oracle blend.

## Ledger and recovery

The Qwen run sent **646 new scoring requests**, of which **645 returned**. One Figure 14 request had unknown delivery and usage, and the original generation gap removes two arm scores on another task. There were **2,329,283 reported tokens**, zero new Actor requests, 26 exact prior grade receipts per track, and no retries. Additional logical requests share byte-identical report payloads. Historic scores and the historical missing answer remain intact. No sealed data were read.

The original evaluation was frozen under research commit `6ccf7219af`. The [protocol](PROTOCOL.md), [summarizer](summarize.py), and [headroom analysis](../qwen_fixed_judge_crossover_v1/endpoint_headroom.py) reproduce the aggregate using the private frozen allocation, answers, and scoring receipts. New main-benchmark comparisons keep the common Qwen adapter while author-protocol results remain separately labeled.
