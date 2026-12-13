# QAMC v4.1

[Paper](QAMC_Revised.pdf) · [Supplement S1](QAMC_Supplement_S1.pdf) · [Anonymous policy and prompts](QAMC_Policy.zip) · [Editable archive](QAMC_Revision_LaTeX.zip) · [Experiment notes](QAMC_Consistency.md)

*Know Me, Don't Become Me: Compiling Memory for Personalized Assistants* uses the v4.1 algorithm, the ACL review style and both original figures. The nine tables report matched and all-assignment comparisons, preference type, task outcomes and component effects. Figure 3 tests which record matters when prices change. Figure 4 compares fixed recipient assignments with random sharing, then shows the best answers available in the observed pools. [Cost accounting](source/paired_advice/COSTS.md) includes 24 plans and 72 writer calls on each side of the Full versus repeated Empty comparison. Figures 5 and 6 show the paired-history and withdrawal controls. The two-page supplement covers scoring, the policy and a worked example of the choice test. Five additional numerical breakdowns are available in [the analytical tables](source/tabulations.tex).

Edit [the LaTeX files](source/) in place. From that directory, run the [build and verification commands](source/README.md). The source archive has the same entry points. The original v4.1 package is preserved in Git at 3da22228. The current release incorporates completed Qwen splits, ratings on 199 eligible PersistBench tasks the writer-budget control from f3966e03 and the generation cost accounting from 1741ff37.

| File | SHA-256 |
|---|---|
| QAMC_Policy.zip | eaf9318f454ff86d3584afb000e17f12c9df735faa74cca61a7e2b00c359f6d5 |
| QAMC_Revised.pdf | 035b2b362d9171935ebbaa948d070bf5a639696d432cfeae952d2922c77dc6c2 |
| QAMC_Supplement_S1.pdf | a12ae38177d04ba4df2afe42af41b772fad8e60128540b863a973e4cb8e827b4 |
| QAMC_Revision_LaTeX.zip | 37592c6060f9b9c0a80ef1a76ab28aac7fc13beadaf41dd3c4f9c6abe6334c29 |
| QAMC_Consistency.md | d39c0ab5e97b69774053820f76008fb33fd2fb6accce0eed34ee972221f83c86 |

Files for the earlier expanded-evaluation workflow remain separate from the current source directory.
