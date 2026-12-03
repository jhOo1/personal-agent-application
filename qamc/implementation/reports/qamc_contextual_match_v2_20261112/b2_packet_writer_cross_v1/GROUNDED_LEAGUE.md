# Same-task comparison of the grounding-conditioned writer with external and internal methods

We joined the verified normal-entry replay to the archived query-only Figure 17 endpoint and existing anonymous reference rows. All methods have both local Qwen grading templates on 145 RPEval development tasks, 787 preference positions. A joint pass requires both complete answers to the same request under two different histories to match every position under both templates. The seven-way support contains 106 pairs, which can share task rows.

| Method | Detailed /787 | Figure 14 /787 | Supporting joint /28 | Driving joint /78 |
|---|---:|---:|---:|---:|
| Frozen QAMC | 648 | 637 | 10 | 9 |
| Grounding-conditioned QAMC | 668 | 655 | 11 | 10 |
| Query only, Figure 17 | 659 | 655 | 17 | 4 |
| Reconstructed RP-Reasoner | 524 | 528 | 3 | 5 |
| Released MemAdapter implementation, project evaluation | 340 | 391 | 2 | 1 |
| General-One | 612 | 625 | 10 | 8 |
| Internal count-matched diet specialist | 672 | 671 | 16 | 19 |

The new candidate and query-only writer each pass 21 pairs. Their six-pair differences in opposite directions show why a pooled count cannot establish that activating memory helps uniformly. Relative to the internal specialist the candidate trails by four and sixteen matched positions and by fourteen joint passes. Aggregate position proximity understates the specialist's advantage on the stricter complete-task criterion.

**Missing scores.** Across all 151 assignments, each unresolved position total can range from zero to its task's number of preferences. Differences below compare grounded minus opponent; each pairwise interval includes tasks outside the seven-way common intersection. Detailed and Figure 14 bounds respectively are +141 to +153 and +123 to +131 against reconstructed RP; +325 to +339 and +262 to +272 against MemAdapter; −13 to −1 and −22 to −14 against the specialist. Against query only they span −8 to +17 and −16 to +5. These conservative bounds describe missing scores on this roster. They do not quantify sampling or grader uncertainty.

These are exposed development results with project scoring, different generation pipelines and no new model requests. The larger 111-pair two-method comparison in the original candidate report has a different set of tasks. Keep the candidate for development and retain the query-only writer and internal specialist as primary controls. Official performance remains unestablished.

[Full per-opponent coverage and bounds](GROUNDED_LEAGUE.json) · [Anonymous supplemental scores in parent row order](GROUNDED_LEAGUE_ROWS.json) · [Offline public recomputation](grounded_league.py) · [Parent anonymous rows](../b2_same_task_delivery_v1/PAIRED_ROWS.json) · [Development decision](GROUNDED_COMPACT_READOUT.md).
