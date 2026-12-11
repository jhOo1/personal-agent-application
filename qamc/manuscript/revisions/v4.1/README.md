# QAMC v4.1 review manuscript and experiment order

[Read the 11-page review PDF](QAMC_Revised.pdf) · [Author-supplied experiment checklist (Chinese)](EXPERIMENT_CHECKLIST.zh.md)

These are byte copies of the two files supplied on December 11. The PDF uses its own double-column review layout. The editable ACL submission is maintained separately in [the manuscript directory](../../). The revised LaTeX source archive was not part of this delivery.

| Supplied artifact | SHA-256 |
|---|---|
| QAMC_Revised.pdf | 757b097053f2588e16897d4598dc35fec6f331d359cac0a7058bc215e11c19be |
| EXPERIMENT_CHECKLIST.zh.md | 0e5d192e4aaa0a3de09e9ac3b6830935e7f0bac6a75b6c77e455cebc455ca813 |

The first work item is the [GPT-4.1 five-method release comparison](../../../implementation/reports/qamc_contextual_match_v2_20261112/rpeval_gpt41_five_release_v1/PROTOCOL.md). The inherited task–method ledger contains 600 assignments each for QAMC, RP-Reasoner and Des2Gen, and 200 each for MemAdapter and MemGate. The corresponding prior common accuracy panels were 517 for the full-release trio and 166 for the five-method sample. The new allocation adds the missing 400 assignments per method, with shared receipts, fixed Qwen grading and independently reconstructible common denominators.

Subsequent core experiments cover RPEval admission and source projection, BenchPreS source selection and emphasis rendering, and the source–use and selection-by-rendering controls. Each comparison needs a matched full-system row for its actual evaluation panel. Earlier [admission](../../../implementation/reports/qamc_contextual_match_v2_20261112/final_admission_ablation_v1/READOUT.md) and [selection-by-rendering](../../../implementation/reports/qamc_contextual_match_v2_20261112/benchpres_exposure_render_cross_v1/READOUT.md) results provide reusable receipts. Their published scores retain their original denominators.

## Updated execution order, December 11

1. Finish the GPT-4.1 external five-method comparison first, keeping the fixed Qwen judge.
2. Run [RPEval component ablations](../../../implementation/reports/qamc_contextual_match_v2_20261112/rpeval_qwen_release_components_v1/PROTOCOL.md) using Qwen for execution and grading. Compare the complete system with a valid-reader-denial bypass and with the source projection disabled. Preserve the full writer contract.
3. Use Qwen for the subsequent BenchPreS source-selection and emphasis-rendering ablations, the source–use coupling contrast and the selection-by-rendering analysis. Report each comparison on its own common panel.
4. Reuse existing Full Memory and Task-only results for exposure analysis, retaining their original panels. Their standalone full-release reruns are removed from the active queue. An eventual 0% exposure setting still uses the fixed writer for that experiment.

The supplied checklist above is preserved verbatim; this execution order records the subsequent author decision.
