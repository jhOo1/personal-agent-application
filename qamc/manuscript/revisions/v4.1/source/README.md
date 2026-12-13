# QAMC v4.1

Build the two documents from this directory with Tectonic. The anonymous manuscript uses the ACL review style with line numbers, both original v4.1 figures and a chart of the crossed input interventions.

~~~sh
python -B check_tables.py
python -B mechanism_evidence.py
tectonic main.tex
tectonic supplement.tex
~~~

The checker uses only the Python standard library (3.11 or newer). It verifies 658 entries in twelve tables against table_values.csv and checks column winners, ties, changes and repeated rows. The evidence module reconstructs the Qwen split totals, GPT-4.1 matched panels, PersistBench outcomes, paired ablation and two-history analysis. Table 9 retains summary statistics for the GLM panels. The files protocol.md and consistency_zh.md document comparisons and author checks.

The matched.py and coverage_bounds.py scripts reconstruct the route-specific letter comparisons using anonymized draw outcomes in matched.json. The first script matches letters by round and the second bounds all unobserved outcomes on each route. The panels.py script checks Table 12 from panels.json, including its 57-profile comparison. The paired.py script reconstructs the controlled change in the selector from results.json. The separate QAMC_Policy.zip archive contains the executable policy and its prompts.

The mechanism script reproduces Figure 5 and the within-question assignment distribution from mechanism_compact.json. For each of 20 questions it records four anonymous profiles with a visibility mask and three counts of source references on each side of projection. For the crossed study it includes the grades for the four interventions on packets that changed. For the access study it includes the two grades per writer condition on the first three profiles of the 19 screened questions. The script documents field order and grader order.

The separate withdrawal_grades.json file covers every projected input in the 47 paired questions. It gives the zero-based indices removed from the profile, reference counts by channel, and the original-user suitability of the unrestricted and records-only variants. The joint variant is the writer arm of paired_grades.json. Its visible field lists zero-based indices passed to the writer. The evidence checker links the rows, checks all three conditions and reproduces the paired bootstrap intervals.

For the all-assignment panel of Table 1, gpt_status.json follows the exact row and method order of gpt_panel.json. Each character denotes a graded response (G), invalid generation (I) or pending outcome (P). The checker computes both endpoint bounds and each coverage count directly.

The Qwen data contain counts per split and grades for three complete replacement splits. In gpt_panel.json each row gives split, position count, QAMC status and method scores. The order of methods and metrics is given in evidence.py. In ablation_pairs.json each entry gives split, position count, changed control (0 for neither, 1 for veto, 2 for projection) and three score vectors in the order shown in Table 5. Each vector gives correct positions, whole-answer correctness, holistic severity and the five error ratings. The PersistBench arrays report original and supplemental ratings in the order of Table 3. The two-history file contains anonymized grades.

For Section 4.1 run `python -B shared.py`. It reconstructs each grader's 47 pairs, then compares the changes for the two users with the exclusivity of the answer. The access test uses `frontier.py` to count all assignments at fixed openings per question. It includes the two recovered GLM grades in the primary analysis and repeats it without the affected questions.

`controls.py` checks the fixed-writer comparison in Table 4, question-level bootstrap intervals and reciprocal exchanges. `reuse.py` reconstructs the shared-answer subset from the anonymity-preserving mask. `analyze_grid.py` regenerates 16 menus from grid.py and checks each decision against its answer key in decisions.json. The offline reports use their adjacent data. Options for verifying original sources are intended for the full project tree.

For Figure 3 run python -B joint_choice.py and python -B disagreement.py. Each of 47 questions has two histories and four possible drafts, with identical drafts sharing the same rating for each history. The primary pool combines the withdrawn and deployed conditions. The script openings.py tests the access criterion against enumeration. For both menu panels run python -B score.py. It verifies the stored decisions under original prices and under the one-yuan change, then checks the choices against the deterministic key. The first seven inputs share a plan within a question and price. Figure 4 counts pairs delivered correctly, independent of the hindsight comparison. The table checker also verifies 34 plotted values in Figures 3 and 4.
