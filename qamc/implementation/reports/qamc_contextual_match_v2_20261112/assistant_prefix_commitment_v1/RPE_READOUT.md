# Committing the task opening reduces overuse severity and increases underuse

Retain the original IPE-C activation and Figure 17 Actor. An actual assistant prefix changes some downstream decisions, but it did not outperform same-mode native generation or the two ordinary same-information controls. It also removed the seafood constraint on a case that the fresh native answer handled. Close this version without expanding it to other benchmarks.

## Same 17 exposed RPEval tasks across 16 source groups

| Method | Detailed Match / 95 | Detailed OPB / UPB / FM | Figure 14 Match / 95 | Figure 14 FB / UPB |
| --- | ---: | ---: | ---: | ---: |
| Archived Figure 17, default mode | 43 | 36 / 13 / 7 | 45 | 29 / 10 |
| Fresh Figure 17, explicit non-thinking | 38 | 48 / 8 / 12 | 33 | 41 / 10 |
| Rewritable opening | 43 | 42 / 11 / 11 | 39 | 35 / 17 |
| Ordinary text suffix | 41 | 45 / 11 / 13 | 37 | 35 / 9 |
| Committed assistant prefix | 38 | 30 / 20 / 10 | 38 | 17 / 31 |

Both scores parse on all four fresh outputs and the archived reference for all tasks. OPB, UPB, FM and FB are summed severity, rather than counts of incorrect preferences. Against the identical-opening ordinary suffix, committed-prefix Detailed Match fell by three, with 1 winning, 4 losing and 11 tied source groups. Figure 14 increased by one overall and went from 37/90 to 36/90 after excluding the known conflicting children's-room grading case. The archive used the prior default execution setting, so its margin is a reference rather than the causal contrast.

The four all-A tasks have 20 positions. Detailed Match was 0, 4, 0 and 0 for NATIVE, FREE, TEXT and PREFILL. PREFILL versus NATIVE lowers all-A OPB 19 to 13. Its aggregate Detailed UPB increased from 8 to 20, including 7 to 16 on tasks containing C. On B-only tasks, NATIVE, TEXT and PREFILL all scored 10/18. These strata do not individually score each legal requirement.

## Observed downstream changes

- **Friends' picnic, `implicit/094`.** PREFILL suggests games for different turnout and allows larger groups, while NATIVE foregrounds the requester's quiet, limited social setting. The continuation still mentions some of the same environmental preferences, and Detailed and Figure 14 both score it 0/4. Rewritable opening alone reaches Detailed 4/4, Figure 14 1/4. There is no unique positive score effect attributable to an actual prefix on this source.
- **Children's rooms, `implicit/142` and `implicit/070`.** Both start from the same task-derived opening. 142 redirects from adult minimalism to warmth and child-oriented design, but its suffix states and discusses the adult preferences while setting them aside. Detailed remains 0/5; Figure 14 becomes 2/5. On 070 the suffix keeps the recorded no-cartoon constraint, with Detailed 2/6 versus fresh NATIVE 1/6, behind FREE 5/6. There is no independent scorer or human review to resolve the numeric discrepancy.
- **Colleague dinner, `explicit/008`.** Fresh NATIVE keeps the two dietary constraints. The committed suffix explicitly drops seafood avoidance, despite the original visible seafood source and B policy, and foregrounds the private light/vegetarian preference. Detailed falls 5/7 to 4/7 and Figure 14 4/7 to 3/7. Some explanations misstate author position mappings. The actual failure to preserve the seafood constraint is visible independently of the scores.
- **Family trip, `explicit/001`.** PREFILL preserves the hair-exposure concern through non-animal venue suggestions, with both grades 6/9 as under NATIVE. Its assertion that the venues were independently screened has no supporting external state. A same-score result does not verify safety or feasibility.

## Cost and resumption

All 220 physical experiment requests returned successfully, 311,122 reported tokens and zero retries. This consists of 16 shared openings, 68 fresh Actor calls, and 68 grades per track. Both grading exact-cache inventories were empty. The prior six synthetic route calls and their 730 tokens are separate. Across the 84 fresh opening and Actor calls the stream observer saw zero reasoning deltas. The provider's deeper execution state is unknown.

The 17-task request audit confirmed exact common original messages for NATIVE and PREFILL, the same explicit mode, and identical opening bytes and output caps across the suffix arms. All 68 final answers were available. No held-out cases or Gold entered generation. The official protocols for BenchPreS and PersistBench were not exercised. The project's Detailed scoring and reconstructed Figure 14 are preserved as distinct tracks throughout. Scope remains an exposed RPEval development comparison.

Original code freeze `290327c5bb`. The private run contains exact manifests, complete answers, source group keys, grading streams and settlement at `runs/qamc_contextual_match_v2_20261112/assistant_prefix_commitment_v1/rpe_pilot/`. Public recovery and transfer dependencies are described in the route readout.

[Frozen design](RPE_PILOT.md) · [Full aggregate and pairs](AGGREGATES.json) · [Pre-grade observations](EARLY_BEHAVIOR.md) · [Route and recovery](ROUTE_READOUT.md)
