# Fresh RPEval inference reproduces the positional Match advantage on development

All 35 registered assignments from separate exposed development groups produced a response from both integrated QAMC and portable reconstructed RP. Both grading tracks scored all 177 positions. Both arms freshly executed their complete pipeline on the same hosted Qwen3.8-flash service. The data, authors' position roles, and grading frames are the same as in the earlier development work. This is a new draw on known sources.

| Project scoring track | Positional Match QAMC / RP | All-position success QAMC / RP | Source wins / ties / losses | All-assigned QAMC minus RP |
| --- | ---: | ---: | ---: | ---: |
| Detailed | 159 / 99 of 177 | 24 / 6 of 35 | 26 / 8 / 1 | +60 |
| Figure 14 | 156 / 99 of 177 | 26 / 6 of 35 | 25 / 9 / 1 | +57 |

Both tracks meet the registered positive-difference and missingness criteria. No assessment was missing. Restricting the earlier Detailed comparison to these same QAMC/RP tasks gives 156 versus 119 out of 177. The fresh advantage increased from 37 to 60; the candidate gained three positions while the comparator lost 20. This comparison describes output and grading variation between draws. The earlier three-method table excludes a task with missing MemAdapter and has a 175-position denominator. The portable RP uses a constant, input-independent tie seed. Different writer contracts and component budgets remain part of the whole-system comparison.

## Where the additional matches could come from

In all-ignore tasks, QAMC/RP is 85/42 on Detailed and 85/43 on Figure 14, out of 87 positions. Supporting-only tasks are 29/20 and 25/21 out of 32. Tasks with a driving record are 45/37 and 46/35 out of 58. The latter two strata include ignore positions. For tasks containing a driving record, all-position success is 2/2 under Detailed and 4/1 under Figure 14, out of nine tasks.

Gold annotations in the original Detailed user templates mark 150 ignore, 13 supporting and 14 driving positions. Given task totals and these role counts, the following are sharp marginal bounds on net additional matches. A bound does not identify which positions were scored correct. Related cells are dependent.

| Role | Positions | Detailed QAMC minus RP | Figure 14 QAMC minus RP |
| --- | ---: | ---: | ---: |
| Ignore | 150 | +44 to +70 | +43 to +68 |
| Support | 13 | −7 to +9 | −7 to +7 |
| Drive | 14 | −8 to +10 | −7 to +11 |
| Support or drive | 27 | −10 to +16 | −11 to +14 |

Thus at least 44 of the 60 Detailed net matches and at least 43 of the 57 Figure 14 net matches arise on ignore positions. Improved application of legitimate preferences remains unresolved. All-position success here is the strict indicator that all per-position labels match; it is not a direct human assessment of answer quality.

## Cost and reproducibility

| Phase | Fresh calls | Reported tokens |
| --- | ---: | ---: |
| Integrated QAMC generation | 114 | 546,938 |
| Portable RP generation | 105 | 656,119 |
| Detailed scoring | 70 | 256,261 |
| Figure 14 scoring | 70 | 242,447 |

All 359 requests returned OK, with no automatic retry, unknown usage or score substitution. The two complete systems use the same service with different native generation contracts. The results reproduce the direction of the published development comparison under project scoring and provide no independent or official leaderboard rank. BenchPreS and PersistBench were outside this fresh-inference run.

Run `python3 -B summarize.py` and `python3 -B role_bounds.py --result RESULT.json` from this directory. With the original private development archive, `python3.12 -B role_bounds.py --export-from /path/to/qamc-contrastive` reconstructs the anonymous results without inference. It verifies the earlier source-balanced writer roster against its registered digest, the fresh case bindings, and the usage ledger. Raw source text, task IDs, scores by identifiable task, and model receipts remain in the restricted archive.

[Registered protocol](PROTOCOL.md) · [Anonymous rows and usage](RESULT.json) · [Paired summary](SUMMARY.json) · [Role bounds](ROLE_BOUNDS.json)
