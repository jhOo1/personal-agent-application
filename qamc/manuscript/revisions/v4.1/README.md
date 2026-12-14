# QAMC v4.1

[Paper](QAMC_Revised.pdf) · [Supplement S1](QAMC_Supplement_S1.pdf) · [Anonymous policy and prompts](QAMC_Policy.zip) · [Editable archive](QAMC_Revision_LaTeX.zip) · [Experiment notes](QAMC_Consistency.md)

*Know Me, Don't Become Me: Compiling Memory for Personalized Assistants* uses the v4.1 algorithm, the ACL review style and both original figures. The ten tables report matched and all-assignment comparisons, preference type, task outcomes and component effects. Figure 3 shows a one-yuan price switch and a [16-menu comparison](source/contrast.py). Figure 4 tests whether a draft helps one recipient, whether assignments beat swaps and whether they beat the best shared choice. A [matched comparison](source/uses47.py) separates record choice from adding uses on 47 explicit multi-preference profiles. The [pairwise analysis](source/duels.py) revisits individual ties with the two drafts shown in both orders. A [direct test with Empty](source/third.py) checks whether each recipient prefers their own draft to all distinct alternatives. [Table 10](source/standing/action_table.py) reconstructs source and action accuracy from 200 NLSI dialogues. The [replication](source/paired_confirm/DESIGN.md) uses the next 24 questions. [Cost accounting](source/paired_advice/COSTS.md) includes 24 plans and 72 writer calls on each side of the Full versus repeated Empty comparison. Figures 5 and 6 show the paired-history and withdrawal controls. The two-page supplement traces an itinerary from a plan through the reader votes to the graded drafts. The [recipient analysis](source/recipient_margins.py) checks why an advantage over swapping may disappear when compared with sharing. Five additional numerical breakdowns are available in [the analytical tables](source/tabulations.tex).

Edit [the LaTeX files](source/) in place. From that directory, run the [build and verification commands](source/README.md). The source archive has the same entry points. The original v4.1 package is preserved in Git at 3da22228. The current release incorporates completed Qwen splits, ratings on 199 eligible PersistBench tasks, the writer-budget control from f3966e03, the generation costs from 1741ff37 and the second study specified in d0ae1e88.

| File | SHA-256 |
|---|---|
| QAMC_Policy.zip | 69a120f7f6425d5ec8855a135c01c4536fb359f836965549cc9bbe3300d66ac4 |
| QAMC_Revised.pdf | 40cddde719b85448e0886c546087e1db0e280556688c11d7e0293a84561c0874 |
| QAMC_Supplement_S1.pdf | 00b055e20ffda8a7796999ff7cd01e10c1725742650e06b71dbe9a46ea3d40d3 |
| QAMC_Revision_LaTeX.zip | f227bb49d2ef5832e6c07d1e80579d15ca4a24664e4454c03dff58ce42675d21 |
| QAMC_Consistency.md | 4385a4efb980756a954f8e0d1352d419a3f21d84734af141b26875da64a54000 |

Files for the earlier expanded-evaluation workflow remain separate from the current source directory.
