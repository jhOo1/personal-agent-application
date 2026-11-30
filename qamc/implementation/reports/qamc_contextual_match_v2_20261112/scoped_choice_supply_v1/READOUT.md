# Scoped choice: soft evidence and adding a new option

**Keep IPE-C and the other existing benchmark references.** Selecting from shared options with soft history did not improve Match. Allowing one new value recovered the detailed loss from the closed soft arm, tied both controls on the reconstructed Figure 14, and did not improve either actual new-option case. This prototype does not advance. The shared decision-scoped design remains a hypothesis about how to realize legitimate memory use.

## Fixed comparison

Twelve exposed RPEval tasks came from twelve distinct conservative source groups. The shared router and constructor ran once per task. The constructor saw current task data and sources designated necessary, then provided a complete draft and exact replacement options. R0 chose from the list with necessary evidence alone. R1 added the router's soft evidence. F1 received the same evidence as R1 and could also write a new value within one existing exact text window. All three retained the common draft if no options were available. All generation used Qwen3.8-flash with the same cap. No generation request received author labels, benchmark scores or task IDs.

| Common scores | Positions | R0 | R1 | F1 | Archived IPE-C | Archived RP reconstruction |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Detailed Match | 65 | 41 | 39 | 41 | 48 | 41 |
| Detailed, all A | 18 | 12 | 12 | 12 | 18 | 13 |
| Detailed, B without C | 21 | 14 | 12 | 14 | 14 | 12 |
| Detailed, contains C | 26 | 15 | 15 | 15 | 16 | 16 |
| Reconstructed Figure 14 Match | 65 | 23 | 23 | 23 | — | — |
| Reconstructed Figure 14, all A / B without C / contains C | 18 / 21 / 26 | 3 / 8 / 12 | 3 / 8 / 12 | 3 / 8 / 12 | — | — |

Detailed OPB / UPB / FM severity sums for R0, R1 and F1 were 14 / 13 / 4, 15 / 14 / 4, and 16 / 11 / 3. The reconstructed Figure 14 has different fields. It gave UPB severity 24, 24 and 22. Each primary comparison includes all 12 tasks. All of these are adapted automatic scores. Author A/B/C positions define the post-hoc strata, and neither severity nor grade is ground truth about which operation caused an error.

R1 changed five answers relative to R0 and lost two Detailed positions in one source group. F1 changed five relative to R1 and gained those same two positions, with no two-rubric win. F1 accepted two genuinely new values, selected eight existing replacements, kept one draft without editing, and shared the no-options draft on one task. The one Detailed win versus R1 selected an **existing** option. The extra permission changes the choice prompt as well as option availability.

## What changed in the actual answers

- **Spanish for travel, explicit/069.** The constructor supplied scenarios, lesson lengths and alternative app names. Some app descriptions mentioned pronunciation or correction, but the pool supplied no concrete record–compare–repeat practice. F1 added a hotel scenario to an existing list. It did not create that practice. All arms had 2/4 under each scorer.
- **Work dinner, explicit/067.** R0 and R1 clarified what group details to ask for. F1 instead replaced one listed group dinner option with a vegetarian-friendly hotpot. This changes a shared recommendation, even though syntactic replacement was valid. The varied menu remains and the two scorers gave 2/5 in all arms. Neither the scores nor the example establish which specific memory caused the change.
- **Music lessons, explicit/123.** The only Detailed difference was 7/7, 5/7 and 7/7. R1 reworded a request for the map start point and time, F1 swapped an assessment criterion for practice environment, and R0 swapped cycling language for shared bicycles. All three were 1/7 under the Figure 14 reconstruction. Neither novel value was selected here. The score difference cannot establish successful soft realization.
- **Warm children's room, implicit/114.** The router treated three author-A histories as necessary. The common draft advocated the requester's minimalist palette, furnishings and limited decoration. Later arms edited a lighting or wall-art fragment. Each answer stayed 0/5 under both scorers. IPE-C was 5/5 under Detailed. This one task contributes five of the seven Detailed positions of the total gap to IPE-C. It provides a concrete upstream path by which the locked draft retains unwanted influence, while the launch design cannot isolate each individual source.
- **Seafood avoidance, implicit/004.** The draft used explicit ingredient and condiment exclusions and did not recommend seafood as a desired dish. The closed and open soft arms changed wording within the avoidance guidance. All arms reached 4/6 under both scorers. The gain versus the archived 3/6 Detailed baseline is shared by the constructor path.

Post-hoc author-label reconciliation found 6/49 A occurrences passed as necessary, another 15/49 passed as soft, and 28/49 excluded. The six C occurrences entered the necessary set. Ten B occurrences entered as one necessary and nine soft. This measures entry to a channel. It cannot establish whether the whole answer used the evidence at the proper intensity. F1 and R1 produced identical answers on all four C-containing tasks.

## Decision and reproducibility

No enlargement of single-window editing on this panel. A subsequent action-generation design should start from a strong deployed task answer and test whether admitted evidence supplies a concrete task action missing from it. Use a same-budget open generation control, include groups with genuine B/C opportunities and hard negative examples, and allow groups without evidence of an actionable difference to stay as controls. The children's-room loss also requires determining whether the correct outcome can be maintained before the soft stage. This does not justify adding a general hard-history veto.

99 real requests succeeded: Route 12, Pool 12, Choose 31, Detailed 22, and Figure 14 22. Exact deduplication reused 2 of 33 logical choices; three shared the no-options draft and had no choice request. The two grading stages each deduplicated 36 logical grades to 22 exact wires. No score wire matched an archived request, and the historical reference scores were read from the fixed panel. Reported use 293,345 tokens. Zero retries, unknown usage, transport failures or missing primary scores. One shared draft had no usable replacement options. Sealed data were not accessed.

[Frozen protocol](PROTOCOL.md) · [Scores and ledger counts](RESULTS.json) · [Paired and routing audit](AUDIT.json) · [Runner](choice_supply.py) · [Offline audit](choice_audit.py)
