# Can search help when two users pick the same item?

This finite example separates search from choice. It supplies structured records and context binding. All results follow from catalog and policy assumptions. There are no NLP measurements, model calls, or independent statistical samples.

Run from this directory with Python 3.9+ and the standard library.

```sh
python -B probe.py
python -B -m unittest -v
```

## Intervention

Each user wants the cheapest suitable locker for work. Three sites each have upper and lower lockers. All cost 12 units except in the price control. An applicable site is mandatory. A shelf preference breaks ties. Gold sets are calculated separately on the complete catalog.

The first bit in `sr` gives search access to the record. The second gives choice access. Both users independently run all four conditions on the same catalog. Neither policy receives a user ID, case label, gold set or the other user's result.

* Search gets exactly two top-one calls. The first returns a cheapest item. The second excludes it. With memory, the second call filters on the first unmet attribute, site before shelf. A failed lookup gets no replacement.
* The primary index (`diverse`) orders eligible items by price, then most changed attributes relative to the first item, then index order. This also gives blind search an active second query. The `next` index omits diversity for both arms.
* Choice gets only the returned items, an independent tie order and its permitted record. It minimizes site mismatch, price and shelf mismatch, then breaks ties. No search rank or provenance reaches choice.

All six site/shelf assignments and all 720 index orders receive equal weight. A separate shared priority order makes ties reproducible across users and cells. The code exactly averages the 720 priority permutations by enumerating relative orders on the union of returned items. Repeated assignments count as weights.

## Reading the output

Values are percentages of the entire scenario. `a_sr`, `b_sr`, `both_sr` score individual and joint correctness. `same_sr` compares actual item identities. For A, `gain` and `loss` compare 11 with 01, holding choice access fixed. Compare 11 with 10 to hold search fixed. `pool_0` and `pool_1` count pools containing an optimum. `pool_gain/loss` count directional changes.

| Primary index | A 00 | A 01 | A 10 | A 11 | Same 11 | Both correct 11 |
|---|---:|---:|---:|---:|---:|---:|
| A requires a site, B indifferent | 33.3 | 66.7 | 50.0 | 100 | 33.3 | 100 |
| Same site, only B prefers a shelf | 33.3 | 66.7 | 50.0 | 100 | 100 | 50 |
| Same site, only A prefers a shelf | 16.7 | 33.3 | 25.0 | 50 | 100 | 50 |
| Same site, opposite shelf preferences | 16.7 | 33.3 | 25.0 | 50 | 100 | 0 |
| Off-context record | 100 | 100 | 100 | 100 | 100 | 100 |
| A's recorded site is stale | 33.3 | 16.7 | 25.0 | 0 | 33.3 | 0 |
| One shelf discounted to 10 | 33.3 | 66.7 | 66.7 | 100 | 100 | 100 |

Two blind results can cover at most two of three equiprobable sites. Diversity attains this bound. A valid site filter guarantees a hit in the first row by construction. On one third of assignments A improves with a newly retrieved optimum (`new_optimum`) and both of A's choices would suit B (`compatible_gain`). None of those improvements produces identical actual choices (`same_gain`).

For a counterexample, let the blind results be east upper and north lower. A needs west. B needs west and prefers lower. Both guided searches return west lower and both select it. A could not get west from the blind pool. Over all orders, this joint success with A improving and both choosing the same item (`same_both_gain`) occurs one sixth of the time in the second row. Identical decisions can also mask failure. Diversity keeps only one locker at the right site in row four, making joint success impossible. Changing the index to `next` raises joint success there to 11.1%.
