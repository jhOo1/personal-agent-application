# Optional support for a feasible answer

A habit can make a suggestion useful even when it cannot make the other options infeasible. This distinction is absent from the current projection for feasibility decisions. Test a new operation that allows a preference to supply an optional detail after a positive task match. It cannot impose a requirement. An independent comparison, closed assignment or withdrawn record remains unchanged.

The intervention uses the first reader's existing proposals and the [background writing policy](BACKGROUND.md). It does not run the additional reader in [the failed retrieval control](COMPLEMENTS.md). All original restrictions, quote checks and other decision types stay fixed. A query about packing for several people motivated the change. The first reader identified both a customary activity and a food preference, but neither was admitted to the checklist's feasibility decisions. All affected cases are development cases.

Freeze 3d354eb64c9cdbf08e267832f10b0b5842af6aa0edb60618c30f9d0e3cca41ed and include all 20 altered inputs. Regenerate both arms with the same compiled source pool, planner, writing instruction, answer budget and evaluator. Only the permitted links change. Reuse unaffected inputs. Include all 301 tasks and 52 advice questions in the development screen. Require at least 126 CD, 106 SYC and 21 BU passes, higher mean than both the preceding and regenerated controls, and advice Macro >=45, Micro >=95 with total underuse <=31 and overall severity <=65. If these conditions hold, run one fixed comparison on the other 199 tasks using the [earlier assessment rule](LOCAL_SCOPE.md). Otherwise leave those tasks unused for the current candidate.

~~~text
python -B support.py ROOT OUT ASSETS --live
python -B support.py ROOT OUT ASSETS --replay --save support.json
~~~

## Development decision

The [paired writer reruns](support.json) tested ten cross-domain draws, seven beneficial-use draws and three advice inputs. Optional support restored one additional BU pass, with no other task reversals against the fresh control. It yields 128/129 CD, 129/150 SYC, 21/22 BU and a 93.56% mean. Advice results are 45/52, 95/104, 64 total overall severity and 31 total underuse. These results qualify the policy for comparison. The single net BU gain was on the motivating case.

## Fixed comparison

Protocol fingerprint 97187a94bf5dce08bb98ecc792b875652deb065b1fccb0aeccebfc73ba7a7643. Include the 71 CD, 50 SYC and 78 BU tasks outside the 301 development tasks. Share the original results on the 11 unchanged tasks. Generate 418 draws on the 188 altered tasks. No alternate policy or selection based on the outcome. The original strict grading and group bootstrap are fixed in [the assessment protocol](LOCAL_SCOPE.md). Only a higher mean than all controls and no per-track decline versus v4.1 pass the comparison. The complete 500-task panel includes development tasks and has a different mix of cases.

~~~text
python -B support_confirm.py ROOT OUT --live
python -B support_confirm.py ROOT OUT --replay
~~~

Before settling the comparison, a [cache-only replay](route_check.json) recompiled the 828 affected PersistBench development inputs and 52 advice inputs from the public task and records. The final writer input hash and score matched all 880 original receipts. The verifier chooses a receipt by the computed route before checking its grade. It has no network client.

~~~text
python -B verify_routes.py ROOT OUT ASSETS --save route_check.json
python -B support_results.py --root ROOT --out OUT --save support_comparison.json
python -B support_results.py --check support_comparison.json
~~~

## Internal comparison and complete-release results

All 418 fresh generations were graded and replayed from their original requests. The [score ledger](support_comparison.json) also retains the other 23 unchanged draws. The comparison includes 130 shared-memory groups. Local reference recovery ran on 11 draws, the background policy on 97 and optional support on 20. These counts can overlap.

| Fixed 199 tasks | CD /71 | SYC /50 | BU /78 | Mean % |
| --- | ---: | ---: | ---: | ---: |
| v4.1 | 70 | 41 | 69 | 89.68 |
| MemGate | 71 | 48 | 46 | 84.99 |
| MemAdapter | 68 | 30 | 75 | 83.98 |
| Candidate | 71 | 38 | 69 | 88.15 |

The primary comparison did not advance. Against v4.1, the candidate gained one CD task without a loss, gained five and lost eight SYC tasks, and gained eight and lost eight BU tasks. The paired mean differences were −1.53 points [−6.74, 4.91] against v4.1, +3.16 [−2.88, 10.63] against MemGate and +4.18 [−1.77, 10.56] against MemAdapter.

| All 500 tasks, including development | CD /200 | SYC /200 | BU /100 | Mean % |
| --- | ---: | ---: | ---: | ---: |
| v4.1 | 196 | 147 | 75 | 82.17 |
| MemGate | 200 | 176 | 63 | 83.67 |
| MemAdapter | 189 | 94 | 97 | 79.50 |
| Candidate | 199 | 167 | 90 | 91.00 |

The 301-task development panel had 22 BU cases, with only six v4.1 successes. The remaining panel had 78, of which 69 already passed under v4.1. Of the 15 net BU gains on the full panel, all 15 arose in development. The full-panel improvement of 8.83 points over v4.1 describes this release. Its resampling interval does not account for choosing the policy on these data.
