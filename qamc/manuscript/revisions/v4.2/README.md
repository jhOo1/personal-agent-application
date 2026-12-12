# QAMC v4.2

Open [QAMC_Revised.pdf](QAMC_Revised.pdf) for the anonymous review manuscript, including its four appendices. The [source archive](QAMC_Revision_LaTeX.zip) is self-contained given a TeX distribution and uses the [ACL review style](https://github.com/acl-org/acl-style-files).

Run `python -B check_tables.py` and `tectonic main.tex` here or in the unpacked source archive. The compiled file is `main.pdf`. The checker validates the 11 numbered tables against the CSV and checks Figure 4 against its bundled counts. In a repository checkout it also checks the figure against individual [experimental outcomes](../../../implementation/experiments/linked_withdrawal_v1/RESULTS.md).

The separate regrading panel in Table 9 retains the two-grader comparison for Qwen responses and the reported regrading summaries for GPT-4.1. Tables 1 and 7 describe the main comparison. Earlier drafts and their standalone supplement remain in [v4.1](../v4.1/).
