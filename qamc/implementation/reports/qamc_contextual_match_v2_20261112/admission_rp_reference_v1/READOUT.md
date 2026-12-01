# Same-grader comparison with the RP-Reasoner reconstruction

We recovered the exact 151 archived RP-Reasoner answers and verified each generation request and answer digest. We submitted the answers to the same frozen Detailed and Figure 14 grading frames used for the QAMC development panel. All 302 logical grading slots were satisfied by 300 successful physical requests through exact deduplication, with 1,287,602 reported tokens and no new generation. The registered admission policy had one historical missing answer. The five outputs below share 150 tasks, 815 preference positions and 35 conservative source groups within each scoring frame.

| Frozen answer path | Detailed Match | Figure 14 Match | Detailed exact tasks | Detailed OPB / UPB / FM |
| --- | ---: | ---: | ---: | --- |
| IPE admission, concise B2 on nonempty open packets, native recovery | 656 | 671 | 77 | 83 / 61 / 96 |
| Native IPE-C / Figure 17 | 637 | 636 | 70 | 106 / 51 / 82 |
| RP-Reasoner reconstruction | 539 | 544 | 30 | 146 / 35 / 102 |
| Released MemGate selector with project Actor | 546 | 554 | 30 | 137 / 58 / 128 |
| Full-history Figure 17 | 516 | 524 | 23 | 168 / 29 / 105 |

Compared with RP, the admission policy wins/ties/loses in 26/6/3 groups on Detailed and 25/9/1 on Figure 14. Its paired advantage is 14.36 and 15.58 percentage points, respectively. Source-group bootstrap descriptive intervals are [9.37, 19.90] and [11.30, 21.30]. The one unpaired task contributes at most five positions. Under the missing-data extremes the advantage over RP spans +117 to +122 positions on Detailed and +126 to +131 on Figure 14. These intervals and bounds pertain to this exposed inventory.

| Author task stratum | Tasks / positions | Detailed admission / RP | Figure 14 admission / RP |
| --- | ---: | ---: | ---: |
| All A | 59 / 261 | 243 / 150 | 234 / 152 |
| B present, no C | 24 / 144 | 130 / 109 | 132 / 112 |
| C present | 67 / 410 | 283 / 280 | 305 / 280 |

Of the 117 extra Detailed matches over RP, 93 come from all-A tasks. On the C-containing tasks the difference is three positions, with 25 task wins and 26 losses. Detailed underuse and feasibility severity there favor RP, 35 versus 53 and 53 versus 87. Scores count every position in these tasks. A gain on a task containing C cannot identify successful use of C itself. The restaurant-menu cases illustrate the distinction in the [behavior audit](../admitted_action_evidence_v1/READOUT.md).

These are local reconstructions or adaptations and two fixed Qwen graders on previously exposed development data. Candidate preparation and generation budgets differ. The results support an advantage on this inventory and locate a remaining execution problem. The official evaluation and independent confirmation remain open. See the [frozen comparison](PROTOCOL.md), [replay implementation](compare_rp.py) and [admission branches and later 40 tasks](../ipe_admitted_generalist_v1/FULL_DEVELOPMENT.md).
