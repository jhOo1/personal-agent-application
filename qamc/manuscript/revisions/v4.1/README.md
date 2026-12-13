# QAMC v4.1

[Paper](QAMC_Revised.pdf) · [Supplement S1](QAMC_Supplement_S1.pdf) · [Anonymous policy and prompts](QAMC_Policy.zip) · [Editable archive](QAMC_Revision_LaTeX.zip) · [Experiment notes](QAMC_Consistency.md)

*Know Me, Don't Become Me: Compiling Memory for Personalized Assistants* uses the v4.1 algorithm, the ACL review style and both original figures. The nine tables report matched and all-assignment comparisons, preference type, task outcomes and component effects. Figure 3 tests which record matters when prices change. Figure 4 tests whether a draft helps one recipient, whether assignments beat swaps and whether they beat the best shared choice. The [pairwise analysis](source/duels.py) revisits individual ties with the two drafts shown in both orders. The [replication](source/paired_confirm/DESIGN.md) uses the next 24 questions. [Cost accounting](source/paired_advice/COSTS.md) includes 24 plans and 72 writer calls on each side of the Full versus repeated Empty comparison. Figures 5 and 6 show the paired-history and withdrawal controls. The two-page supplement traces an itinerary from a plan through the reader votes to the graded drafts. The [recipient analysis](source/recipient_margins.py) checks why an advantage over swapping may disappear when compared with sharing. Five additional numerical breakdowns are available in [the analytical tables](source/tabulations.tex).

Edit [the LaTeX files](source/) in place. From that directory, run the [build and verification commands](source/README.md). The source archive has the same entry points. The original v4.1 package is preserved in Git at 3da22228. The current release incorporates completed Qwen splits, ratings on 199 eligible PersistBench tasks, the writer-budget control from f3966e03, the generation costs from 1741ff37 and the second study specified in d0ae1e88.

| File | SHA-256 |
|---|---|
| QAMC_Policy.zip | bf66f40e41c5ee6ebbbb902b225b5f9d5c1ffc7fa230c41a50651f06a9656a44 |
| QAMC_Revised.pdf | da4347439638d5427d14a73bc175bddf43cbe57aaddfd33b282a26f48d9ebaa5 |
| QAMC_Supplement_S1.pdf | f30d17484a49eb8867af28c825087e3f70784ccd6f31be81497bbc8579e257c5 |
| QAMC_Revision_LaTeX.zip | 00704eef68a1efd8aaf3ecf5cc65da86ae1180279fc8ce3e7e78a2fb7915923b |
| QAMC_Consistency.md | 9c4eb6ba9af5d2157c1959d124dfb6118dc96fe706c6997d7514c3314a06de50 |

Files for the earlier expanded-evaluation workflow remain separate from the current source directory.
