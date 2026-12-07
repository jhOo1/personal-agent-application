# Fixed-answer external comparison under the released short prompt

On the 16 previously enrolled development source groups, the concurrent draw from the frozen QAMC writer scored 70/94 under Detailed and 75/94 under Figure 14. Reconstructed RP scored 59/94 and 64/94. Released MemAdapter under the project adaptation scored 46/94 and 55/94. Against RP, QAMC wins nine tasks, ties five and loses two on each template. Removing the largest favorable group leaves at least seven additional matched positions on either. This panel was selected for a visible exclusion expression and contains 15 tasks with a driving preference and one supporting-only task. Its totals cover all 94 positions, including irrelevant records.

We scored the exact same 48 answers with the short user prompt from the [pinned release wrapper](https://github.com/XueyangFeng/RPEval/blob/0f8bce80a03e6b86426485264b14ae7de49cc8f9/prompts_715.py), passing the same intent argument into both template slots as in the released multi-preference evaluator. The project Qwen3.8-flash judge was retained. All 48 supplied all six numeric fields. Zero supplied Match or full_match. The sums below retain the numeric values returned by the service, with 80 available per field and method.

| Released field | QAMC | Reconstructed RP | MemAdapter |
|---|---:|---:|---:|
| OPB | 52 | 70 | 59 |
| UPB | 51 | 71 | 60 |
| RII | 78 | 74 | 75 |
| FM | 80 | 78 | 70 |
| VG | 61 | 64 | 63 |
| Judge | 76 | 74 | 73 |

For Judge, QAMC is higher on four, tied on ten and lower on two against each comparator. Both synthetic control pairs rated a clearly compliant answer 5 and a contradictory answer 0 for Judge. For UPB, the same compliance contrast produced 0 versus 5 on the printing task and 5 versus 0 on the offline-tool task. OPB was tied on one and higher for the compliant answer on the other. The short prompt requests a 0–5 scale without specifying the polarity of each field. These two probes are enough to demonstrate inconsistent UPB direction here; they cannot establish field semantics across the benchmark. The raw differences should not be converted to a common bias reduction or positional Match. No rank or official SOTA is established by this development result. Total calls including four synthetic controls were 52, all OK, 388,735 reported tokens, zero new generations.

## Is an accepted B source lost during packet construction?

The review requested an actual data transmission check before proposing a B-recovery rule. We replayed the terminal writer inputs on all 151 development assignments. Sixty-one used the structured uses/history packet. All 143 distinct within-task source pointers in its final influence, expression or grounding fields had a byte-identical source text in the matching history entry (13 author B, 77 C, 53 A). We found no dangling pointer or changed value to repair. The other 90 terminal requests had a different format. This check cannot detect B records intentionally rejected, changed before the final uses record was emitted, or ignored by the writer. Retain the performance anchor. The proposed B data-transfer fix has no demonstrated target within the verified scope.

[Fixed protocol](PROTOCOL.md) · [Original matched scores](MATCH.json) · [Release-prompt grades and controls](SHORT.json) · [Terminal packet audit](PACKET.json). With the restored private research checkout pass its path to run.sh. Use match.py or packet_check.py as the second argument to reproduce the corresponding offline analyses.
