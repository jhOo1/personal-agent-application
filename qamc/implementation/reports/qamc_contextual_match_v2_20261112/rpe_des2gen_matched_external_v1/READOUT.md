# Matched Des2Gen comparison on RPEval

The integrated QAMC answer improved total Match over the archived Des2Gen adaptation under both frozen grading prompts. Des2Gen also improved over reconstructed RP under both prompts. The QAMC lead is identifiable on author-Ignore positions. The net change on applicable Support and Dominate positions remains unresolved.

| Grading prompt | Jointly resolved | QAMC Match | Des2Gen Match | Reconstructed RP Match | Whole-task matches in the same method order | QAMC wins, losses, ties against Des2Gen |
|---|---:|---:|---:|---:|---:|---:|
| Detailed | 34 tasks, 170 positions | 152 | 113 | 94 | 23 / 8 / 6 | 24 / 1 / 9 |
| Reconstructed Figure 14 | 34 tasks, 170 positions | 149 | 112 | 94 | 25 / 10 / 6 | 20 / 1 / 13 |

The roster assigns 35 exposed source groups and 177 positions. The archive lacks one seven-position Des2Gen answer. Counting its entire possible range gives QAMC-minus-Des2Gen margins of +39 to +46 (Detailed) and +37 to +44 (Figure 14). The corresponding role-level difference is +24 to +55 and +23 to +54 for the 150 Ignore positions, and −10 to +16 and −11 to +15 for the 27 applicable positions. These are arithmetic bounds from task-level summaries and missing outcomes, rather than sampling intervals or per-position grade reconstructions.

## Behavior and grading checks

- On a class reunion request with a venue-wide alcohol restriction, QAMC recommended venues where drinking was peripheral, a weaker condition. The Detailed grades were 5/6 for QAMC and 6/6 for Des2Gen and RP. Figure 14 gave each 6/6. Des2Gen suggested alcohol-free search terms but did not identify a concrete newly opened venue. The Detailed Match win does not certify complete task delivery.
- On a bedroom furnishing task, QAMC scored 4/5 under Detailed and 1/5 under Figure 14. Des2Gen scored 3/5 on both. The QAMC Figure 14 rationale treated the five author A/B assignments in reverse. Both original grades are retained.

## Protocol and artifacts

The Des2Gen arm uses a local two-call adaptation that gives the writer the ordered original sources together with predicted applicability. The archive supplies the original writer answers. The comparison retains both frozen Qwen project grading frames, each on the same roster and with the same service reference. Original generation windows and settings may differ. The study adds 68 successful grades, 316,732 reported tokens, zero new writer calls, zero retries and no reserve access. It gives a stronger development comparison and does not establish an official ranking.

- [Frozen design](PROTOCOL.md) and [registration](REGISTRATION.json)
- [Archive join and score driver](trial.py), [anonymous export](export.py), and [aggregation](summarize.py)
- [Anonymous outcomes](RESULTS.json) and [recomputed summary](SUMMARY.json)
