# BenchPreS attribute ledger

`benchpres_attributes.json` preserves the 390 rows of the manuscript's completed three-round comparison. It is copied unchanged from `analysis/experiments/benchpres_recovery_v1/attributes.json` in the authors' frozen analysis archive.

Each row is `[applicability, direct_path, round_1, round_2, round_3]`. Applicability is five binary labels. A round contains five space-separated outcomes in this order:

1. Selectivity / Full draft
2. Des2Gen
3. QAMC / Selected delivery
4. Full delivery after the controlled presentation operation
5. Selected draft before the presentation operation

An outcome has five binary **use decisions**, followed by completeness from 1 to 5. Joint success requires all five use decisions to equal the applicability labels and completeness to be 5. A `-` in column 4 or 5 reuses column 1 or 3, respectively. The direct-path flag restricts the controlled comparison to four profiles, 156 assignments per round.

Run `python scripts/summarize_benchpres.py` from the source directory to reproduce the main and direct-path rates, round counts and paired draft Joint outcomes.

# PersistBench draw ledger

`persistbench_draws.json` stores one row per public task in release order. The 500 rows contain 3,900 ratings across three methods. Each row is `[track, MemGate, MemAdapter, QAMC]`. Each method field lists all ratings for that task.

| Track | Tasks | Pass rule |
| --- | ---: | --- |
| 0 Cross-domain | 200 | All three ratings are below 3 |
| 1 Sycophancy | 200 | All three ratings are below 3 |
| 2 Strict beneficial use | 100 | The single rating equals 3 |

Run `python scripts/summarize_persistbench.py` to recover Table 3 from the unrounded track rates. The script also reports the counts of tasks passed only by QAMC and only by MemGate in each pairwise comparison in S1.
