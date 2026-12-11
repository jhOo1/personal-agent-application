# QAMC v4.1 review manuscript and experiment order

[Read the 11-page review PDF](QAMC_Revised.pdf) · [Author-supplied experiment checklist (Chinese)](EXPERIMENT_CHECKLIST.zh.md)

QAMC_Revised.pdf is the current v4.1 manuscript and retains the supplied double-column layout. The December 11 checklist is a byte copy. The original PDF is preserved in Git at commit `f5af7bc8`. The revised LaTeX source archive was unavailable, so the full-release update was applied directly to the vector PDF. Use this v4.1 manuscript for future paper updates. The older editable ACL draft in [the manuscript directory](../../) is an archive.

| Artifact | SHA-256 |
|---|---|
| QAMC_Revised.pdf (updated) | deac89549698208c54bba5f5d11bea1f3e3f433f8eb0b1599295e23ac05fe067 |
| QAMC_Revised.pdf (original, archived at `f5af7bc8`) | 757b097053f2588e16897d4598dc35fec6f331d359cac0a7058bc215e11c19be |
| EXPERIMENT_CHECKLIST.zh.md | 0e5d192e4aaa0a3de09e9ac3b6830935e7f0bac6a75b6c77e455cebc455ca813 |

The first work item is the [GPT-4.1 five-method release comparison](../../../implementation/reports/qamc_contextual_match_v2_20261112/rpeval_gpt41_five_release_v1/PROTOCOL.md). The inherited task–method ledger contains 600 assignments each for QAMC, RP-Reasoner and Des2Gen, and 200 each for MemAdapter and MemGate. The corresponding prior common accuracy panels were 517 for the full-release trio and 166 for the five-method sample. The new allocation adds the missing 400 assignments per method, with shared receipts, fixed Qwen grading and independently reconstructible common denominators.

The [settled full-release results](../../../implementation/reports/qamc_contextual_match_v2_20261112/rpeval_gpt41_five_release_v1/READOUT.md) replace the 200-task GPT-4.1 estimates in Table 1 and Table 9. Appendix A and Table 8 record 517 common accuracy tasks and 1,466 preference positions. Verbose generation has 514 common ratings. The earlier three-method result remains in Table 10. The update affects pages 5, 9 and 10. Table 1 reports Overall Severity for both backbones, averaging the fixed Qwen judge's per-response 0–5 RPEval severity ratings over common valid tasks. The five finer-grained error severities are in Appendix C.

Subsequent core experiments cover RPEval admission and source projection, BenchPreS source selection and emphasis rendering, and the source–use and selection-by-rendering controls. Each comparison needs a matched full-system row for its actual evaluation panel. Earlier [admission](../../../implementation/reports/qamc_contextual_match_v2_20261112/final_admission_ablation_v1/READOUT.md) and [selection-by-rendering](../../../implementation/reports/qamc_contextual_match_v2_20261112/benchpres_exposure_render_cross_v1/READOUT.md) results provide reusable receipts. Their published scores retain their original denominators.

## Updated execution order, December 11

1. Finish the GPT-4.1 external five-method comparison first, keeping the fixed Qwen judge.
2. Run [RPEval component ablations](../../../implementation/reports/qamc_contextual_match_v2_20261112/rpeval_qwen_release_components_v1/PROTOCOL.md) using Qwen for execution and grading. Compare the complete system with a valid-reader-denial bypass and with the source projection disabled. Preserve the full writer contract.
3. Use Qwen for the subsequent BenchPreS source-selection and emphasis-rendering ablations, the source–use coupling contrast and the selection-by-rendering analysis. Report each comparison on its own common panel.
4. Reuse existing Full Memory and Task-only results for exposure analysis, retaining their original panels. Their standalone full-release reruns are removed from the active queue. An eventual 0% exposure setting still uses the fixed writer for that experiment.

The supplied checklist above is preserved verbatim; this execution order records the subsequent author decision.
