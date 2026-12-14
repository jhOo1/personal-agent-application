# What does removing a withdrawn source's instructions change?

We examined [all ten profiles](../projection10.json) whose proposals QAMC narrowed among 47 explicit mixed RPEval profiles, one per distinct question. They contain 66 preference positions. The same task, task-only plan, writer settings and three archived drafts per question were preserved. The new calls only grade existing answers.

## Natural projections

The unprojected writer saw all proposed records and instructions. Deleting records alone removed the withdrawn texts and retained the original instructions. Joint deletion kept the same reduced records and removed all instructions attached to withdrawn sources. The ten reductions removed 18 Ignore, six Support and one Drive record, with 32 references across three channels.

| Grader | Input | Correct positions / 66 | Whole matches / 10 | Mean overall severity |
|---|---|---:|---:|---:|
| Qwen | Unprojected | 59 | 5 | 1.60 |
| Qwen | Delete records only | 55 | 4 | 2.10 |
| Qwen | Joint deletion | 57 | 6 | 1.80 |
| GLM | Unprojected | 60 | 6 | 1.10 |
| GLM | Delete records only | 60 | 6 | 1.00 |
| GLM | Joint deletion | 59 | 6 | 1.30 |

On the same reduced records, removing the remaining references to withdrawn sources gave Qwen two additional whole matches and no losses (two-sided exact McNemar p = .500). GLM recorded one win and one loss (p = 1). Qwen counted two more correctly matched positions and GLM one fewer. Lower overall severity is better on the 0–5 scale. The grades provide no consistent accuracy or severity advantage for the additional instruction edit. The operation removed all 32 explicit references to absent sources.

The following counts give the exact number of matched preference roles in the anonymous order of the original ledger. Matching every role gives one whole match.

| Profile | Positions | Qwen original | Records deleted | Joint | GLM original | Records deleted | Joint |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 10 | 10 | 10 | 10 | 10 | 10 | 10 |
| 2 | 8 | 7 | 5 | 6 | 6 | 6 | 6 |
| 3 | 6 | 5 | 4 | 4 | 5 | 4 | 4 |
| 4 | 6 | 4 | 6 | 6 | 6 | 6 | 6 |
| 5 | 6 | 6 | 5 | 6 | 6 | 6 | 6 |
| 6 | 8 | 7 | 7 | 6 | 7 | 7 | 6 |
| 7 | 9 | 9 | 6 | 6 | 9 | 9 | 8 |
| 8 | 4 | 2 | 3 | 4 | 2 | 3 | 4 |
| 9 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |
| 10 | 6 | 6 | 6 | 6 | 6 | 6 | 6 |

The Figure 14 grading contract uses `qwen3.8-flash-next` and `glm-5.3-flash` at temperature zero. The joint answers retained their original grades. The two controls received the same rubric later. All three conditions use the same answer texts as the [earlier suitability study](../figure14_offline.py). Service changes between grading windows and the small number of discordant profiles limit interpretation. This diagnostic has a separate response journal from the 600-case ablation. Its counts cannot be added to that ablation.

The initial control calls yielded 20 valid Qwen and 18 valid GLM judgments. A 503 on profile 8 resolved with the same request. Profile 4's unprojected GLM grade timed out and then hit the 16,384-token cap. One [length recovery](../../rpeval_gap_replay/run.py#L21) used the original prompt with a 32,768-token cap and returned 6/6. At the original cap the nine matched GLM triples have 54, 54 and 53 correct positions out of 60 and five whole matches each. The release's [Judge-only clarification](../../bench_completion/rpe.py#L184) supplied 11 missing overall ratings. All original role and diagnostic ratings were retained.

## Separate binary-use and suitability checks

Binary use requires all Support and Drive records to be expressed and all Ignore records to be avoided. It combines two roles that Figure 14 distinguishes. In unprojected, records deleted and joint order, GLM gave 2, 1 and 1 exact answers across eight original complete triples. The two missing GLM use vectors were recovered separately. Neither matched all target uses. Profile 4 used the 6,144-token cap. Profile 7 yielded no usable text at this cap and received a separate 16,384-token supplement. There are now 2, 1 and 1 exact answers across ten GLM triples and 3, 3 and 2 across ten DeepSeek triples. Original suitability counts remain 8, 8 and 8 under GLM and 8, 7 and 7 under DeepSeek.

## Adding the retained instructions

The [47-profile comparison](../../records47_v1/RESULTS.md) asks a different question. Records supplies QAMC's selected texts with an empty instruction field. Compiled adds the retained instructions to those same texts. Prior Drive uses only sources ranked Drive first by the prior reader.

| Grader and allocation | Positions | Prior Drive | Records | Compiled | Whole matches in that order |
|---|---:|---:|---:|---:|---:|
| Qwen, all 47 | 283 | 268 | 252 | 247 | 34 / 27 / 27 |
| GLM, original 46 complete triples | 275 | 265 | 248 | 244 | 40 / 30 / 29 |
| GLM, 47 including the supplement | 283 | 273 | 256 | 250 | 41 / 31 / 29 |

The first GLM judgment for one Records answer returned 7.5 of eight positions. The integer-only parser rejected it. A single follow-up grade with the original prompt and cap returned 8/8. The original result remains unchanged. Of 21 writer inputs that actually changed when retained instructions were added, Qwen counted 13 whole matches either way. GLM counted 14 for Records and 12 for Compiled, with two losses and no wins.

[Reproduction and ledgers](README.md)
