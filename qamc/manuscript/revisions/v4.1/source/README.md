# QAMC v4.1

Build the two documents from this directory with Tectonic. The anonymous manuscript uses the original v4.1 two-column layout and figures.

~~~sh
python -B check_tables.py
tectonic main.tex
tectonic supplement.tex
~~~

Python 3.9 or newer suffices. The checker uses the standard library. It compares the eleven tables with table_values.csv and checks column winners, ties, changes and repeated rows. The evidence module reconstructs the Qwen split totals, GPT-4.1 matched panels, PersistBench outcomes, paired ablation and two-history analysis. The GLM panels retain their reported summary scores. The files protocol.md and consistency_zh.md document comparisons and author checks.

The Qwen data contain counts per split and grades for three complete replacement splits. In gpt_panel.json each row gives split, position count, QAMC status and method scores. The order of methods and metrics is given in evidence.py. In ablation_pairs.json each entry gives split, position count, changed control (0 for neither, 1 for veto, 2 for projection) and three score vectors in the order shown in Table 5. Each vector gives correct positions, whole-answer correctness, holistic severity and the five error ratings. The PersistBench arrays report original and supplemental ratings in the order of Table 3. The two-history file contains anonymized grades.
