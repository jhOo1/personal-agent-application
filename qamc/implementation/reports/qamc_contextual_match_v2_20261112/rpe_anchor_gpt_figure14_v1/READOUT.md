# RPEval fixed-answer development crossover

The archived QAMC-P and reconstructed RP answers received 50 and 41 matching positions out of 95 under GPT-4.1 and the project Figure 14 instruction. Whole-task matches were 5 and 3 of 18. Both methods achieved all their whole-task matches on all-A tasks.

| Author stratum (6 tasks each) | QAMC-P | RP |
|---|---:|---:|
| All A | 19/24 | 11/24 |
| Includes B without C | 14/35 | 11/35 |
| Includes C | 17/36 | 19/36 |

Each row counts all positions on the assigned tasks. On the 91 positions with denominator-aligned grades across the three comparisons, net matches were +9 under GPT Figure 14, +2 under GPT Detailed and +15 under Qwen Figure 14. The B-without-C row switched from −2 under GPT Detailed to +3 under GPT Figure 14. The contains-C row on common support was −1, −2 and +5 under GPT Detailed, GPT Figure 14 and Qwen Figure 14 respectively. This design estimates sensitivity to grading on frozen deliveries. It does not identify individual B/C correctness or establish a label error. The panel was exposed during development.

There were 36 logical grades, six new scoring calls, 9,057 reported tokens and zero retries. All 18 Figure 14 pairs had valid denominators. No new answers were generated. Reproduce the aggregate with settle.py and the private research archive. Protocol and code were committed before dispatch.
