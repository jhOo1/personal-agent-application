# QAMC v4.5

[Anonymous method paper](QAMC_Revised.pdf) · [LaTeX archive](QAMC_Revision_LaTeX.zip) · [Original v4.1 paper](../v4.1/QAMC_Revised.pdf)

This revision uses the QAMC algorithm, original illustrations, and Tables 1–11 from v4.1. Section 3 gives the routing logic, reader veto, source-linked projection and recipient-specific selection. Table 9 uses the main Qwen evaluations and separately identified GLM-5.2 panels. Appendix E reports controlled probes on a different rubric.

## Build and verify

Run `python -B check_tables.py` and then `tectonic main.tex` from this directory or the unpacked archive. The build writes `main.pdf` with the included [ACL review style](https://github.com/acl-org/acl-style-files).

The checker validates the 522 numbers and column leaders in Tables 1–11, Table 12, the paired counts, and Figures 3 and 4. In a repository checkout it also reads the archived per-request grades. To check the public role counts supply the pinned RPEval source ZIP to `python -B check_tables.py --release path/to/rp.zip`.

## Evidence in the repository

- [RPEval release and sampling procedure](../../../implementation/experiments/linked_withdrawal_v1/README.md)
- [Qwen five-system grades](../../../implementation/reports/qamc_contextual_match_v2_20261112/rpeval_release_five_v1/ANONYMOUS.json)
- [GPT-4.1 five-system grades](../../../implementation/reports/qamc_contextual_match_v2_20261112/rpeval_gpt41_five_release_v1/SCORES.json)
- [Paired Qwen component ablations](../../../implementation/reports/qamc_contextual_match_v2_20261112/rpeval_qwen_release_components_v1/READOUT.md)
- [Joint letter success by round](../../../implementation/experiments/role_composition_v1/LETTERS.md)
- [Record exposure by role](../../../implementation/experiments/role_composition_v1/RESULTS.md)
- [Record and action withdrawal](../../../implementation/experiments/linked_withdrawal_v1/RESULTS.md)
