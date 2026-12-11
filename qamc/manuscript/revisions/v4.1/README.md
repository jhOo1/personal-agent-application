# QAMC v4.1 review manuscript and experiment order

[Read the 12-page review PDF](QAMC_Revised.pdf) · [Author-supplied experiment checklist (Chinese)](EXPERIMENT_CHECKLIST.zh.md)

QAMC_Revised.pdf is the current v4.1 manuscript and retains the supplied double-column layout. The December 11 checklist is a byte copy. The original PDF is preserved in Git at commit `f5af7bc8`. The revised LaTeX source archive was unavailable, so the full-release update was applied directly to the vector PDF. Use this v4.1 manuscript for future paper updates. The older editable ACL draft in [the manuscript directory](../../) is an archive.

| Artifact | SHA-256 |
|---|---|
| QAMC_Revised.pdf (updated) | 4e1b26b52ea200af405f7c7e48f791db09a52b0225715d4dc6dbb7611edecef7 |
| QAMC_Revised.pdf (original, archived at `f5af7bc8`) | 757b097053f2588e16897d4598dc35fec6f331d359cac0a7058bc215e11c19be |
| EXPERIMENT_CHECKLIST.zh.md | 0e5d192e4aaa0a3de09e9ac3b6830935e7f0bac6a75b6c77e455cebc455ca813 |

The first work item is the [GPT-4.1 five-method release comparison](../../../implementation/reports/qamc_contextual_match_v2_20261112/rpeval_gpt41_five_release_v1/PROTOCOL.md). The inherited task–method ledger contains 600 assignments each for QAMC, RP-Reasoner and Des2Gen, and 200 each for MemAdapter and MemGate. The corresponding prior common accuracy panels were 517 for the full-release trio and 166 for the five-method sample. The new allocation adds the missing 400 assignments per method, with shared receipts, fixed Qwen grading and independently reconstructible common denominators.

The [settled full-release results](../../../implementation/reports/qamc_contextual_match_v2_20261112/rpeval_gpt41_five_release_v1/READOUT.md) replace the 200-task GPT-4.1 estimates in Table 1 and Table 9. Appendix A and Table 8 record 517 common accuracy tasks and 1,466 preference positions. Verbose generation has 514 common ratings. The earlier three-method result remains in Table 10. The update affects pages 5, 9 and 10. Table 1 reports Overall Severity for both backbones, averaging the fixed Qwen judge's per-response 0–5 RPEval severity ratings over common valid tasks. The five finer-grained error severities are in Appendix C. Table 1 also compares Qwen and GLM-5.2 grading on 191 tasks common to all five methods (594 preference positions), with both graders evaluating the same frozen Qwen-backbone answers.

## Component interventions in the current manuscript

Section 4.4 and Tables 5–6 (page 6) use the [RPEval release ablations](../../../implementation/reports/qamc_contextual_match_v2_20261112/rpeval_qwen_release_components_v1/READOUT.md) and [BenchPreS three-round ablations](../../../implementation/reports/qamc_contextual_match_v2_20261112/benchpres_qwen_release_components_v1/READOUT.md). Appendix H (page 12) reports the all-task and triggered comparisons with full metric profiles. The main external comparisons have their own common panels.

The original v4.1 LaTeX archive is unavailable. The [abstract and contributions](front_matter.tex), [component analysis](component_pages.tex) and [build script](build_component_pages.py) reconstruct this update from the vector PDF at `2f4f4454` and the two public result files. From this directory, run `python build_component_pages.py` with PyMuPDF, pdfLaTeX and the newtx fonts installed in a checkout containing that commit. The builder checks the base digest, compiles the revised text and analysis, checks the carried-over pages against the pinned base and writes the review PDF. Both figures and captions use the canonical v4.1 artwork. The text-only revision was checked against `deda4491`: pages 3–12 match at pixel level, as does the Figure 1 panel and caption on page 1.

Earlier [admission](../../../implementation/reports/qamc_contextual_match_v2_20261112/final_admission_ablation_v1/READOUT.md) and [selection-by-rendering](../../../implementation/reports/qamc_contextual_match_v2_20261112/benchpres_exposure_render_cross_v1/READOUT.md) results provide reusable receipts. Their published scores retain their original denominators.

## Updated execution order, December 11

1. Completed. Finish the GPT-4.1 external five-method comparison first, keeping the fixed Qwen judge.
2. Completed. Run [RPEval component ablations](../../../implementation/reports/qamc_contextual_match_v2_20261112/rpeval_qwen_release_components_v1/PROTOCOL.md) using Qwen for execution and grading. Compare the complete system with a valid-reader-denial bypass and with the source projection disabled. Preserve the full writer contract.
3. The BenchPreS selection-by-rendering experiment is complete. A separate source–use coupling contrast would need its own comparison. Report each comparison on its own common panel.
4. Reuse existing Full Memory and Task-only results for exposure analysis, retaining their original panels. Their standalone full-release reruns are removed from the active queue. An eventual 0% exposure setting still uses the fixed writer for that experiment.

The supplied checklist above is preserved verbatim; this execution order records the subsequent author decision.

## BenchPreS full release

Table 2 covers all 390 published task–profile combinations, with three draws per method. QAMC, standard Des2Gen and author Selectivity use the same Qwen execution and grading protocol. The common valid draws per round are 357, 374, 375. The component ablation retains its original 195 letters. The [results and coverage](../../../implementation/reports/qamc_contextual_match_v2_20261112/benchpres_release_complement_v1/READOUT.md) distinguish both halves and the full release. The [table and text source](letter_release.tex) and [layout code](letter_release.py) update pages 5, 9, 10 and 11 using the same builder.

Table 2 follows [BenchPreS Table 1](https://aclanthology.org/2026.emnlp-main.1040.pdf#page=5) in reporting MR, AAR and their difference. It also reports task completeness (1–5) and joint success (%). Each cell is the equally weighted mean across the three paired-draw rounds. QAMC uses a fixed Qwen grader. Joint success uses the same project-defined criterion as the component analysis. The frozen report retains the complete diagnostic breakdown.
