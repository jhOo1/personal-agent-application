# QAMC v4.1

[Paper](QAMC_Revised.pdf) · [Supplement S1](QAMC_Supplement_S1.pdf) · [Anonymous policy and prompts](QAMC_Policy.zip) · [Editable archive](QAMC_Revision_LaTeX.zip) · [Experiment notes](QAMC_Consistency.md)

*Know Me, Don't Become Me: Compiling Memory for Personalized Assistants* uses the v4.1 algorithm, the ACL review style and both original figures. The nine tables report matched and all-assignment comparisons, preference type, task outcomes and component effects. Figure 3 tests which record matters when prices change. Figure 4 tests two claims on the same drafts. A single draft can improve one person’s score without lowering the other’s. Separate recommendations can also beat every shared choice. The [replication](source/paired_confirm/DESIGN.md) uses the next 24 questions. [Cost accounting](source/paired_advice/COSTS.md) includes 24 plans and 72 writer calls on each side of the Full versus repeated Empty comparison. Figures 5 and 6 show the paired-history and withdrawal controls. The two-page supplement traces an itinerary from a plan through the reader votes to the graded drafts. The [recipient analysis](source/recipient_margins.py) checks why an advantage over swapping may disappear when compared with sharing. Five additional numerical breakdowns are available in [the analytical tables](source/tabulations.tex).

Edit [the LaTeX files](source/) in place. From that directory, run the [build and verification commands](source/README.md). The source archive has the same entry points. The original v4.1 package is preserved in Git at 3da22228. The current release incorporates completed Qwen splits, ratings on 199 eligible PersistBench tasks, the writer-budget control from f3966e03, the generation costs from 1741ff37 and the second study specified in d0ae1e88.

| File | SHA-256 |
|---|---|
| QAMC_Policy.zip | eaf9318f454ff86d3584afb000e17f12c9df735faa74cca61a7e2b00c359f6d5 |
| QAMC_Revised.pdf | 4041ee2681e622b52ee5c2fce12db24a03fab9c2c53195734b69cd7db7cd6881 |
| QAMC_Supplement_S1.pdf | 56ca5bbc6c328c97deb1bd713910e564a7dd73546e2e779b56a587f0e0342aef |
| QAMC_Revision_LaTeX.zip | 01b4365325a8307499984c482d5c0f710d4b059c1ccba5d3538511b5e338d865 |
| QAMC_Consistency.md | a6e4d5ff9c1a51c6b58bd6e135ca2587396448060a9689ab1f002138365d174c |

Files for the earlier expanded-evaluation workflow remain separate from the current source directory.
