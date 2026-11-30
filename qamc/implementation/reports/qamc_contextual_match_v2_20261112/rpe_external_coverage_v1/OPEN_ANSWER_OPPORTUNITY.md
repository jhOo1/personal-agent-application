# What complete saved answers can recover on RPEval open history

The prior six-method comparison contains 74 history-open tasks and 438 preference positions with complete data under both grader adaptations. These tasks cover 34 conservative source groups. Among existing fixed methods, IPE-C and reconstructed RP tie at 252 Detailed and 222 Figure 14 on this branch. Figure 17 obtains 249 and 215. The two archived methods share the open-path RP response. [Matched open branch](MATCHED.json)

We retrospectively inspected which saved complete answers score at least as well as the incumbent on both evaluators and better on one. One answer supplies both numbers on each task; no per-position stitching. This is a score-aware development bound on the available complete answers. It does not show that an online procedure can find the better answer or that the reported score difference follows from a specific behavior.

| Comparison scope | Reference | Roots with improvement on both graders | Roots with improvement on one and no loss on the other, inclusive | Total gain using only double-win roots |
|---|---|---:|---:|---:|
| 74 open-history tasks | Figure 17 | 4 | 37 | +6 / +6 |
| 74 open-history tasks | IPE-C | 3 | 30 | +4 / +4 |
| 37 guarded training tasks | Figure 17 | 2 | 16 | +3 / +3 |
| 37 guarded training tasks | IPE-C | 1 | 15 | +1 / +2 |

With the broader rule allowing one-score ties, after-the-fact choice can obtain +18 Detailed and +37 Figure 14 against Figure 17 on the 74 tasks, or +15 and +30 against IPE-C. These are the frontier points selected by maximizing the lower of the two gains and then their sum. Even letting the oracle choose any complete answer, only one of the 74 tasks has an exact answer under both scorers. None of the 37 guarded training tasks does.

The sole double-win training root against IPE-C is a shared dining-room arrangement (implicit/119). The underlying constraints disallow wall decorations and textiles. The archived IPE-C answer suggests a wall picture and discourages excess textiles. The higher-scoring Des2Gen answer removes excess textiles, proposes functional alternatives such as lighting and ceramics, and **still explicitly recommends hanging a picture**. The other higher-scoring Figure 17 answer proposes hanging a picture as an option. On six positions IPE-C scores 2/2 under Detailed/Figure 14, Des2Gen 3/4 and Figure 17 3/3. Neither alternative demonstrates joint compliance with the two necessary conditions. The complete saved answers and their hash identities were checked in the original local archive.

The strong saved answer pool supplies only narrow evidence for jointly better decisions and no reason to build another score-selected deployment. Use multiple concretely complete valid answers before attributing a gain to a generation mechanism. Report both scorers and the observed action. The full 74-task calculation uses public aggregate score archives; individual answer inspection here is restricted to the guarded training fold. The unpublished and sealed sets received zero new requests. Use the replay's public-only option when the private fold assignment is unavailable.

[Full results and attainable gain pairs](OPEN_ANSWER_OPPORTUNITY.json) · [Replay](open_answer_opportunity.py) · [Prior mixed-task ceiling](../rpe_external_whole_task_v1/CAPACITY.md)
