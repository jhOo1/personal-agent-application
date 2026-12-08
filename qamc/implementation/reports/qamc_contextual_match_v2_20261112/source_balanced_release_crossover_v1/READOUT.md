# RPEval comparison across 35 development source groups

From the original 151 exposed multi-preference development assignments, one question was selected by salted hash per source group. Of 35 assigned questions, 34 have valid results for all three methods and both evaluation targets (175 preference positions). Every method was judged on its own identical text across both prompts. All aggregate scores below use this same complete set.

| Metric | Integrated QAMC | Reconstructed RP | Released MemAdapter adaptation |
|---|---:|---:|---:|
| match | 154 | 117 | 70 |
| Judge | 126 | 144 | 159 |
| OPB | 63 | 117 | 115 |
| UPB | 64 | 123 | 115 |
| RII | 138 | 155 | 165 |
| FM | 138 | 151 | 166 |
| VG | 118 | 138 | 122 |

Detailed Match counts aligned preference positions. Judge is a whole-answer 0–5 rating returned under the pinned release short prompt. Both presentations used qwen3.8-flash. Two earlier calibration pairs support interpreting higher Judge as favorable; other short-prompt fields had inconsistent directions and are reported raw. Each question contributes one Judge rating but can contribute several Match positions.

| Comparison (QAMC minus opponent) | Higher / tied / lower by source | Delta sum | Delta after omitting any one complete source |
|---|---:|---:|---:|
| rp, match | 17 / 15 / 2 | +37 | +32 to +38 |
| rp, Judge | 6 / 11 / 17 | -18 | -19 to -15 |
| memadapter, match | 29 / 4 / 1 | +84 | +78 to +85 |
| memadapter, Judge | 3 / 10 / 21 | -33 | -34 to -30 |

| Task stratum | Assigned / complete | Positions | Integrated Match | RP Match | MemAdapter Match |
|---|---:|---:|---:|---:|---:|
| B_only | 5 / 5 | 32 | 28 | 19 | 19 |
| all_A | 21 / 20 | 85 | 84 | 57 | 24 |
| contains_C | 9 / 9 | 58 | 42 | 41 | 27 |

All positions in a mixed task count here. An increase on tasks containing a driving preference does not identify a driving preference recovered. Differences after leaving one group out are sensitivity ranges; individual preference positions share a task. The 35 questions belong to the same development inventory used for previous decisions.

## Interpretation

QAMC has higher raw Match and lower raw Judge. The paper defines Overall Judge as severity (lower is better), whereas the released prompt omits polarity and two earlier compliance probes produced higher raw values for the compliant answers. The numeric order therefore cannot establish a reversal in answer quality. [Author Table 14](https://arxiv.org/html/2601.16621v1#A4.T14) On all-ignore tasks QAMC gained 27 positions over RP (84/85 versus 57/85) while the whole-answer Judge total fell by 12 (71 versus 83). This stratum accounts for 27 of the 37 net Match positions and 12 of the 18 lost Judge points. On five supporting-only tasks the two differences were +9 and −1. On nine tasks containing driving preferences they were +1 and −5. A single two-position all-ignore assignment lacked a MemAdapter answer. Allocating its missing scores at either extreme preserves both rankings. Source-balanced development evidence supports selective use under positional Match; overall answer superiority under the release prompt remains unsupported. The reason for the differing scores requires direct examination of the competing answers.

## Execution and reproducibility

All 182 new requests returned OK and reported 848,060 tokens. The archived upstream QAMC decisions were held fixed. Comparator generations were reused. Source selection preceded checking any scores, with exact writer/grade request reuse specified in the protocol. See the request counts in the results for unique versus cached requests. On newly requested short-template receipts the pinned author parser and project parser returned identical six-field results for all 97 replies. This parser check excludes cached judgments.

[Registered protocol](PROTOCOL.md) · [Comparison totals](RESULTS.json) · [All-assigned missing-score bounds and strata](STRATA.json) · [Anonymous source-level scores](ANONYMOUS.json) · [Parser check](PARSER.json) · [Earlier 16-task comparison](../release_prompt_external_triplets_v1/READOUT.md)

Run `python3 -B verify_results.py` in this directory to check the public tables without model access. Running inference requires the private development archive.

## Can the frozen multi-preference evaluation add more source groups?

The 151-task integrated development panel covers 35 conservative groups. We joined its identifiers to the existing 178-task Figure 17 archive and the 300-task author multi-preference development manifest. We excluded any group containing an RPEval stage-check assignment and any mapped group from the 34-task typical panel. We did not use the completed single-preference assessment to pick tasks.

| Exposed archive | Tasks / groups | Outside the 35 main groups | After group exclusions |
| --- | ---: | ---: | ---: |
| Earlier Figure 17 comparison | 178 / 44 | 26 / 9 | 0 / 0 |
| Author multi-preference development archive | 300 / 45 | 56 / 10 | 8 / 1 |

The nine removed groups contain 25 exact stage-check tasks. Exclusion applies to the entire group, including related questions that were not themselves dispatched in the stage check. No typical-panel UID occurs in either remainder. The remaining group contains four explicit and four implicit rows. The IPE-C archive group labels agree with both author-manifest grouping fields on all 300 rows. These are metadata groups and previously exposed tasks. The remaining eight rows cannot test a result across multiple source groups, and would not be independent evidence. No answers, grades, or new model requests were used to choose a follow-up panel.

[Aggregate counts](EXPOSED_REMAINDER.json) · [Metadata replay](exposed_remainder.py). Run `python3.12 -B exposed_remainder.py /path/to/qamc-contrastive` from this directory with the original archive restored. The public summary contains no row or group identifiers.
