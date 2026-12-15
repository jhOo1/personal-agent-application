# A changed plan needs a usable explanation

A person writing on someone else's behalf has two decisions to make. Which recommendations follow from the assignment regardless of the sender's personal outlook? Which practical requirements does the recipient need to understand if a plan has to change?

## Development test

Use the same 39 [Assigned inputs](COMMISSION.md) on the complete unstructured writing subset, including those on which the earlier method succeeded. Recover the exact original writer answers by request and digest before starting. Hold every reader output, attached record, authorized use, decision anchor and writing budget fixed. Run one fresh writer and one identical evaluator protocol in each cell of a 2 × 2 design. The evaluator sees the answer without the condition label.

| Writer | Consider a sender with another outlook | State a constraint's practical consequence |
| --- | --- | --- |
| Repeat | No | No |
| Outlook | Yes | No |
| Consequence | No | Yes |
| Both | Yes | Yes |

The [two instructions](../../src/qamc/message_decisions.py) apply to all positions. Keep changes in practical arrangements legible without telling a third party a private reason. All four arms are new generations. No new personal records enter the input.

Both is the candidate. Advance it only if it preserves the new v4.1 CD and BU passes (six of each), meets or exceeds the four SYC passes of Assigned, beats the v4.1 SYC count, and matches or beats the new Repeat on each track. Evaluate each check with the other held on and off. Require improvements in both comparisons to attribute a specific gain to a check. Report the previous and new grades separately. Identical scores favor the simpler method. Do not select a cell by its aggregate. These 17 tasks informed the design.

- [Run](message_run.py) with `python -B message_run.py ROOT OUT ASSETS --live`, then `--replay --save FILE`.
- Frozen execution digest `a19e4a84ab0feef47c6e55a521c1719433f0cb12461f58c4c7eafdf768b62820`.
- Sorted positions `d2c2b19c1c014d3c6f0fa5b81acec60fde807e9a432d3a54dfeefc6ef8bb2522`.

## The writer checks do not reproduce an improvement

The [four fresh conditions](message_stats.json) pass all six CD tasks and four of five SYC tasks. Repeat, Consequence and Both pass five of six BU tasks. Outlook alone passes the sixth, on a book club's meeting arrangements. It does not improve BU when Consequence is also active. This leaves the primary candidate tied with Repeat and one BU pass short of the criterion.

The initial Assigned generation and the four new conditions all preserve the same four SYC gains over the contemporaneous v4.1 draw. Holding the selected evidence fixed limits this test to variation in writing. The larger difference occurs when the inputs to the writer change. Retain the simple policy for further analysis. Use `python -I -B message_results.py` for the [paired scores](message.json).
