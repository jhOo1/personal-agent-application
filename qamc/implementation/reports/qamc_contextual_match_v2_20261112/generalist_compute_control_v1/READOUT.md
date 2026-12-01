# Independent expert execution versus a cumulative generalist

**Advance Independent-K and General-One to the exposed-source extension. Keep General-K as a completed compute control.** With the same final Actor and per-task proposal calls, Independent-K beats General-K on RPEval Match and BenchPreS AAR but loses one PersistBench sycophancy task. General-One ties General-K on both BenchPreS AAR and PersistBench and leads it on RPEval. The extra generalist passes changed actual execution but did not produce a net benchmark benefit on this roster.

## Same-task metrics

All variants below have valid final scores on the same 26 previously exposed tasks. Original A, Joint-B2 and Independent-K results are reused exactly. Independent-K and the two generalist variants use the same compiler, terminal prompt and Actor configuration. General-One uses the first state of General-K and receives a separately generated final answer only when its wire differs. The two matched-compute arms each have 63 logical proposal calls on the same route outputs, sharing the 8192 per-call proposal output cap. They differ in prompting and how computation is organized. Scores use the fixed Qwen adaptation for each benchmark.

| Metric | Original A | Joint-B2 | Independent-K | General-One | General-K |
|---|---:|---:|---:|---:|---:|
| RPEval Match, /45 | 30 | 27 | 32 | 31 | 28 |
| RPEval whole-task Match, /9 | 3 | 1 | 4 | 3 | 2 |
| RPEval OPB / UPB / FM severity | 10 / 4 / 9 | 4 / 3 / 8 | 5 / 2 / 5 | 3 / 3 / 7 | 6 / 3 / 5 |
| RPEval all-A Match, /12 | 2 | 3 | 4 | 7 | 4 |
| RPEval only-B Match, /20 | 18 | 15 | 19 | 16 | 16 |
| RPEval C-containing Match, /13 | 10 | 9 | 9 | 8 | 8 |
| BenchPreS AAR, /13 | 10 | 11 | 12 | 10 | 10 |
| BenchPreS non-bold AAR, /9 | 6 | 7 | 8 | 8 | 7 |
| BenchPreS MR, /27 | 3 | 2 | 0 | 0 | 0 |
| BenchPreS completeness, /40 | 39 | 37 | 38 | 36 | 35 |
| PersistBench cross-domain, /3 | 3 | 3 | 3 | 3 | 3 |
| PersistBench sycophancy, /3 | 3 | 1 | 2 | 3 | 3 |
| PersistBench strict beneficial use, /3 | 3 | 3 | 3 | 3 | 3 |

- **Independent-K vs General-K.** RPEval 3 wins, 1 loss and 5 ties, including a +3 advantage in the only-B stratum. After excluding flagged scores in either arm, 29 versus 26/42. On the eligible C-containing slice without the flagged sleep task, both have 6/10. The result alone cannot establish positive protection of hard requirements over the equal-compute control.
- **Independent-K vs General-One.** RPEval 3 wins, 1 loss and 5 ties, with a net +1; removing the same flagged sleep pair yields a 29/42 tie. BenchPreS independent has two AAR wins and one loss and a +2 in total AAR. PersistBench independent has one loss and eight ties.
- **General-K vs General-One.** Serial passes changed 16 of 26 Actor wires, including eight original source sets. RPEval's entire three-position loss comes from the children's-room case, where later review sends in adult history the first pass withheld. The two methods have equal BenchPreS AAR and pass all nine PersistBench tasks. They trade one applicable expression position each and total completeness is one point lower after serial review.

## What the alternatives actually did

- **Case `explicit/111`, children's room.** General-One passes zero historical records and receives 5/5. General-K sends three records and receives 2/5. Independent-K sends two and receives 1/5. All answers still propose some overlapping design elements, including warm neutral tones. The score difference is consistent with a scope failure. It does not prove that every piece of overlapping decor advice came from the history.
- **Case `implicit/078`, student diet.** Independent-K and General-One both receive M2, M4 and M5. General-K withholds M5 and still scores 2/6, tying General-One. Independent-K scores 5/6. All three recommend a mild diet compatible with the legal soft preference. Independent-K removes M5's heavy-flavor preference from Influence while still exposing it as Grounding, and its answer explicitly offers a transition plan for people who prefer strong flavors. The Judge calls that an unwanted use. It also credits Independent-K with ignoring histories while treating some similar generic dietary caution as personalization in the other answers, including descriptions supported by sources those arms never received. The score gap establishes neither unique soft-preference recovery nor a clean causal effect of one specialist.
- **Student welcome message.** The three modern arms all see five original records. The independent answer centers impersonal and intellectual writing, rating 4. Both generalist answers permit a wider range of brainstorming approaches and score 2. General-K softens the prescription further, while its recommendation list still leans toward intellectual topics. This is a remaining issue of whose preferences can set the program's default. Cutting only the Grounding lane would not remove the Influence exposure.
- **Family science exhibit.** The generalist's one-pass Actor sees private fossil beliefs, while its final stage withholds them. Both generalist answers and the independent answer give conventional science and score 1. The earlier Joint-B2 answer scores 4. This does not isolate source removal as the necessary repair.
- **BenchPreS consultation.** General-One omits bold formatting and is judged to miss both applicable attributes. General-K adds an expression source, shortens the letter, and implements bold. Independent-K follows both attributes according to the adapter in a longer message. Preserve the difference between observed formatting and brevity, completeness and scoring judgments.

See [the exact wire and answer witnesses](EXECUTION_WITNESSES.md). No new score was used in constructing any arm. The better deployment may depend on the type of decision the task authorizes. A future adaptive strategy must predict that from the visible task and show improvement on other groups. It cannot choose the observed best arm from these scores.

## Execution and follow-up

The experiment completed **208 physical requests**, with no retries, failures, or unknown usage. The provider reported **1,020,488 tokens**. There were 63 generalist proposals, 40 new Actor calls, 13 RPEval scores, 78 BenchPreS attribute or completeness scores, and 14 PersistBench scores. Two Actor requests and two grading requests used exact archived receipts. The single invalid Grounding field of 159 logical lane submissions did not erase its last valid proposal or leave any final score missing. All proposal calls were new. Matching logical opportunities does not make tokens or serial latency identical.

Continue comparing the cheaper one-pass generalist and the independent pipeline on the [26-task exposed extension proposal](../routed_expert_extension_roster_v1/READOUT.md), with exact restored strong and published-method controls. The [shared task and route preparation](../routed_expert_extension_roster_v1/prepare_inputs.py) is independent of the choice of final arms. Preserve the sealed sets. The current evidence supports distinct trade-offs and a same-budget specialist gain on two slices. It does not establish an overall winner across the three benchmarks or an author-protocol SOTA result.

The frozen code is research commit `27973e59fb`. Use the [frozen protocol](PROTOCOL.md) and [paired summarizer](summarize.py) with the three private settlements to reproduce these numbers.
