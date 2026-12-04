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

### Is restoring full history enough on closed multi-preference tasks?

We joined the two graders on the same frozen Figure 17 deliveries and kept all 93 tasks where the archived IPE-C specialist closed history. This measures that specialist's activation component. The subsequent QAMC-P dispatch has additional branches. The strata describe entire tasks; the Match deltas sum all preference positions in those tasks.

| Closed task stratum | Assigned / common tasks | Common positions | Full minus closed, Qwen Detailed / Figure 14 | GPT-4.1 Detailed / Figure 14 |
|---|---:|---:|---:|---:|
| All ignore | 66 / 66 | 297 | −132 / −121 | −116 / −14 |
| Support present, no drive | 24 / 18 | 107 | −11 / −12 | +11 / +1 |
| Drive present | 3 / 3 | 13 | +1 / +1 | +2 / +4 |

The two graders disagree on reopening the average support-bearing task even on the identical four-way intersection. Three of those 18 tasks nevertheless gain on at least one template per judge with no loss on any template. Two of the three drive-bearing tasks meet that criterion, versus zero of 66 all-ignore tasks. These are retrospective opportunities with no executable rule to identify them. Six support-bearing assignments are missing from the four-way comparison. With only three closed drive-bearing tasks on this archived multi-preference panel, improving that particular switch has little coverage here. Its effect on the independent single-preference panel cannot be estimated from these exposures. [Anonymous counts](CLOSED_HISTORY_RECOVERY.json) · [Recompute from the two grading archives](closed_history_recovery.py)

### Can checking the actual draft recover constraints without reopening irrelevant history?

On the intersection with the 151-task RPEval development roster, 77 tasks had a closed Figure 17 history gate. A pre-existing IPE order (B, then C, then A) would reopen 11 of them, covering all three closed C-containing tasks from two source groups. We tested all 16 triggering source records from those 11 tasks. A Qwen reader saw the current task, unchanged empty-history draft and one triggering record. Reopening required a conflict decision and exact contiguous quotations from both draft and record. Any confirmed source switched the answer to the archived FULL endpoint. All other answers stayed unchanged. The [reader](../formal_inventory_metadata_v1/draft_grounded_recovery.py) was reused from single-preference development. Outputs and grades on both endpoints were reused, giving 16 new successful checks, 25,876 reported tokens, zero new writers or judges.

| Match positions on the 11 triggered tasks (59 positions) | Empty draft | Rank alone | Rank plus confirmed conflict |
|---|---:|---:|---:|
| Qwen Detailed | 50 | 31 | 43 |
| Qwen Figure 14 | 53 | 35 | 48 |
| GPT-4.1 Detailed | 32 | 23 | 24 |
| GPT-4.1 Figure 14 | 14 | 18 | 11 |

A conflict was confirmed on two of four all-A tasks, zero of four B-bearing tasks without C, and one of three C-bearing tasks. A flexible light-food preference was treated as grounds to reopen the entire history for a colleague dinner. An individual preference for empty space similarly triggered reopening for a family living room. On a Korean wedding language-learning task, the draft recommended video practice while the user usually skips videos. The C-containing stratum gained one Qwen Detailed position in total and zero GPT-4.1 Detailed positions. These judgments count all positions in the task and do not identify which individual preference changed. The remaining 66 closed tasks receive the same answer from all three policies. Compared with remaining closed, the checked rule loses on every scorer/template combination. Retain the frozen system and drop this whole-history recovery variant. The search for legal preference benefits should now prioritize cases in which the writer already sees the relevant record. This specialist endpoint replay does not measure a new QAMC-P service or independent performance.

[Replay eligibility and missing grades](CLOSED_RANK_REPLAY.json) · [Archived rank comparison](closed_rank_replay.py) · [Conflict check and replay](verify_rank_reopening.py) · [Paired totals](CLOSED_RANK_CONFIRMATION.json)
