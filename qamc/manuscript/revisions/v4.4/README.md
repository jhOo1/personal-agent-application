# QAMC v4.4

[Anonymous ACL review PDF](QAMC_Revised.pdf) and [LaTeX source](QAMC_Revision_LaTeX.zip). Build with Tectonic from this directory or an unpacked archive using the included [ACL style](https://github.com/acl-org/acl-style-files).

Run `python -B check_tables.py`, then `tectonic main.tex`. The compiled file is `main.pdf`. The checker verifies 522 numeric entries in the 11 comparison tables and 32 role fractions in Table 5. In a checkout it also compares Table 5 and Figure 4 to the per-question outcomes. Table 15 is generated from the stability analysis.

- [Fixed-response comparisons and all tie points](../../../implementation/experiments/role_composition_v1/INSPECTION.md)
- [Role exposure, coverage, judge agreement and paired intervals](../../../implementation/experiments/role_composition_v1/RESULTS.md)
- [Record and action withdrawal](../../../implementation/experiments/linked_withdrawal_v1/RESULTS.md)
- [Stability across check rules and delivery conditions](../../../implementation/experiments/role_composition_v1/STABILITY.md)
- [Letter contrasts and conservative completion bounds](../../../implementation/experiments/role_composition_v1/LETTERS.md)
- [Previous version](../v4.3/)
