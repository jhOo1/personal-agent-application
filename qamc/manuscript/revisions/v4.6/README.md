# QAMC v4.6

[Anonymous method paper](QAMC_Revised.pdf) · [LaTeX archive](QAMC_Revision_LaTeX.zip) · [Previous draft](../v4.5/QAMC_Revised.pdf) · [Original v4.1 paper](../v4.1/QAMC_Revised.pdf)

The paper asks what a personal assistant's knowledge should change. The introduction and Figure 2 distinguish relevance from applicability, discovery from differentiation, and admission from realization. Section 5.2 compares the effect of changing an input with the suitability of an unchanged answer under another history. Its unit is a development pair. Several pairs share assignments, and the selected cases illustrate the distinction without estimating its prevalence.

The QAMC algorithm, original illustrations and Tables 1–11 match v4.1. All numerical tables and the algorithm box match v4.5. Table 9 uses the main Qwen evaluations and separately identified GLM-5.2 panels. Appendix E reports controlled probes on a different rubric.

## Build and verify

Run `python -B check_tables.py` and then `tectonic main.tex` from this directory or the unpacked archive. The build writes `main.pdf` with the included [ACL review style](https://github.com/acl-org/acl-style-files).

The checker validates the 522 numbers and column leaders in Tables 1–11, Table 12, the paired counts, and Figures 3 and 4. In a repository checkout it also reads the archived per-request grades and cross-checks the case counts in Section 5.2. To check the public role counts supply the pinned RPEval source ZIP to `python -B check_tables.py --release path/to/rp.zip`.

## Evidence in the repository

- [Fixed-writer study and cross-history judgments](../../../implementation/reports/qamc_contextual_match_v2_20261112/b2_diet_query_specialist_replay_v1/CROSSED_EXPOSURE.md)
- [Assignment reuse and source groups](../../../implementation/reports/qamc_contextual_match_v2_20261112/b2_diet_query_specialist_replay_v1/WITHDRAWAL_WITNESS_SOURCES.json)
- [RPEval release and sampling procedure](../../../implementation/experiments/linked_withdrawal_v1/README.md)
- [Qwen five-system grades](../../../implementation/reports/qamc_contextual_match_v2_20261112/rpeval_release_five_v1/ANONYMOUS.json)
- [GPT-4.1 five-system grades](../../../implementation/reports/qamc_contextual_match_v2_20261112/rpeval_gpt41_five_release_v1/SCORES.json)
- [Paired Qwen component ablations](../../../implementation/reports/qamc_contextual_match_v2_20261112/rpeval_qwen_release_components_v1/READOUT.md)
- [Joint letter success by round](../../../implementation/experiments/role_composition_v1/LETTERS.md)
- [Record exposure by role](../../../implementation/experiments/role_composition_v1/RESULTS.md)
- [Record and action withdrawal](../../../implementation/experiments/linked_withdrawal_v1/RESULTS.md)
