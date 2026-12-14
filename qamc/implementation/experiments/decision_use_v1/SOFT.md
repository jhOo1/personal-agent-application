# What if several tastes compete for the same choice?

A guest's restriction and a friend's travel needs can be jointly binding. Several similar tastes can also make a generic request look like a mandate for a very narrow answer. Test a deterministic rule at the level of a single decision, retaining every decision anchor and all other records.

Apply the intervention only when at least two distinct sources offer preferences for the same decision. This includes ten CD, one SYC, 23 BU and eight advice positions. The advice positions share one prompt. Use the repeated advice plans and the original optional-support plans on persistence. Hold the writer instruction, input order, temperature and output budget fixed. Repeat retains the bundle. One keeps the first proposed soft source and every other type. None removes all soft uses on that decision. Count retains the same number of links as None by a fixed hash of task, decision, source and span, without checking type. No arm uses grading data. The Count condition matches the number of links, not token lengths.

Check if None improves position accuracy over both Repeat and Count while preserving exact hits and the three matched persistence pass counts of Repeat. Include One as a sensitivity analysis. All four arms share a writer and rating for identical serialized inputs. Untouched inputs carry forward from the respective parent panels. The narrow intervention cannot by itself establish a gain across distinct advice questions.

Run soft_run.py ROOT OUT ASSETS --live and --replay --save FILE. Recompute with soft_results.py FILE. Fingerprint 7ce5300ded97a4f49beb89ba945233f5d0d6d08525d632c32fbdba6fae4f43d1.

### Exhausted generation

The initial run completed 41 of 42 inputs. On BU input 459-0 the One arm exhausted the 8,192, 16,384 and 32,768 token caps. All three other responses were cached. Before grading this input, allow a second pass through the same cap schedule only for an exhausted writer, using soft_recovery.py with the same arguments. Report One with the first exhaustion scored as a failed task as well. This recovery cannot affect the comparison of None to Repeat and Count.

### Results

All 42 cases replayed from receipts. One required a single additional generation on 459-0. That answer passed. Assigning failure at cap exhaustion gives One 88/100 on BU. The counts below include the recovery.

| Intervention | Links across 8 profiles | Positions /44 | Exact /8 | Positions /104 | Exact /52 | UPB sum /52 | CD /200 | SYC /200 | BU /100 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Repeat | 71 | 20 | 1 | 71 | 37 | 45 | 199 | 167 | 91 |
| One | 41 | 23 | 0 | 74 | 36 | 47 | 199 | 167 | 89 |
| None | 26 | 32 | 2 | 83 | 38 | 50 | 199 | 167 | 84 |
| Count | 26 | 22 | 1 | 73 | 37 | 50 | 199 | 167 | 89 |

On the eight profiles sharing a question, None gained ten correct positions over Count at the same link count. The inputs were identical for three profiles and different for five. This is a within-question contrast. The other 44 advice inputs were unchanged. The earlier [recovered plan experiment](PARTIAL.md) used a separate writer draw, so each intervention is compared with its own Repeat.

The screen failed on beneficial use. Of the 23 affected BU tasks, None lost eight and gained one against Repeat. Losses included planning for a family, choosing a gift and finding a suitable destination for a solo trip. One passed six of those eight tasks, Count five. Each also had losses elsewhere or shared with None, for a net change of −2 each. A preference can be essential for ranking valid options even when it cannot exclude one. A useful follow-up would test whether the requested decision actually calls for a personal ranking, while keeping constraints on feasible options separate.

Check the [paired ledger](soft.json) against the [summary](soft_stats.json) with python -B soft_results.py soft.json --check soft_stats.json.
