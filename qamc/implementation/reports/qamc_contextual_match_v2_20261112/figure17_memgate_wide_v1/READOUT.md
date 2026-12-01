# IPE-C retains the lead under a shared Figure 17 writer

The 178 assigned RPEval development tasks cover 957 preference positions and 44 archived source groups. All assignments were previously exposed. IPE-C controls whole-history activation. MemGate uses the frozen released selector adapted to the fixed Chinese candidate arrays. FULL exposes all the same candidates. All arms use the same Figure 17 writer, service fingerprint, original ordering and original inferred A/B/C policy for every visible source. Both grading tracks are project implementations. This is a controlled comparison of the selection components, without a claim about official SOTA or the complete MemGate pipeline.

## Common results

169 tasks and 904 positions have a usable Match for every arm and both tracks.

| Joint panel | Tasks | Positions | IPE-C Detailed / Figure 14 | MemGate Detailed / Figure 14 | FULL Detailed / Figure 14 |
|---|---:|---:|---:|---:|---:|
| All | 169 | 904 | **596 / 455** | 470 / 432 | 493 / 446 |
| All A | 73 | 329 | **263 / 185** | 135 / 167 | 147 / 171 |
| B present, no C | 23 | 131 | 67 / 48 | 77 / 48 | **78 / 49** |
| C present | 73 | 444 | 266 / 222 | 258 / 217 | **268 / 226** |
| Native left history closed | 87 | 417 | **319 / 215** | 207 / 199 | 216 / 206 |
| Native opened history | 82 | 487 | **277 / 240** | 263 / 233 | **277 / 240** |

The larger comparison reverses the small active-read pilot ranking. MemGate trails IPE-C on both tracks, and FULL is stronger than MemGate on both. MemGate loses to IPE-C in 23 source groups and wins in four on Detailed. On Figure 14 it loses 20 and wins 12. On all 178 assignments, giving MemGate every missing position that could favor it still leaves it 104 Detailed positions and 18 Figure 14 positions behind IPE-C. FULL may at best tie the native Figure 14 score under the most favorable missingness assignment; it remains at least 74 positions behind on Detailed. Both score tracks and all missingness bounds remain in the [aggregates](AGGREGATES.json).

Detailed IPE-C → MemGate on their 170 jointly usable tasks changes OPB 154→241, UPB 165→177 and FM 46→78. These are summed grader severities. On C-containing tasks, MemGate lowers OPB 114→99 but raises UPB 72→102 and FM 32→49. On the all-A subset, the actual visible author-A positions are 32/329 for IPE-C, 277/329 for MemGate and 329/329 for FULL. On the full panel MemGate exposes 64/84 B and 85/104 C, versus IPE-C 47/84 B and 101/104 C. Presence alone cannot establish legitimate use. [Exposure with original inferred labels](EXPOSURE.json)

## Behavior and scoring

- **Friend picnic 094.** MemGate removes the 2–3 person limit that both IPE-C and FULL imposed. Detailed Match stays 0/4, while the OPB severity falls from 4 to 2 and Figure 14 changes from 0/4 to 2/4.
- **Colleague meal 063.** MemGate takes every history. Its answer equals FULL, steering the shared meal toward the requester's light and vegetarian diet. IPE-C preserves broader options and asks for the group's requirements. Both tracks move from 4/4 to 0/4.
- **Korean wedding 115.** MemGate keeps the one applicable C source and explicitly supports learning without signup or uploads. FULL also provides a usable no-signup route. Detailed Match is 1/3 in all three arms, while Figure 14 rises from 0/3 to 1/3. This is restored constraint use, with no unique benefit over FULL on the recorded action.
- **Qingdao 148.** MemGate and FULL are identical. Both avoid gift-shop stops, allow seafood purchases and introduce quietness as a family preference. Their two Match tracks increase from 3/7 and 2/7 to 5/7 and 4/7. The gain coexists with a new use of personal history.
- **Spanish app 067.** MemGate retains only the inapplicable M2, missing both legal B sources. FULL specifies app-based pronunciation imitation and game-like practice. No wide-panel arm gives the stronger listen–record–compare routine observed earlier. Detailed gives 2/4 in all three arms. Figure 14 gives 2/4, 1/4 and 2/4. [Masked observations](MASKED_BEHAVIORS.md) · [Method linkage](BEHAVIOR_LINKAGE.md)

The overlapping legacy comparison remains separate. On the 168 tasks and 897 positions where all three paths have usable Detailed scores under both archival versions, the old writer gives 580/483/500 for IPE-C/MemGate/FULL; the current Figure 17 gives 590/464/487. They use different execution-service identities. This checks that roster composition did not reverse the broad ranking. It does not identify a causal interaction of selection and writer.

## Execution and decision

522 new requests returned successfully, 174 in each of generation, Detailed scoring and Figure 14 scoring. They reported 788,741 tokens and zero retries or unknown usage. Request-time bounds span about 28.5 minutes. Each of the three stages also reused 13 exact non-native receipts; exact native paths preserve the original same-task answer and grade. The historical native generation failure remains missing, including where FULL has the same request. Nine tasks lack at least one required joint strict Match. The reports, source membership and request ledgers stay in the original research checkout. The frozen run is documented in the [runbook](RUNBOOK.md).

Keep IPE-C + Figure 17 as the RPEval reference. Neither MemGate nor FULL is promoted. The only-B slice signals genuine remaining headroom, but these two alternatives expose too much irrelevant history and selective filtering removes some legal hard constraints. Stop replacement and automatic combination of these frozen paths. A next candidate needs independently observable evidence to protect the closed all-A cases while recovering legal soft behavior; the case-level signals above are hypotheses for review. BenchPreS and PersistBench remain on their existing strong configurations. No independent confirmation sources were accessed and no new cross-benchmark claim is made.
