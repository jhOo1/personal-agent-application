# QAMC v4.1

Build the two documents from this directory with Tectonic. The anonymous manuscript uses the ACL review style with line numbers, both original v4.1 figures and a chart of the crossed input interventions.

~~~sh
python -B check_tables.py
python -B mechanism_evidence.py
tectonic main.tex
tectonic supplement.tex
~~~

Python 3.9 or newer suffices. The checker uses the standard library. It compares the eleven tables with table_values.csv and checks column winners, ties, changes and repeated rows. The evidence module reconstructs the Qwen split totals, GPT-4.1 matched panels, PersistBench outcomes, paired ablation and two-history analysis. The GLM panels retain their reported summary scores. The files protocol.md and consistency_zh.md document comparisons and author checks.

The mechanism script reproduces Figure 3 and the within-question assignment distribution from mechanism_compact.json. For each of 20 questions it records four anonymous profiles with a visibility mask and three counts of source references on each side of projection. For the crossed study it includes the grades for the four interventions on packets that changed. For the access study it includes the two grades per writer condition on the first three profiles of the 19 screened questions. The script documents field order and grader order.

The separate withdrawal_grades.json file covers every projected input in the 47 paired questions. It gives the zero-based indices removed from the profile, reference counts by channel, and the original-user suitability of the unrestricted and records-only variants. The joint variant is the writer arm of paired_grades.json. The evidence checker links the rows, checks all three conditions and reproduces the paired bootstrap intervals.

The Qwen data contain counts per split and grades for three complete replacement splits. In gpt_panel.json each row gives split, position count, QAMC status and method scores. The order of methods and metrics is given in evidence.py. In ablation_pairs.json each entry gives split, position count, changed control (0 for neither, 1 for veto, 2 for projection) and three score vectors in the order shown in Table 5. Each vector gives correct positions, whole-answer correctness, holistic severity and the five error ratings. The PersistBench arrays report original and supplemental ratings in the order of Table 3. The two-history file contains anonymized grades.
