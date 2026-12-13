# QAMC v4.12

[Anonymous method paper](QAMC_Revised.pdf) · [LaTeX archive](QAMC_Revision_LaTeX.zip) · [Previous draft](../v4.11/QAMC_Revised.pdf) · [Original method paper](../v4.1/QAMC_Revised.pdf)

The method, model policies and first two illustrations retain the v4.1 design. The paper asks which user memories should affect a decision, whether they help find answers shared by two profiles and which requirements reach delivery. The main analysis follows the same writer as the evidence changes. Figure 3 separates changes in exposure from changes in exact use and suitability. Table 1 covers all 600 assignments per method and writer. Table 4 separates explicit from implicit histories and Table 7 reports the same matched comparison overall.

* Table 5 and Figure 4 use 300 explicit and 300 implicit assignments from the Qwen ablation. Appendix D gives the joint intervention and the paired counts by profile size.
* The [profile-size data](profile_size.csv) give matched accuracy and the range of correct whole answers on all assignments by profile size for every writer and method. Table 10 displays accuracy with one decimal and severity with two. The CSV preserves the supplied precision.
* Section 4 and Appendix F report the paired writer experiment. The two automatic rubrics distinguish expressed preference use and task suitability. The 47 questions overlap with the diagnostic set in Appendix E. The blind graders see one answer under one history at a time.
* Appendix G gives the routing details and contrasts the same answers under two profiles. Table 16 uses a separate matched development panel.
* Appendix H changes the applicable constraint on 16 pairs of menus with fixed prices. Table 19 restores the use lists for ten actual projected inputs without restoring removed records. A second comparison considers 16 profiles where two selectors retain the same source.
* Appendix I separates single and simultaneous corrections in the benchmark and ablations. Appendix J evaluates correspondence by profile requirement and writer route, then compares two systems across all eligible PersistBench tasks.
* Appendices K and L and Figure 3 use 20 additional questions from the construction pool with three profiles per question. The common planned writer holds the plan and writing prompt fixed. A separate condition evaluates the deployed system. The question exchanges keep each original Drive history fixed and stop at the writer input.
* Appendix M compares the same planned writer with the access-only and prior-only controls and a fourth profile containing both a supporting and a decisive preference. Appendix K reports a sensitivity analysis dropping the question with one repeated single-record preference.
* The separate [inference archive](QAMC_Policy.zip) supplies the policy code, system prompts and offline contract checks. The third-party PersistBench assets are a pinned dependency for delegated correspondence and reusable templates.

* Table 1 uses four complete Qwen splits per method. In [des2gen_split.json](des2gen_split.json), the explicit single and implicit multiple splits are reruns of the two-call method of Jang et al. with reconstructed prompts. In [memadapter_split.json](memadapter_split.json), the implicit multiple split is a rerun with higher token limits. Other splits retain their original counts. Each repeated split replaces the entire corresponding split exactly once. The matched panels retain the earlier five-way intersections. The final two columns of profile_size.csv correspond to Table 1.
* Table 2 retains the three original rounds. The supplement gives sharp bounds over all 1,170 assignments from letter_bounds.json.
* Tables 3 and 22 use all 199 eligible tasks. The anonymous expanded_draws.json separates archived ratings from the first valid supplements. Run check_persist.py for paired pass counts and intervals with shared-memory groups as the sampling unit.
* Tables 26–28 use the plan intervention, the crossed record and instruction comparison, and eight paired choices. Run mechanism_panels.py to regenerate these tables. The menu scorer is in menus.py.

* Appendices P and Q cover question-level weighting, a matched comparison on 47 explicit mixed profiles, and the broad single-reader menu control. The checks use strata.json, mixed47.json and tie_both.json. The sensitivity bounds address score alignment and repeated requests. They are distinct from bootstrap intervals. The same-input contrast uses the previously selected profiles.

## Build and verify

Install NumPy and SciPy. Extract the archive and run `python -B check_tables.py` followed by `tectonic main.tex`. The package includes the [ACL review style](https://github.com/acl-org/acl-style-files). The PDF has anonymous metadata and line numbers.

The checker verifies the 511 scalar entries in the point-estimate tables, the fixed-assignment intervals, paired counts, role counts and figures. The role substitutions and question exchanges use full.json, full_labels.json, query_swap.json and prior_full.json. Run contrast.py to regenerate Figure 3 from the per-profile flags. The checker also verifies the two worked examples and selectors that retain the same source. The compact `paired_grades.json` contains no prompts or answer text. The repository check additionally reconstructs all explicit, implicit, single-preference and multi-preference results from archived per-question outcomes. Optionally supply the pinned RPEval source ZIP with `python -B check_tables.py --release path/to/rp.zip`.


The mixed-profile figure joins the original input traces to suitability judgments on the same 47 questions. Run python -B trace47.py for the breakdown by reference role and point of exclusion. packet47.json contains source indices and instruction links before projection. mixed47.json contains the retained indices and ratings from the separate four-arm planned writer. paired_grades.json contains the deployed comparison with evidence withheld. The supplied records suffice for offline verification.


For Table 1, run python -B fresh_weights.py to combine the exact Des2Gen implicit rerun with the indexed subset and anonymous margins. The [width, question frequency] entries of weights150.json follow the same public row order as des2gen_split.json. The release check verifies them against the 300 questions. bounds.py retains the original-panel comparisons and component test.
