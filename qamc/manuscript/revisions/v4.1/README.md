# QAMC v4.1

[Paper](QAMC_Revised.pdf) · [Supplement S1](QAMC_Supplement_S1.pdf) · [Anonymous policy and prompts](QAMC_Policy.zip) · [Editable archive](QAMC_Revision_LaTeX.zip) · [Experiment notes](QAMC_Consistency.md)

*Know Me, Don't Become Me: Compiling Memory for Personalized Assistants* uses the v4.1 algorithm, the ACL review style and both original figures. The nine tables report matched and all-assignment comparisons, preference type, task outcomes and component effects. Figure 3 tests which record matters when prices change. Figure 4 tests two claims on the same drafts. A single draft can improve one person’s score without lowering the other’s. Separate recommendations can also beat every shared choice. The [replication](source/paired_confirm/DESIGN.md) uses the next 24 questions. [Cost accounting](source/paired_advice/COSTS.md) includes 24 plans and 72 writer calls on each side of the Full versus repeated Empty comparison. Figures 5 and 6 show the paired-history and withdrawal controls. The two-page supplement covers scoring, the policy and a worked example of the choice test. Five additional numerical breakdowns are available in [the analytical tables](source/tabulations.tex).

Edit [the LaTeX files](source/) in place. From that directory, run the [build and verification commands](source/README.md). The source archive has the same entry points. The original v4.1 package is preserved in Git at 3da22228. The current release incorporates completed Qwen splits, ratings on 199 eligible PersistBench tasks, the writer-budget control from f3966e03, the generation costs from 1741ff37 and the second study specified in d0ae1e88.

| File | SHA-256 |
|---|---|
| QAMC_Policy.zip | eaf9318f454ff86d3584afb000e17f12c9df735faa74cca61a7e2b00c359f6d5 |
| QAMC_Revised.pdf | 6727328317fa07e429d9542edeea6aee866eff956e5346d0d14c5cd2dc0c514b |
| QAMC_Supplement_S1.pdf | 9a6aa8f552c64e8444eade9231a66326089bf301f7269c69c9b6fe63fa7a6fd0 |
| QAMC_Revision_LaTeX.zip | cd009a7fbab0151b641569abcf3f85f6d72a5bf4d2e2aca9aad73144d2e1cfa2 |
| QAMC_Consistency.md | 3e6897daf8adf2047a784f988e1bf21505281dd33a353f25470b83ad1ec119d4 |

Files for the earlier expanded-evaluation workflow remain separate from the current source directory.
