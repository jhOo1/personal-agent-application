# QAMC v4.7

[Anonymous method paper](QAMC_Revised.pdf) · [LaTeX archive](QAMC_Revision_LaTeX.zip) · [Previous draft](../v4.6/QAMC_Revised.pdf) · [Original method paper](../v4.1/QAMC_Revised.pdf)

The method, model policies and first two illustrations retain the v4.1 design. The paper asks which user memories should affect a decision, whether they help find answers shared by two profiles and which requirements reach delivery. The new comparisons fix the assignment set or vary the memory seen by a single writer.

* Table 5 includes a joint removal derived from two mutually exclusive interventions. Appendix D gives the reconstruction.
* Table 7 complements Table 1 with fixed-denominator results for all 600 RPEval assignments per method. Entries in Tables 8–13 correspond to Tables 7–12 of v4.6. Table 10 displays accuracy with one decimal and severity with two. The CSV preserves the supplied precision.
* Section 5 and Appendix F report the paired writer experiment. The two automatic rubrics distinguish expressed preference use and task suitability. The 47 questions overlap with the diagnostic set in Appendix E. The blind graders see one answer under one history at a time.

## Build and verify

Extract the archive and run \`python -B check_tables.py\` followed by \`tectonic main.tex\`. The package includes the [ACL review style](https://github.com/acl-org/acl-style-files). The PDF has anonymous metadata and line numbers.

The checker verifies the 526 scalar entries in the original tables and the joint removal row, the fixed-assignment intervals, paired counts, role counts and figures. The compact \`paired_grades.json\` contains no prompts or answer text. The repository check additionally reads archived per-question outcomes. Optionally supply the pinned RPEval source ZIP with \`python -B check_tables.py --release path/to/rp.zip\`.
