# RPEval six-system comparison with a fixed Qwen judge

The six systems all yield valid scores for 146 tasks, 798 preference positions and 35 source groups. The fixed allocation was 151 exposed development tasks with 820 positions across 35 groups. Each method uses Qwen3.8-Flash for model calls. The grading contract is the same Qwen reconstruction of Figure 14 throughout.

| Method | Graded /151 | Micro | Whole-task Macro | QAMC minus comparator Micro over all 820 positions |
|---|---:|---:|---:|---:|
| Full Memory | 151 | 507/798 (63.5%) | 27/146 (18.5%) | +190 to +194 |
| RP-Reasoner | 151 | 502/798 (62.9%) | 28/146 (19.2%) | +196 to +200 |
| Des2Gen | 148 | 548/798 (68.7%) | 37/146 (25.3%) | +147 to +167 |
| MemAdapter | 150 | 394/798 (49.4%) | 21/146 (14.4%) | +308 to +314 |
| MemGate | 151 | 537/798 (67.3%) | 34/146 (23.3%) | +160 to +164 |
| QAMC | 150 | 697/798 (87.3%) | 93/146 (63.7%) | — |

Each missing score ranges from zero to the task’s number of preferences. Bounds in the last column use every assignment, including a score available for only one method. Macro is the fraction of tasks on which every preference matched.

| Task stratum | Tasks | Positions | Full Memory | RP-Reasoner | Des2Gen | MemAdapter | MemGate | QAMC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B_only | 22 | 131 | 98 | 98 | 103 | 91 | 109 | 117 |
| all_A | 58 | 260 | 137 | 122 | 143 | 72 | 141 | 244 |
| contains_C | 66 | 407 | 272 | 282 | 302 | 231 | 287 | 336 |

Stratum cells count all matched positions in tasks of that stratum. A mixed task can contain ignore positions, so the mixed-task totals cannot establish a per-role improvement.


| Comparator | Micro difference (percentage points) after removing any one source group |
|---|---:|
| Full Memory | +22.1 to +24.7 |
| RP-Reasoner | +22.7 to +25.5 |
| Des2Gen | +17.0 to +19.6 |
| MemAdapter | +36.2 to +39.3 |
| MemGate | +18.7 to +21.0 |

These are paired sensitivity ranges for the common intersection, with one actual development source group removed at a time. They do not account for grader or generation stochasticity.

## Collection and controls

The 35 source-balanced tasks retain their prior first-draw outputs. We resumed the 116-task complement from its stopped journal. Successful exact-wire receipts and delivered failures remain auditable. The exports contain no prompts, source text or private replies.

Full Memory passes every original record and its inferred use to the Figure 17 writer. MemGate applies selection for that writer. Des2Gen is the original local Apply/Suppress adaptation. MemAdapter uses the released implementation adapted to the frozen inputs. The four archived controls were collected in different windows from the resumed endpoints. The shared judge and task support permit paired comparison, but do not remove collection-window effects.

| Method | Terminal output and coverage statuses on all 151 assignments |
|---|---|
| Full Memory | OK: 151 |
| RP-Reasoner | OK: 151 |
| Des2Gen | FAILED: 2, INVALID_CONTRACT: 1, OK: 148 |
| MemAdapter | INVALID_STAGE2_CONTRACT: 1, OK: 150 |
| MemGate | OK: 151 |
| QAMC | FAILED_DELIVERY_UNKNOWN: 1, OK: 150 |

This study issued 482 API requests including 153 before the scheduling amendment and 329 afterward. Returned usage totaled 2,586,671 tokens. Physical terminal statuses were FAILED_DELIVERY_UNKNOWN: 2, OK: 480. Previous studies’ costs are separate. Reused responses and identical requests shared within this run issue no additional calls. The private sampler records every attempt; an explicit server Retry-After applies to the whole queue.

The older four-method archive used different endpoint draws and availability. Its 150-task, 818-position figures remain in the [earlier readout](../integrated_external_league_v1/READOUT.md). This study covers the 151-task development roster. The other 149 published multi-preference tasks lie outside that roster. No phase-check or sealed cohort was opened. The separate [execution-backbone comparison](../rpeval_gpt41_execution_v1/READOUT.md) switches both reader and writer to GPT-4.1 under the fixed Qwen judge.

Run `python3 verify_public.py` to reproduce the pooled comparison from [anonymous assignment scores](ANONYMOUS.json). See [allocation and scoring](PROTOCOL.md), [scheduling amendment](PROTOCOL_NOTE.md), [full settlement](RESULT.json) and [all-assignment bounds](MICRO_BOUNDS.json).

The recovery Python process wrote its terminal scores and result before the invoking shell reported a trailing parse error. The launcher had been edited while that shell was open. The current launcher passes a syntax check. Offline export independently joined all 151 assignments, validated the 329 recovery receipts and reproduced the terminal counts without dispatching another request.
