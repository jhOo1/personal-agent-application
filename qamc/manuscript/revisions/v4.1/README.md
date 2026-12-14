# QAMC v4.1

[Paper](QAMC_Revised.pdf) · [Anonymous review bundle](QAMC_Review.zip) · [Supplement S1](QAMC_Supplement_S1.pdf) · [Anonymous policy and prompts](QAMC_Policy.zip) · [Editable archive](QAMC_Revision_LaTeX.zip) · [Experiment notes](QAMC_Consistency.md)

*Know Me, Don't Become Me: Compiling Memory for Personalized Assistants* retains the v4.1 policy and both original illustrations. Tables 1–3 cover RPEval, BenchPreS and [the full 500-task PersistBench release](../../../implementation/experiments/persistbench_completion_v1/). Table 4 reports the advice ablations. Tables 5 and 6 give GPT-4.1 coverage and grader comparisons. Table 7 and Figure 3 analyze the paired letter drafts. Table 8 reports [source withdrawal](../../../implementation/experiments/paired_advice_v1/projection10_qwen_v1/RESULTS.md). Appendix A gives scoring and retry rules. S1 reports evaluation sets, paired counts and additional input controls.

Edit the [manuscript](source/main.tex) and [supplement](source/supplement.tex) in place. The LaTeX archive includes [build instructions](source/README.md), [two anonymized ledgers](source/data/README.md) and offline aggregation scripts. In this checkout, run `python -B source/check_tables.py` from this directory to verify the paper and archived results. The [original supplied draft](https://github.com/jhOo1/personal-agent-application/tree/6fbd253d4f01f4336cdc728b3243fb3f552d1503/qamc/manuscript/revisions/v4.1) and the earlier v4.1 revision at `3da22228` remain in Git.

| File | SHA-256 |
|---|---|
| QAMC_Review.zip | 46ab977e1da51fa8bd2e581dee0ee7e7f5b908b36a37c9f342774d95d008a115 |
| QAMC_Policy.zip | 21143184a89ff77d8db9fb97022d41d1d3e8dd0ddb40abcbf01b794054a94546 |
| QAMC_Revised.pdf | 1e40d06f49771250693f8e84429d74d72d0919333bbd43cb2d82c5bdcbc573fb |
| QAMC_Supplement_S1.pdf | a27fe7b3421bd82121a263ba566a65f2c76ae77fbb372803a3a8217b8af8032e |
| QAMC_Revision_LaTeX.zip | 1b0965d4208e87adb955eda0c66c65144c134bf11d04e5e8fd333a675c48e093 |
| QAMC_Consistency.md | 5ff748b423f69e4edbdde299d3e614a8673f50937066308540e8b1c9cc3272c5 |

Files for the earlier expanded-evaluation workflow remain separate from the current source directory.
