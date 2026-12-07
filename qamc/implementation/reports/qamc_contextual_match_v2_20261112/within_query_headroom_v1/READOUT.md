# How much could routing on the request alone recover?

We grouped the [five-system paired development rows](../integrated_external_league_v1/READOUT.md) by the identical serialized current task, including facts and context. Within each task we grouped identical source lists. Duplicate assignments with the same inputs contribute their recorded scores to a single endpoint decision. For each comparator, we ask how much a retrospective chooser could gain over frozen QAMC if it could switch once per task or separately for each distinct history. Both upper bounds use the original Match totals; neither chooser is deployable. Only tasks observed with multiple histories enter the gain columns.

| Alternative to frozen QAMC | Repeated tasks / assignments | Tasks with strict winner reversal on both templates | Detailed extra matches, task / history oracle | Figure 14 extra matches, task / history oracle |
|---|---:|---:|---:|---:|
| Reconstructed RP | 38 / 148 | 5 | 3 / 18 | 3 / 14 |
| IPE-C Figure 17 | 38 / 148 | 3 | 2 / 10 | 1 / 7 |
| Query-only writer | 38 / 146 | 1 | 12 / 19 | 10 / 12 |

A strict reversal means there is a history where the comparator leads on both grades and a different history where QAMC leads on both. For example, under the same family-trip request with Qingdao as destination, QAMC leads by 2 Detailed and 3 Figure 14 positions on one history, while RP leads by 1 on each template on another. In the bedroom furnishing request the corresponding margins are 2 and 1 for QAMC and 1 and 1 for RP. These contrasts compare complete graded deliveries. They do not identify which A/B/C position changed, and separate generated answers and grader noise can contribute.

**Decision.** A task-type switch between frozen QAMC and RP could recover at most three observed matches per template in these repeated tasks, even with perfect retrospective choice. A history-dependent switch could at most recover 18 or 14, with separate choices allowed across the two templates. This limits the case for investing in another request-only router between these endpoints. Neither the supply of alternative answers nor a visible, reliable way of choosing them is guaranteed for new inputs. The result leaves open improvements that generate a genuinely new answer.

Reproduce the aggregate using this directory's run.sh with the path to the privately restored research checkout. Passing --inspect as the second argument displays development query contrasts locally. [Numeric results](RESULTS.json). This analysis uses no new model calls or independent evaluation tasks.
