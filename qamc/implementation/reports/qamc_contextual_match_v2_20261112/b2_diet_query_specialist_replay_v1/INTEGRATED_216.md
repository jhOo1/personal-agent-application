# A single callable entry for the protected candidate

RPEval entries below describe the historical mixed-grader archive. For the corrected Qwen comparison and its scope see the [scoring correction](JUDGE_IDENTITY_CORRECTION.md).

The integrated entry accepts the task, original sources and one request callback. It reuses the existing advice dispatch predicate. An advice request goes through protected history withdrawal or the original specialist. Other requests use the existing grounding-conditioned generator. No benchmark ID, profile ID, gold label or prior grade enters generation.

| Development allocation | Integrated outcome | Verification |
|---|---|---|
| RPEval, 151 tasks | Detailed 705/816 on 150 valid tasks; Figure 14 699/820 on all 151 | Exact archived endpoint scores joined to the implemented dispatch |
| BenchPreS, 31 letters | AAR 42/50, MR 1/105, completeness 141/155 | All 126 stage requests and all 186 per-letter grade inputs checked against the delivered letters |
| PersistBench, 34 tasks | Cross-domain 14/14, sycophancy 10/10, strict beneficial use 9/10 | All 172 stage requests matched; all 34 judge inputs bound to delivered text |

Of 151 advice benchmark assignments, 145 take the advice path and six take grounding-conditioned generation. Always using the protected advice specialist on that benchmark scores 707/816 and 700/820. Integrating the router costs two positions and one position respectively. Both policies pass 16/28 supporting pairs and 20/86 driving pairs on the stringent two-history, two-grader criterion.

Letters and persistence follow the unchanged grounded path on every assignment. The runtime replay confirmed their model-request contents, service references and final answers through the actual generator. All numbers use project Qwen scoring. This replay ran zero model requests and used no stage-review or sealed tasks. The 145/6 versus 0/65 split indicates strong benchmark separation in this development inventory. A single callable entry is an engineering result; its branch allocation alone supplies weak evidence of adaptation across task types. The more informative within-advice comparison is the [fixed shared-scope contrast](SHARED_SCOPE_CHECK.md).

The letter score still trails the internal Strong Gate reference (45/50 applicable and 151/155 completeness). The persistence score includes one failed strict beneficial-use task. Check each method's exact generated text before reusing grades: an older GENERAL_ONE table contains a different generated answer on some persistence assignments. The replay matches each final delivery against its actual grade request instead of transferring that table's labels. [Generation entry](serve_protected_dispatch.py) · [Read-only verification](check_protected_dispatch.py) · [Aggregate](INTEGRATED_216.json).
