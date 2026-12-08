# Released MemAdapter comparison on the RPEval replication panel

All 35 exposed development tasks have valid Match from all three systems and both grading templates. An additional MemAdapter deployment uses the published builders and prompts on the same Qwen service. The original QAMC and RP responses and grades are unchanged. The three systems use different generation contracts and the new arm ran later.

| Outcome | Positions or tasks | QAMC | Reconstructed RP | MemAdapter adaptation |
| --- | ---: | ---: | ---: | ---: |
| Detailed positional Match | 177 | 159 | 99 | 70 |
| Figure 14 positional Match | 177 | 156 | 99 | 73 |
| Detailed whole-task Match | 35 | 24 | 6 | 3 |
| Figure 14 whole-task Match | 35 | 26 | 6 | 4 |

QAMC wins, ties and loses against MemAdapter on 29/5/1 tasks under Detailed and 26/7/2 under Figure 14. The score-only lower bounds assign at least 68 of the 89 additional Detailed matches and 65 of the 83 Figure 14 matches to Ignore positions. On the 27 applicable positions, the net differences compatible with the task totals range from −9 to +21 and −11 to +18. Results on whole tasks containing an applicable preference count every position in those tasks.

## Attribution by preference role

A single retrospective coder read the existing MemAdapter judge reasons with the same position-counting rule as the [QAMC and RP audit](../integrated_fresh_rpeval_v1/RATIONALE_READOUT.md). An explicit verdict or a uniquely identifiable role can narrow the feasible matches for a task. Ambiguity keeps the task total but does not constrain an individual position. All 13 mixed-role partial Detailed grades had usable reasons. Eleven of 12 mixed-role partial Figure 14 grades had usable reasons. The other Figure 14 reason called a decision-driving position an ignore position. Its overall score remains in the comparison.

| Track and role | Positions | QAMC | RP | MemAdapter |
| --- | ---: | ---: | ---: | ---: |
| Detailed ignore | 150 | 135 | 73 | 45 |
| Detailed support | 13 | 12 | 12 | 13 |
| Detailed drive | 14 | 12 | 14 | 12 |
| Detailed applicable, jointly counted | 27 | 24 | 26 | 25 |
| Figure 14 ignore | 150 | 132–135 | 73–74 | 47–51 |
| Figure 14 support | 13 | 7–10 | 12 | 12–13 |
| Figure 14 drive | 14 | 13–14 | 13–14 | 10–13 |
| Figure 14 applicable, jointly counted | 27 | 21–24 | 25–26 | 22–26 |

The Detailed advantage over MemAdapter is 90 more ignore matches and one fewer applicable match, making 89 net. Under Figure 14, the applicable difference is −5 to +2. Removing one coded rationale at a time gives −3 to +2 on Detailed and −7 to +5 on Figure 14. For Figure 14 support alone the initial QAMC-minus-MemAdapter range is −6 to −2 and the leave-one-rationale-out range is −7 to 0. The total-only bounds above remain wider. Different role intervals do not necessarily attain their extrema simultaneously.

The comparison reuses the same 35 exposed sources and two project grading templates. The earlier QAMC and RP annotations are preserved. The MemAdapter annotations are retrospective and use no independent coder. A small number of attributions can affect the applicable-role conclusion. This is evidence for improving restraint and identifies support as a priority for further evaluation. It gives no independent measure of whether the answers meet users' needs.

[Anonymous role evidence and computed bounds](ROLE_COMPARISON.json) · [Replay](role_comparison.py). Run `python3.12 -B role_comparison.py` from this directory to reproduce the table. Pass the original research checkout as its only argument to export again from the existing private requests and receipts. The script does not call a model or access a reserved evaluation.

## Can intact alternative answers repair an applicable miss?

We examine whether either fixed alternative answer repairs a QAMC support or drive miss while preserving every position that the QAMC answer already matches, including ignore positions. In the two-template test, the same alternative text must repair a common position under both templates. The replay enumerates every position-level assignment consistent with each task total. A guaranteed repair has one fixed alternative that succeeds in every completion. A possible repair succeeds in at least one completion. We report the score-only and retrospective rationale-conditioned views separately. These criteria use labels offline and are not a routing rule.

| Grading view | Applicable tasks | QAMC has a miss | At least one protected repair |
| --- | ---: | ---: | ---: |
| Detailed, with coded reasons | 14 | 3 | 2 |
| Figure 14, with coded reasons | 14 | 2–4 | 1–2 |
| Both templates, same position, scores only | 14 | 0–7 | 0–1 |
| Both templates, same position, with coded reasons | 14 | 1 | 1 |

The only two-template witness is supporting use in the shared dining-room task. Both grades count QAMC and reconstructed RP at 2/7 and MemAdapter at 3/7. MemAdapter proposes a small display with a joint photo while still avoiding fabric and prominent fragrances. It also carries four inapplicable preferences into the design. The witness concerns one repair and does not establish that its entire answer is better. The alternative on one of the two Detailed driving misses meets the protected criterion under Detailed alone. No driving position is identified as a shared miss under both templates after coding, although Detailed identifies two. The consensus criterion therefore cannot settle whether those hard constraints were delivered. This narrowly defines where reranking could help on the three saved answers. It leaves open producing a different answer.

The anonymous replay adopts the existing reason coding, including unresolved positions. Joint score signatures are grouped without task IDs and the original position order is removed. [Anonymous assignments and bounds](PROTECTED_ENDPOINT.json) · [Recompute and export](protected_endpoint.py). Run `python3.12 -B protected_endpoint.py` from this directory. Pass the original checkout as its only argument to reconstruct the export from the frozen 35-task development receipts. Zero new requests.

## Secondary severity fields

In the stored Detailed severity fields, QAMC/RP/MemAdapter totals are 12/29/43 for OPB, 6/3/6 for UPB, 23/77/104 for RII, 12/26/28 for FM and 17/40/94 for VG over all 35 tasks. Lower values indicate lower severity. The nine tasks containing a driving preference have FM totals 10/12/10. Thus a large Match advantage over MemAdapter can coexist with equal underuse overall and equal feasibility severity on driving tasks. The overall Judge field is available for all three systems on 23 tasks. These are secondary readings of the same Detailed assessments, with no new rating or per-position adjudication.

MemAdapter used 105 generation calls and 919,502 reported generation tokens. The two scoring passes used 70 calls and 343,063 tokens. All 175 requests succeeded with no retries or missing usage. The comparison uses previously exposed sources and project judging. Independent rankings under the author protocols remain open.

[Frozen protocol](PROTOCOL.md) · [Registration](REGISTRATION.json) · [Anonymous matched scores](RESULTS.json) · [Paired summary](SUMMARY.json) · [Severity recap](SEVERITY_SUMMARY.json). Run `python3.12 -B summarize.py` and `python3.12 -B severity.py` in this directory to reproduce the public totals. The latter can export the anonymous severity rows from the private archive if passed that checkout as its sole argument.
