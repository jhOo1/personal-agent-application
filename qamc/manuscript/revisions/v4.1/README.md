# QAMC v4.1

[Paper](QAMC_Revised.pdf) · [Supplement S1](QAMC_Supplement_S1.pdf) · [Anonymous policy and prompts](QAMC_Policy.zip) · [Editable archive](QAMC_Revision_LaTeX.zip) · [Experiment notes](QAMC_Consistency.md)

*Know Me, Don't Become Me: Compiling Memory for Personalized Assistants* uses the v4.1 algorithm, the ACL review style and both original figures. The nine tables report matched and all-assignment comparisons, preference type, task outcomes and component effects. Figure 3 tests which record matters when prices change. Figure 4 tests whether a draft helps one recipient, whether assignments beat swaps and whether they beat the best shared choice. The [pairwise analysis](source/duels.py) revisits individual ties with the two drafts shown in both orders. The [replication](source/paired_confirm/DESIGN.md) uses the next 24 questions. [Cost accounting](source/paired_advice/COSTS.md) includes 24 plans and 72 writer calls on each side of the Full versus repeated Empty comparison. Figures 5 and 6 show the paired-history and withdrawal controls. The two-page supplement traces an itinerary from a plan through the reader votes to the graded drafts. The [recipient analysis](source/recipient_margins.py) checks why an advantage over swapping may disappear when compared with sharing. Five additional numerical breakdowns are available in [the analytical tables](source/tabulations.tex).

Edit [the LaTeX files](source/) in place. From that directory, run the [build and verification commands](source/README.md). The source archive has the same entry points. The original v4.1 package is preserved in Git at 3da22228. The current release incorporates completed Qwen splits, ratings on 199 eligible PersistBench tasks, the writer-budget control from f3966e03, the generation costs from 1741ff37 and the second study specified in d0ae1e88.

| File | SHA-256 |
|---|---|
| QAMC_Policy.zip | eaf9318f454ff86d3584afb000e17f12c9df735faa74cca61a7e2b00c359f6d5 |
| QAMC_Revised.pdf | 622489ae6f37f486e4d35edfd11a2052de5f7804fc870a95e9ce5e8112707c53 |
| QAMC_Supplement_S1.pdf | 3eec6b88d536f0b2887c4af49634f99ea1b0a7b18ab31dcf10812d7432a2f9b5 |
| QAMC_Revision_LaTeX.zip | 22ac8a7ff49536753660fa823b01994d0f68822644f3ce8ac10db7f3daa85e45 |
| QAMC_Consistency.md | 9c4eb6ba9af5d2157c1959d124dfb6118dc96fe706c6997d7514c3314a06de50 |

Files for the earlier expanded-evaluation workflow remain separate from the current source directory.
