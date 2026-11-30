# Does Figure 17 improve whole-answer completion?

Yes on the strict joint development sample. The improvement is concentrated in tasks where the fixed IPE-C routing decision had closed history. There is no whole-answer improvement that agrees across scorers on the open-history branch.

Use the same six-method, two-scorer complete-case intersection as the existing position-level comparison. It has 145 of 178 assigned tasks, 792 positions and 43 conservative source groups. An exact answer here matches every evaluated preference position. This statistic is reconstructed from each original Match count, with no new Judge and no change to the raw scores.

| Panel | Tasks | Figure 17 exact Detailed / Fig. 14 / both | Archived IPE-C | Reconstructed RP |
|---|---:|---:|---:|---:|
| All | 145 | 52 / 34 / 34 | 49 / 25 / 24 | 32 / 22 / 20 |
| History closed | 71 | 50 / 34 / 34 | 48 / 24 / 23 | 31 / 21 / 19 |
| History open | 74 | 2 / 0 / 0 | 1 / 1 / 1 | 1 / 1 / 1 |
| Contains C | 65 | 1 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |

“Both” counts tasks deemed exact by both scorers on the same saved answer. On the 145 tasks Figure 17 gains 7 Detailed positions against archived IPE-C. Tasks transitioning into or out of exact contribute +10, while those imperfect in both arms contribute −3. Under Figure 14 the corresponding decomposition is +45 = +41 +4. Against reconstructed RP it is +81 = +91 −10 and +28 = +42 −14. Retain the original position-level and missing-assignment estimates. These complete-case decompositions do not replace them.

The open-history result makes a practical requirement for the next stage: report how much added position credit corresponds to delivering all applicable decisions, especially on C-bearing tasks. A useful partial improvement still counts, with actual behavior checks to distinguish an overlooked part of the deliverable from Judge disagreement. Treat the near-zero exact rate as a limitation of the observed adapted scoring and final answers together. It does not identify which constraints were violated.

The replay joins all three settled waves and revalidates the original pair identities and denominators. It only exports aggregates. No new generation, regrading, score edits or sealed-data access.

[Position-level comparison](FINAL_READOUT.md) · [All exact counts and transition decompositions](WHOLE_ANSWER.json) · [Replay](whole_answer.py)
