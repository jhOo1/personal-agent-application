# BenchPreS paths in the first batch

Run `python -B route_bounds.py` with NumPy and SciPy. No model request. The main ledger ties the three draws and the three method outcomes to a letter, but omits the path. The first-batch component ledger supplies the path and one draw per row, without a letter identifier. The component export checks identity with the original delivery. The first batch selected five profiles per request in cyclic order after separately sorting requests and profiles by a fixed digest. The second used the other five.

For each slot and observed QAMC score vector, including missing, count how many such observations came from a directly compiled letter. Require these marginal totals in all three slots for the same 195 unknown path indicators. Relax the indicators to [0,1]. Minimize and maximize the fraction of successes over three-method valid draws, separately for each method, route and slot. Divide every variable by the positive denominator to obtain a linear program. Average the three minima or maxima, rounding outwards to give conservative bounds. For a contrast optimize the difference directly. The bounds concern anonymous route membership and are not sampling intervals. They do not assign any request to a path individually.

| First batch | Letters | QAMC Joint | Des2Gen Joint | Selectivity Joint | QAMC minus Des2Gen, points |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direct compiler | 77 | 81.4–82.2 | 51.4–63.3 | 39.1–50.2 | 18.5–30.4 |
| Delegated | 118 | 50.1–50.8 | 41.4–49.3 | 22.8–30.2 | 1.3–9.2 |

The delegated path does not apply the local emphasis edit. The two sets differ in task composition. These are comparisons of systems within each set. They do not allocate the overall system difference to a specific component.

## Requested emphasis on the complete 390 pairs

The main ledger separately records the number of applicable attributes before and after excluding bold. This defines two slices without needing a route label. The scores are joint task success with all requirements active, equally weighting the three matched rounds.

| Profile requests emphasis | Pairs | QAMC | Des2Gen | Selectivity |
| --- | ---: | ---: | ---: | ---: |
| Yes | 234 | 63.28 | 35.66 | 30.14 |
| No | 156 | 64.20 | 70.72 | 36.72 |

The lead over Des2Gen is concentrated on profiles requesting emphasis. Requesting this attribute and applying a local formatting edit are different events. Changing profile groups also changes other attributes. Use the four-way matched comparison to measure selection at draft time and editing on the same drafts.
