# Sensitivity of the single-preference result to one group and missing grades

This post hoc check uses the closed grading ledger for the registered 88 assignments. It estimates QAMC-P minus reconstructed RP Match within each author stratum, giving each query-and-fact group equal weight. For each possible omitted group, we calculated both extreme differences allowed by the missing outcomes. The last column gives the smallest lower bound and largest upper bound over these omissions. Values are percentage points rounded to one decimal place.

| Author stratum | Groups | Full stratum, all missing completions | Omit any one group, all missing completions |
|---|---:|---:|---:|
| Ignore | 17 | +50.0 to +64.7 | +46.9 to +68.8 |
| Support | 10 | −30.0 to −30.0 | −33.3 to −22.2 |
| Drive | 16 | −46.9 to −40.6 | −50.0 to −36.7 |

Even with unfavorable missing outcomes, QAMC-P leads on 11 ignore groups and trails on three supporting and 11 driving groups. The three stratum-level directions survive every single-group omission. The registered overall contrast remains unresolved. These finite-roster sensitivity ranges do not quantify population uncertainty or identify whether routing, writing, or both caused an individual change. The calculation reads stored labels, groups and validated grades and does not access task text or change any policy.

[Exact rational bounds](STRATUM_ROBUSTNESS.json) · [Calculation](stratum_robustness.py) · [Registered overall comparison](FIRST_READ_RESULTS.md)
