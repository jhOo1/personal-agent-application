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
