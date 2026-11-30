# Eight seed strategies on the shared training panel

The expansion is settled on 24 training source groups with one task per group. Across 192 Actor assignments there are 186 usable answers, four uncertain deliveries and two length failures, including previously recorded pilot attempts. The new run used 426 requests (144 Actors, 141 per scoring adapter), with 423 successful returns, two unknown usages and 1,534,909 known reported tokens. The 48 pilot assignments were reused. Scorer contract gaps, failed generation and delivery uncertainty remain in the allocated bounds.

The strict all-seed and Figure 17 intersection covers 18 tasks and 100 positions. Figure 17 gets 55 Detailed and 46 reconstructed Figure 14. None of the eight seeds leads Figure 17 on that intersection. On the 15 open-history tasks, `fulfill_and_check` is the one seed with an unambiguously positive allocated difference on both scores. All its open-history grades and the comparator grades are valid.

| Open-history comparison against Figure 17 | Detailed | Reconstructed Figure 14 |
| --- | ---: | ---: |
| `fulfill_and_check`, 15 common tasks | 47 → 49 / 90 | 42 → 44 / 90 |
| `people_first`, 15 common tasks | 47 → 52 / 90 | 42 → 41 / 90 |
| `satisfy_then_rank`, matched independently per track | 45 → 44 / 86 | 40 → 46 / 86 |
| `scoped_choice`, matched independently per track | 47 → 51 / 90 | 41 → 39 / 84 |

All changes for `fulfill_and_check` occur on C-containing tasks. In the bedtime audio task both answers already emphasize ad-free listening and avoid the screen. The seed adds specific story and music choices and a timed offline routine, while the two scores rise by one and two positions. In the children's room and shared dining room tasks it adds more detailed restrictions against decorative choices, with one point of increase in each score on both tasks. The current recipient's scope or the strength of the historical condition is disputed for both tasks, so neither case proves better memory use. The masked strict behavior audit found no candidate improvement on observed paired conditions, and observation gaps remain too large to rank the seeds on semantics. [Behavior review](TRAINING_BEHAVIOR_READOUT.md)

The frozen parent procedure picks `fulfill_and_check` for open-history overall performance, `people_first` for condition evidence, and `no_marking_default` for the A/B protection role. Parent roles guide the offline proposal; none is promoted on these tasks. The equal-opportunity reflective and score-only operators each successfully generated all three assigned instructions. The six full prompts are retained, and their candidate answer comparison runs on the same 15 open-history tasks while reusing Figure 17 for the closed branch.

[Original scores](TRAINING_SEEDS.json) · [Strict and paired summaries](TRAINING_SEEDS_SUMMARY.json) · [Proposals and call counts](OPTIMIZER_PROPOSALS.json) · [Exact proposed instructions](OPTIMIZER_INSTRUCTIONS.json)
