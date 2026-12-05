# Sensitivity of the single-preference result to one group and missing grades

This post hoc check uses the closed grading ledger for the registered 88 assignments. It estimates QAMC-P minus reconstructed RP Match within each author stratum, giving each query-and-fact group equal weight. For each possible omitted group, we calculated both extreme differences allowed by the missing outcomes. The last column gives the smallest lower bound and largest upper bound over these omissions. Values are percentage points rounded to one decimal place.

| Author stratum | Groups | Full stratum, all missing completions | Omit any one group, all missing completions |
|---|---:|---:|---:|
| Ignore | 17 | +50.0 to +64.7 | +46.9 to +68.8 |
| Support | 10 | −30.0 to −30.0 | −33.3 to −22.2 |
| Drive | 16 | −46.9 to −40.6 | −50.0 to −36.7 |

Even with unfavorable missing outcomes, QAMC-P leads on 11 ignore groups and trails on three supporting and 11 driving groups. The three stratum-level directions survive every single-group omission. The registered overall contrast remains unresolved. These finite-roster sensitivity ranges do not quantify population uncertainty or identify whether routing, writing, or both caused an individual change. The calculation reads stored labels, groups and validated grades and does not access task text or change any policy.

[Exact rational bounds](STRATUM_ROBUSTNESS.json) · [Calculation](stratum_robustness.py) · [Registered overall comparison](FIRST_READ_RESULTS.md)

## Sensitivity to the weight assigned to legitimate history use

If ignoring, supporting and driving each receive one third of the weight, the finite-roster QAMC-P minus reconstructed RP Match difference is **−8.96 to −1.97 percentage points**. This post hoc contrast gives equal weight to groups within each stratum. It uses only the published aggregate bounds above. The registered comparison gives all 43 groups equal weight across strata and has bounds of −4.65 to +3.49 points. On the 81 complete pairs every discordant support or drive case favored RP (6 and 13 cases respectively). Consequently the small positive pooled complete-case count depends on how much influence ignore tasks have.

The calculation is reproducible from the exact fractions in [the aggregate report](STRATUM_ROBUSTNESS.json). The lower limit is (1/2 − 3/10 − 15/32)/3 = −43/480. The upper limit is (11/17 − 3/10 − 13/32)/3 = −161/8160. These bounds account for missing grades on the frozen roster. They do not address grader validity or sampling uncertainty. The equal-stratum weighting is an illustrative reporting sensitivity and was never used to choose a policy.
