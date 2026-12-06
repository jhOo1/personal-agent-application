# Does a better task-only schedule cover multiple histories?

Keep QAMC-P. We generated six fresh answers, two per distinct request, and assessed each under every enrolled development history for that request. The schedule instructions improved the weekly-menu scores on both Qwen grading templates, but the pooled Detailed score and the all-ignore protection missed the registered threshold.

| Family | Histories / positions | Detailed ordinary → schedule | Figure 14 ordinary → schedule |
|---|---:|---:|---:|
| Chengdu family trip | 4 / 33 | 28 → 29 | 30 → 30 |
| Weekly family dinner | 6 / 35 | 31 → 33 | 30 → 33 |
| Qingdao coastal trip | 6 / 42 | 34 → 30 | 30 → 33 |
| Total | 16 / 110 | 93 → 92 | 90 → 96 |

Perfect task counts were 4 → 5 on Detailed and 3 → 5 on Figure 14. Across the three all-ignore histories, both tracks went from 3/3 perfect tasks to 2/3. All outcomes were available. Sixteen grades per arm cover three task inputs; the analysis does not treat sixteen histories as independent generations.

The schedule menu gave seven daily meals with concrete preparation steps. Thursday still used unspecified seasonal vegetables. Under the simplicity history (085), ordinary scored 6/6 and 5/6 and schedule scored 6/6 on both. Under the adjacent-vegetable history (142) both new menus scored 5/6 on both. Thus the new shared answer did not pass both histories that motivated the experiment. The original archived query-only reference passed five of the six menu histories on both tracks (34/35 positions on each); it missed the simplicity history. The new schedule passed four of six. An improvement against a fresh draw does not establish an improvement against the archived task-only reference.

The receipt check bound the 32 writer assignments to six physical writer calls and reconstructed all 64 logical grading messages, which corresponded to 44 distinct physical grades. All 50 requests returned OK, reporting 202,760 tokens. The outer dispatcher's slot count for writers precedes physical deduplication. No recovery requests were sent. This is a task-only writer screen using exposed data and project Qwen graders. It supplies no basis for a broad writer change or an official benchmark claim.

[Scores by history](RESULTS.json) · [Verified message counts](BINDINGS.json) · [Protocol](PROTOCOL.md) · [Earlier fixed-answer crossover](../applicable_pair_crossover_v1/READOUT.md)
