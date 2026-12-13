# Where the 60 fixed-writer profiles change

An exploratory replay after the main contrasts in 0c8e195c. Run `python -B scope_steps.py` in this directory. It reads the seven existing arms. No new model calls. Given a nonempty compiled history, use the exact observed planned full control. Otherwise use the exact observed planned empty control. This keeps QAMC's original access decision and replaces all further evidence selection and instruction writing with passing the full history. It is an access-matched control, with the original routing cost, not an independent cheap reader. All 41 closed cases have identical empty and compiled packets. The other 19 see the full control at this intermediate step.

| Grader | Input | Exact A | Exact B | Exact C | Total | Drive used | Suitable |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GLM | Full | 5 | 3 | 4 | 12 | 18 | 59/60 |
| GLM | Access only | 14 | 6 | 4 | 24 | 18 | 57/60 |
| GLM | Compiled | 14 | 6 | 9 | 29 | 19 | 58/60 |
| DeepSeek | Full | 5 | 4 | 5 | 14 | 18 | 55/60 |
| DeepSeek | Access only | 15 | 9 | 5 | 29 | 18 | 52/60 |
| DeepSeek | Compiled | 15 | 9 | 10 | 34 | 19 | 53/60 |

Each group has 20 questions. The first step adds 12 and 15 net exact answers on A/B. Both graders see the same five further corrections on C (construction pool indices 8, 62, 148, 164 and 181). On each, the planned full writer already expresses the decisive preference along with at least one Ignore record. The compiled writer sees only that single decisive record and expresses no Ignore items. Both changes after access are joint changes to the selected records and their attached uses.

The second step has five winning questions and no losses with the original no-credit convention for a missing use grade (two-sided exact question sign test p=0.0625). Giving the unresolved GLM A profile credit under the full input would introduce one loss, leaving four net corrections. The five corrections describe a sample, not two independent replications. Each of the 18 visible Drive inputs yields 17 or 18 target uses, of which only 7 or 9 are fully correct. Of the 54 background records within this subset, 26 also reached the writer. The script reports the other conditions on the same selected set. Interpreting visibility as treatment would condition on an intermediate outcome.

Labels and interpretation follow RESULTS.md. The comparison holds task and writer fixed. Pool-based exact use and task suitability measure different properties.
