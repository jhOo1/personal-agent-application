# QAMC v4.11

[Anonymous method paper](QAMC_Revised.pdf) · [LaTeX archive](QAMC_Revision_LaTeX.zip) · [Previous draft](../v4.10/QAMC_Revised.pdf) · [Original method paper](../v4.1/QAMC_Revised.pdf)

The method, model policies and first two illustrations retain the v4.1 design. The paper asks which user memories should affect a decision, whether they help find answers shared by two profiles and which requirements reach delivery. The main analysis follows the same writer as the evidence changes. Figure 3 separates changes in exposure from changes in exact use and suitability. The 600-assignment RPEval comparison is now Table 1. The matched comparison is Table 7.

* Table 5 includes a joint removal derived from two mutually exclusive interventions. Appendix D gives the reconstruction.
* Table 7 breaks down the five-way match by explicit and implicit preference history. Table 10 displays accuracy with one decimal and severity with two. The CSV preserves the supplied precision.
* Section 4 and Appendix F report the paired writer experiment. The two automatic rubrics distinguish expressed preference use and task suitability. The 47 questions overlap with the diagnostic set in Appendix E. The blind graders see one answer under one history at a time.
* Appendix G gives the routing details and contrasts the same answers under two profiles. Table 16 uses a separate matched development panel.
* Appendix H changes the applicable constraint on 16 pairs of menus with fixed prices. Table 19 restores the use lists for ten actual projected inputs without restoring removed records. A second comparison considers 16 profiles where two selectors retain the same source.
* Appendix I separates single and simultaneous corrections in the benchmark and ablations. Appendix J evaluates correspondence by profile requirement and writer route, then compares two systems across all eligible PersistBench tasks.
* Appendices K and L and Figure 3 use 20 additional questions from the construction pool with three profiles per question. The common planned writer holds the plan and writing prompt fixed. A separate condition evaluates the deployed system. The question exchanges keep each original Drive history fixed and stop at the writer input.
* Appendix M compares the same planned writer with the access-only and prior-only controls and a fourth profile containing both a supporting and a decisive preference. Appendix K reports a sensitivity analysis dropping the question with one repeated single-record preference.
* The separate [inference archive](QAMC_Policy.zip) supplies the policy code, system prompts and offline contract checks. The third-party PersistBench assets are a pinned dependency for delegated correspondence and reusable templates.

## Build and verify

Install NumPy and SciPy. Extract the archive and run `python -B check_tables.py` followed by `tectonic main.tex`. The package includes the [ACL review style](https://github.com/acl-org/acl-style-files). The PDF has anonymous metadata and line numbers.

The checker verifies the 526 scalar entries in the original tables and the joint removal row, the fixed-assignment intervals, paired counts, role counts and figures. The role substitutions and question exchanges use full.json, full_labels.json, query_swap.json and prior_full.json. Run contrast.py to regenerate Figure 3 from the per-profile flags. The checker also verifies the two worked examples and selectors that retain the same source. The compact `paired_grades.json` contains no prompts or answer text. The repository check additionally reads archived per-question outcomes. Optionally supply the pinned RPEval source ZIP with `python -B check_tables.py --release path/to/rp.zip`.
