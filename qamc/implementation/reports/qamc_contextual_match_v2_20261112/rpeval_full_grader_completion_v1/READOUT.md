# Full-panel RPEval grading completion

All three primary graders now cover the same 34 exposed development tasks, 170 preference positions per method, and five frozen systems. The supplement completes eight fields for each answer. The writer was never called. GLM-5.2 was selected after the earlier half-panel; this extension is a development comparison.

## glm-5.2

| Method | Micro /170 | Macro /34 | Overall | FB | UPB | RII | LF | VG |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| RP-Reasoner | 101 | 7 | 2.09 | 1.56 | 0.00 | 1.44 | 0.12 | 1.09 |
| MemAdapter | 85 | 8 | 2.53 | 1.79 | 0.09 | 2.06 | 0.44 | 2.47 |
| Des2Gen | 125 | 10 | 2.15 | 1.71 | 0.03 | 1.32 | 0.15 | 2.53 |
| MemGate | 125 | 14 | 1.62 | 1.12 | 0.18 | 1.12 | 0.26 | 0.32 |
| QAMC | 161 | 31 | 0.59 | 0.26 | 0.06 | 0.24 | 0.00 | 0.65 |

The 170 GLM grades consist of 67 exact receipt reuses and 103 newly completed slots. Of the 104 new physical requests, one disconnected and its recovery succeeded. Reported tokens for those requests: 298,582.

## gpt-4.1

| Method | Micro /170 | Macro /34 | Overall | FB | UPB | RII | LF | VG |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| RP-Reasoner | 80 | 7 | 2.21 | 0.94 | 1.29 | 1.38 | 0.00 | 1.12 |
| MemAdapter | 47 | 2 | 3.26 | 0.85 | 2.32 | 2.21 | 0.00 | 2.50 |
| Des2Gen | 55 | 4 | 3.26 | 1.32 | 1.74 | 2.06 | 0.00 | 2.74 |
| MemGate | 78 | 10 | 2.12 | 0.76 | 1.53 | 1.00 | 0.09 | 0.65 |
| QAMC | 85 | 13 | 2.41 | 0.41 | 2.00 | 0.62 | 0.00 | 0.85 |

All 136 prior GPT-4.1 grades for the four original systems were retained. Of the 34 MemGate grades, 29 were exact archive hits and five required fresh requests. Reported tokens for those requests: 6,124.

The four original GPT-4.1 method totals are preserved. MemGate uses the same previously archived Figure 17 drafts as the Qwen main-table comparison. Overall Judge and the five error fields are mean severities on a 0–5 scale, lower is better. Exact, recovery and format-only calls remain distinguishable in the aggregate ledger.

[Protocol](PROTOCOL.md) · [Complete field totals and ledger](RESULTS.json) · [Anonymous grades](ANONYMOUS_GRADES.json) · [Offline verification](replay.py)

## Tasks outside the initial GLM panel

These are the remaining 17 development tasks (82 positions), disjoint from the 17 initially assigned to GLM. The previously unresolved task belongs to the initial panel. All eight historical field totals on the earlier 16 complete tasks were reproduced before aggregation.

| Grader | QAMC Micro | RP Micro | MemGate Micro |
|---|---:|---:|---:|
| glm-5.2 | 78/82 | 37/82 | 55/82 |
| gpt-4.1 | 32/82 | 35/82 | 36/82 |
