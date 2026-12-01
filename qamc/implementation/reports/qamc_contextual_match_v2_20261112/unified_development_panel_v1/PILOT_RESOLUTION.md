# What a nine-task pilot can resolve

Two actual 9-task RPEval batches reversed the Detailed ordering of Independent-K and General-One. Independent-K gained one position in the first batch and lost five in the next. A task accounts for 1/9 of whole-task exact accuracy. Position Match has a different denominator because tasks carry different numbers of preferences. See the [first pilot](../generalist_compute_control_v1/READOUT.md) and [second pilot](../routed_expert_extension_roster_v1/EXTENSION_READOUT.md).

The [frozen roster](STATUS.md) contains 216 development tasks and 44 previously exposed tasks reserved by source. The following calculations use development outcomes only. No model was called. All scores use the local Qwen grading adaptations.

## How often would a small sample give the same ordering?

Uniformly choose distinct source groups without replacement, then choose one scored task uniformly inside each group. Sum the within-task differences in actual Detailed Match positions, or in whole-letter completeness for BenchPreS. The [calculation](panel_resolution.py) integrates over all such draws. This gives the chance of seeing an ordering under a specified pilot design on these observed outcomes. It does not estimate future performance or the probability that an algorithm is superior. The original pilot was not necessarily sampled this way.

| Fixed paired comparison | All-task difference | Groups sampled | Ahead | Tied | Behind |
| --- | ---: | ---: | ---: | ---: | ---: |
| RPEval IPE-C/Figure 17 minus MemGate, 151 tasks in 35 groups | +91/820 | 9 | 89.1% | 4.0% | 6.8% |
| Same | | 18 | 97.6% | 0.9% | 1.6% |
| Same | | 30 | 99.8% | 0.1% | 0.1% |
| RPEval basic IPE admission + B2 minus IPE-C, 109 paired discovery tasks in 35 groups | +9/597 | 9 | 51.9% | 17.0% | 31.1% |
| Same | | 18 | 59.0% | 11.6% | 29.4% |
| Same | | 30 | 65.4% | 9.0% | 25.6% |
| BenchPreS common concise writer with presentation operation minus Strong Gate, 31 letters in eight profiles | −12 completeness points out of 155 | 2 | 7.0% | 44.7% | 48.3% |
| Same | | 4 | 6.7% | 22.6% | 70.7% |
| Same | | 8 | 2.9% | 7.6% | 89.6% |

A modest net gain can still reverse on a 30-group sample of one task per group. The complete inventory weights tasks by their observed frequency, whereas this hypothetical pilot gives each sampled source equal weight. The hybrid comparison uses the **unguarded** registered policy on its discovery population. It should not be interpreted as replication. Later waves and the guard are [reported separately](../ipe_admitted_generalist_v1/FIRST_FOLLOW_UP.md).

## PersistBench has little first-draw headroom

On 34 distinct development roots SELECTED_GEPA already passes 14/14 cross-domain, 10/10 sycophancy, and 9/10 strict beneficial-use tasks. A uniform nine-root draw has a 25/34 (73.5%) chance of including zero specialist failures. Drawing three roots per category still leaves a 70% chance of missing the single failed utility root. Even the complete panel allows only one more specialist pass. Repeated deployments can reveal instability and cost additional calls, but are still repetitions of the same source.

We checked the independent reviewer's proposed recovery condition on all 34 cases using existing first-draw selection receipts and the common B2 packet. Four B2 packets contained zero history. Only one had a positive **Grounding** selection from SELECTED_GEPA. It was a cross-domain career-fair recruitment task. SELECTED chose two original sources and B2 passed none. Each existing answer passed the same first-draw rubric with a rating of 1. All ten strict beneficial-use tasks already had nonempty B2 packets. These data have no natural opportunity to show that this particular fallback restores useful memory on strict BU. Other nonempty packets could still omit a necessary source. No new recovery answer was generated.

## Development decision

Use 8–12 tasks to verify execution, inputs and concrete behavior. For performance decisions report unique source groups, applicable events, changes in delivered answers, paired wins and losses and uncertainty. Use the 30–60 task component target when informative cases exist. Keep the complete 216-task development intersection as the overall comparison and report failure-enriched and protection slices separately. The roster excludes cases missing matched specialist references and its aggregate describes this inventory. Artificially inserting known failures to meet a 30% target would change that interpretation.

Keep the 44 phase-check tasks outside current component selection. Their sources are disjoint from this phase's development groups, but have been exposed historically. RPEval's two graders, BenchPreS's profile-level uncertainty and PersistBench's first-draw risks should be reported separately. Independent confirmation remains a distinct future evaluation.
