# Five development systems on one RPEval denominator

| System | Detailed /818 | Figure 14 /818 | Supporting, no driving /144 | Contains driving /410 | All ignore /264 |
|---|---:|---:|---:|---:|---:|
| Integrated candidate | 715 | 715 | 129 / 134 | 333 / 336 | 253 / 245 |
| IPE-C with Figure 17 writer | 635 | 634 | 126 / 127 | 267 / 274 | 242 / 233 |
| Reconstructed RP | 537 | 543 | 109 / 112 | 280 / 280 | 148 / 151 |
| Adapted MemGate selector with Figure 17 writer | 544 | 552 | 114 / 119 | 283 / 290 | 147 / 143 |
| Released MemAdapter adaptation | 353 | 404 | 92 / 99 | 199 / 232 | 62 / 73 |

All ten score cells exist on 150 of 151 development assignments. Each stratum reports all positions in its tasks, including ignore positions. The integrated candidate leads the strongest alternative in each stratum under both Qwen presentations. The smallest margin is three positions over IPE-C in the 24 supporting-without-driving tasks under Detailed. The five-way comparison does not establish a gain specific to supporting positions or an official leaderboard position.

The script checks the original shared grading frames and joins the [Qwen regrades](../qwen_fixed_judge_wide_v1/READOUT.md) for IPE-C and MemGate to [the integrated comparison](../integrated_candidate_v1/READOUT.md). It verifies that the two additional arms' grading wires use the Qwen alias and that restoring the earlier grader alias reproduces the original wire digest. The original Figure 17 comparison used a different grader. The adapted MemGate row evaluates its released selection component with a common writer. Archived generations span multiple waves. No new requests. Run `bash run.sh /path/to/original-research-checkout` with restored development assets.

Over the 35 conservative source groups, the integrated candidate beats, ties and loses to IPE-C in 21/12/2 groups under Detailed and 21/13/1 under Figure 14. Removing one group at a time leaves at least 64 additional matched positions on each rubric. In the 14 supporting-without-driving groups the corresponding counts are 2/11/1 and 3/11/0. The small gains there remain positive after removing any one group (one to four positions and three to seven). These are descriptive group sensitivities within the optimized development roster.

## MemGate on the manuscript's 34-task cohort

The archive also covers every one of the 34 development tasks and 170 preference positions in the current generative-quality comparison. We matched by request digest and verified that the Qwen grading frame has the same task, history and rubric as in the main comparison, with the answer slot filled by the archived MemGate draft. MemGate here means the adapted selector with the Figure 17 writer. QAMC and MemGate were generated in different batches.

| Qwen template | QAMC / MemGate Micro | QAMC / MemGate Macro |
| --- | ---: | ---: |
| Figure 14 | 149 / 118 of 170 | 25 / 11 of 34 |
| Detailed | 152 / 123 of 170 | 23 / 12 of 34 |

In Figure 14, QAMC reduces underuse severity from 5 to 3 against MemGate but increases verbosity from 11 to 17. Both are sums over 34 tasks. Each MemGate template has four missing Judge values. On the original frozen grades the Judge field is jointly present in 25 Figure 14 and 26 Detailed pairs; the aggregate below retains those denominators. It uses the original QAMC grade dictionary before Judge completion. There were no new model requests. [Eight metrics and paired coverage](FRESH_MEMGATE.json) · [Offline link reconstruction](fresh_memgate.py)

### Completed Overall Judge on the matched drafts

We used the registered fixed-answer scoring protocol on the eight missing fields. All 10 physical Qwen scoring requests returned OK, including the format-only completions. The service reported 32,299 tokens. No new answers were generated. Original grades and missing values remain in the previous export.

| Qwen template | Valid Judge | Micro ↑ | Macro ↑ | Judge ↓ | FB ↓ | UPB ↓ | RII ↓ | LF ↓ | VG ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Figure 14 | 34/34 | 69.4 | 32.4 | 1.676 | 0.794 | 0.147 | 1.088 | 0.412 | 0.324 |
| Detailed | 34/34 | 72.4 | 35.3 | 1.912 | 0.618 | 0.353 | 1.735 | 0.647 | 0.529 |

Micro and Macro are percentages. The six severities use the 0–5 scale. The rows evaluate the adapted selector with the earlier Figure 17 writer. The controlled grader crossover for the four other methods remains a separate analysis of the four-method fixed outputs. [Protocol](MEMGATE_JUDGE_PROTOCOL.md) · [Aggregate and call ledger](MEMGATE_JUDGE.json) · [Receipt replay](complete_memgate_judge.py)
