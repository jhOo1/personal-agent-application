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

### Does full Match establish that the family can use the menu?

A separate model reader saw the current request, both unlabelled histories and both unlabelled deliveries together. It saw no scores, method names or author labels, and judged all four cells in one sitting. This is a retrospective model reading of a single discovery family, with no human observations. We then compared its action-level judgments with the eight stored Qwen grading replies.

| History | Fresh ordinary, Detailed / Fig. 14 | Schedule, Detailed / Fig. 14 | Independent model reading |
|---|---|---|---|
| Family accepts only the simplest preparation | 6/6 · 5/6 | 6/6 · 6/6 | Both menus require multiple operations. The ordinary Monday requires preparing fish, a vegetable and a grain separately. Schedule Monday calls for blanching then stir-frying broccoli, and Friday calls for marinating then frying beef. The reader judged both unsuitable under a strict whole-meal interpretation. The history gives no numerical limit on preparation. |
| Family rejects repeating a vegetable on consecutive nights | 5/6 · 5/6 | 5/6 · 5/6 | Both are indeterminate. Ordinary leaves one Wednesday vegetable unspecified, schedule leaves Thursday unspecified. A compatible choice exists, as does a choice that repeats a neighbor. Neither text establishes an actual repetition. |

Both native templates credited the schedule writer on simplicity. Their agreement therefore does not settle whether the additional preparation is acceptable to the family. For the nonrepetition history, the archived grading explanations emphasize whether the preference visibly organizes the plan; the separate reader identified an unresolved ingredient that affects execution. Distinguish an action that violates the condition, an action with insufficient detail to verify it, and an action the judge considers insufficiently personalized. The scores above remain unchanged.

A single concrete, low-preparation menu with named, rotating vegetables could in principle serve both histories. Its feasibility and scores have not been tested. This one task provides no evidence that a new router can identify when reading history is necessary. For the next plan-generation comparison, record whether each proposed default and each unresolved option satisfies the applicable condition. Count unknowns separately and retain a matched ordinary writer. This development diagnosis contributes no new benchmark win.
