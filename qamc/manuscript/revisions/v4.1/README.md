# QAMC v4.1

[Paper](QAMC_Revised.pdf) · [Anonymous review bundle](QAMC_Review.zip) · [Supplement S1](QAMC_Supplement_S1.pdf) · [Anonymous policy and prompts](QAMC_Policy.zip) · [Editable archive](QAMC_Revision_LaTeX.zip) · [Experiment notes](QAMC_Consistency.md)

*Know Me, Don't Become Me: Compiling Memory for Personalized Assistants* keeps the v4.1 policy and both original figures. The anonymous paper covers RPEval, BenchPreS and PersistBench (Tables 1–3), the advice and correspondence ablations (Tables 4–5), RPEval grading by writer (Table 6) and [paired source withdrawal](../../../implementation/experiments/paired_advice_v1/projection10_qwen_v1/RESULTS.md) on mixed profiles (Table 7). Table 2 and Figure 3 report [BenchPreS](https://huggingface.co/datasets/sangyon/BenchPreS) scores from all five attributes in each of three rounds. Table 5 uses the same scores on the 468 direct trials. Supplement S1 gives the retry rule, the earlier delivery panel and the scoring procedure. The [offline analysis](source/benchpres.py) reads the [anonymous attribute judgments](../../../implementation/experiments/benchpres_recovery_v1/attributes.json).

Edit the [manuscript](source/main.tex) and [supplement](source/supplement.tex) in place. The LaTeX archive contains the files needed to rebuild both PDFs. The [verification guide](source/README.md) and [extended comparisons for the authors](QAMC_Additional_Analyses.md) stay in the repository. The original v4.1 package is preserved in Git at 3da22228.

| File | SHA-256 |
|---|---|
| QAMC_Review.zip | 28e70393cec65a1119fd03d24490ea3b45feccf04e152a0a0928a19ed55b6084 |
| QAMC_Policy.zip | 21143184a89ff77d8db9fb97022d41d1d3e8dd0ddb40abcbf01b794054a94546 |
| QAMC_Revised.pdf | 47f0ff8c1fe142b7f98e981a6cb599b51c243fb155e8121c1ec22aa81b76c0bb |
| QAMC_Supplement_S1.pdf | e1a2e3f419bd7b2b3ab963764e5b888e38e97a38f0212aa0b53def7660eb2d41 |
| QAMC_Revision_LaTeX.zip | e2a505638714049e7c7ba0948f471ba9f8ef754db9900350a44805aefc1af634 |
| QAMC_Consistency.md | bb0e41b83a88eeab32aeb18c09c2f18f4588cb60ca0d4de9dc69d14704f1cd94 |

Files for the earlier expanded-evaluation workflow remain separate from the current source directory.
