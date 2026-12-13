# QAMC v4.1

[Paper](QAMC_Revised.pdf) · [Supplement S1](QAMC_Supplement_S1.pdf) · [Anonymous policy and prompts](QAMC_Policy.zip) · [Editable archive](QAMC_Revision_LaTeX.zip) · [Experiment notes](QAMC_Consistency.md)

*Know Me, Don't Become Me: Compiling Memory for Personalized Assistants* uses the v4.1 algorithm, the ACL review style and both original figures. The nine tables report matched and all-assignment comparisons, preference type, task outcomes and component effects. Figure 3 tests which record matters when prices change. Figure 4 compares actual deliveries with choices from the original pool and repeated no-history drafts under matched writer budgets. Figures 5 and 6 show the paired-history and withdrawal controls. The two-page supplement covers scoring, the policy and a worked example of the choice test. Five additional numerical breakdowns are available in [the analytical tables](source/tabulations.tex).

Edit [the LaTeX files](source/) in place. From that directory, run the [build and verification commands](source/README.md). The source archive has the same entry points. The original v4.1 package is preserved in Git at 3da22228. The current release incorporates completed Qwen splits, ratings on 199 eligible PersistBench tasks and the writer-budget control from f3966e03.

| File | SHA-256 |
|---|---|
| QAMC_Policy.zip | eaf9318f454ff86d3584afb000e17f12c9df735faa74cca61a7e2b00c359f6d5 |
| QAMC_Revised.pdf | 7cbf5e8c29f0a53d53555a28915d7300751ed32ce5065a841d4530833519c8e2 |
| QAMC_Supplement_S1.pdf | a12ae38177d04ba4df2afe42af41b772fad8e60128540b863a973e4cb8e827b4 |
| QAMC_Revision_LaTeX.zip | 0619ba1ead2b05740be99648c74a3f5fcb25d5f962f28daac584f20fe2f73585 |
| QAMC_Consistency.md | a71394dd066f41fd0af74493ac20de8f7d5b23c48e3e6b7821da5874b8165cca |

Files for the earlier expanded-evaluation workflow remain separate from the current source directory.
