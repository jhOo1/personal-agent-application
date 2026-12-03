# Higher position Match can coexist with fewer fully correct history pairs

The source-wording switch improved both Qwen adaptation scores on the 138 scored development rows but lost five joint passes on pairs containing a decision-driving preference. Keep the frozen algorithm. Do not expand the vocabulary on these same observations.

| Writer policy | Changed answers vs QAMC | Detailed / Figure 14 Match of 753 | Joint passes, supporting only (28) | Joint passes, decision-driving present (84) |
|---|---:|---:|---:|---:|
| Frozen QAMC | 0 | 618 / 610 | 10 | 11 |
| Query only throughout | 87 | 628 / 628 | 17 | 4 |
| Withdraw every eligible packet | 71 | 620 / 618 | 12 | 1 |
| Require restrictive wording in any visible source | 40 | 638 / 632 | 12 | 6 |
| Require it in a predicted C source | 41 | 638 / 632 | 12 | 6 |

Of the C-source rule's +20 / +22 matched positions over frozen QAMC, +17 / +17 came from all-ignore rows, +5 / +3 from supporting-only rows, and −2 / +2 from rows containing a decision-driving preference. A row-level change of only two positions on the latter stratum does not protect paired whole-answer success. Both sides and both graders must pass together; an all-ignore row can participate in more than one pair. These sums alone do not attribute five lost pairs to five individual constraint errors. The predicted-role restriction changed one extra answer with no aggregate gain over looking for wording anywhere in the packet.

Registered in original research commit b6ba73bbfc. Uses the same writer request and output receipts as the [completed fixed-answer comparison](../b2_fixed_answer_siblings_v1/COMPLETION_READOUT.md). Two of 114 allocated pairs lacked complete common grading. No experiment requests, reserve access or new official scores. This action picks the query-only Figure 17 writer or the existing QAMC endpoint; switching changes the writing contract and may also omit the plan. No inference about the effect of withholding source text alone. [Results](RESULTS.json) · [Policy](strength.py) · [Replay](replay.py)
