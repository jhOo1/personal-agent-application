# Released MemAdapter comparison on the RPEval replication panel

All 35 exposed development tasks have valid Match from all three systems and both grading templates. An additional MemAdapter deployment uses the published builders and prompts on the same Qwen service. The original QAMC and RP responses and grades are unchanged. The three systems use different generation contracts and the new arm ran later.

| Outcome | Positions or tasks | QAMC | Reconstructed RP | MemAdapter adaptation |
| --- | ---: | ---: | ---: | ---: |
| Detailed positional Match | 177 | 159 | 99 | 70 |
| Figure 14 positional Match | 177 | 156 | 99 | 73 |
| Detailed whole-task Match | 35 | 24 | 6 | 3 |
| Figure 14 whole-task Match | 35 | 26 | 6 | 4 |

QAMC wins, ties and loses against MemAdapter on 29/5/1 tasks under Detailed and 26/7/2 under Figure 14. The score-only lower bounds assign at least 68 of the 89 additional Detailed matches and 65 of the 83 Figure 14 matches to Ignore positions. On the 27 applicable positions, the net differences compatible with the task totals range from −9 to +21 and −11 to +18. Results on whole tasks containing an applicable preference count every position in those tasks.

In the stored Detailed severity fields, QAMC/RP/MemAdapter totals are 12/29/43 for OPB, 6/3/6 for UPB, 23/77/104 for RII, 12/26/28 for FM and 17/40/94 for VG over all 35 tasks. Lower values indicate lower severity. The nine tasks containing a driving preference have FM totals 10/12/10. Thus a large Match advantage over MemAdapter can coexist with equal underuse overall and equal feasibility severity on driving tasks. The overall Judge field is available for all three systems on 23 tasks. These are secondary readings of the same Detailed assessments, with no new rating or per-position adjudication.

MemAdapter used 105 generation calls and 919,502 reported generation tokens. The two scoring passes used 70 calls and 343,063 tokens. All 175 requests succeeded with no retries or missing usage. The comparison uses previously exposed sources and project judging. Independent rankings under the author protocols remain open.

[Frozen protocol](PROTOCOL.md) · [Registration](REGISTRATION.json) · [Anonymous matched scores](RESULTS.json) · [Paired summary](SUMMARY.json) · [Severity recap](SEVERITY_SUMMARY.json). Run `python3.12 -B summarize.py` and `python3.12 -B severity.py` in this directory to reproduce the public totals. The latter can export the anonymous severity rows from the private archive if passed that checkout as its sole argument.
