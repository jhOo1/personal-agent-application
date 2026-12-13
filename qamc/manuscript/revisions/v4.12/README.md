# QAMC review manuscript

The paper has six main tables and two appendix tables. Appendix A covers routing, benchmark scoring and the comparison between graders. Appendix B specifies the profile interventions and paired suitability judgments. Appendix C describes the objective menu tasks. Figure 2 illustrates the three distinctions. The method and the two opening illustrations are unchanged.

## Build and verify

Extract the archive, install NumPy and SciPy, and run `python -B check_tables.py` followed by `tectonic main.tex`. The included ACL review style supplies anonymous formatting and line numbers. The optional command `python -B check_tables.py --release path/to/rp.zip` also checks role counts and roster selection against the RPEval release pinned in `manifest.json`. The inference policy and prompts are distributed separately in `QAMC_Policy.zip`.

## Data for the printed results

* Table 1 covers 600 assigned requests for each method and writer. The complete Qwen splits are in `qwen_full.json`. The two Des2Gen repeats and one MemAdapter repeat each replace one whole split. `profile_size.csv` reports matched and assigned counts.
* Tables 2–7 use `table_values.csv`. The checker verifies the 271 numeric entries including deltas, leaders and the display rounding of the last grader panel. Table 4 uses all 600 Qwen requests and 517 matched GPT-4.1 requests. Table 5 has a separate matched ablation. Table 7 compares methods within each writer and grader panel.
* `paper_letters.py` and `check_persist.py` reproduce the letter and retention scores. `paired300.py` and `fresh_weights.py` compute bounds across compatible Qwen score assignments and repeated questions.
* Figure 3 uses `screen19.py` and `cross_summary.py`. Its first panel retains the 19 question triples without repeated benchmark preferences. Its second panel includes every projection in the four-profile study. `trace_support.py` tracks changes to the supporting record and writer input.
* Figure 4 draws on `mixed47.json`, `packet47.json` and `paired_grades.json`. The two grading tasks distinguish exact role matches from suitability. `cost47.json` gives per-question logical calls for each condition before sharing results across conditions. Figure 5 records the paired effects of the veto and projection.
* For Eq. 5, allocation.py evaluates each permitted assignment of profile openings using the Full and Empty grades in prior_full.json and recovered.json. The distributions are reconstructed by convolution. allocation_results.json also includes the first reader and the four-profile sensitivity analysis.
* Table 8 uses grid.py for the 16 menus and deterministic keys, decisions.json for the choices and visible sources, and analyze_grid.py for comparisons. Run python -B choice_audit.py to regenerate and check the scores and table cells. The earlier separate menu sets remain reproducible with mechanism_panels.py.

* generation_calls.json contains anonymous per-request calls and tokens for the development comparison in Appendix A, in order QAMC, RP-Reasoner, MemAdapter.
