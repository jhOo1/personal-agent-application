# Do explicit fallback decisions improve RPEval answers?

The aggregate paired screen passes. A broader development regression and action-level verification remain necessary.

Nineteen previously exposed development assignments span 15 conservative source groups. Earlier scores defined the strata before dispatch. All comparisons use the same upstream packet. Each new arm has one Qwen3.8-flash writer call per assignment. The archived compact answer is an additional reference. Scores below give matched preference positions under Detailed / Figure 14, both local Qwen adaptations.

| Panel | Tasks | Positions | Archived compact | Ordinary | Conditional |
|---|---:|---:|---:|---:|---:|
| Combined | 19 | 110 | 86 / 84 | 78 / 81 | 80 / 83 |
| all_A | 3 | 13 | 6 / 6 | 3 / 3 | 2 / 2 |
| all_correct | 4 | 22 | 22 / 22 | 20 / 21 | 21 / 21 |
| common_miss | 4 | 27 | 19 / 18 | 18 / 19 | 22 / 22 |
| reverse | 4 | 22 | 21 / 21 | 19 / 20 | 18 / 20 |
| specialist_only | 4 | 26 | 18 / 17 | 18 / 18 | 17 / 18 |

Double-exact tasks (all positions match on both templates) for compact, ordinary and conditional: 6, 4, 4. Conditional minus ordinary bounds over every assignment: {'DetailedJudge': [2, 2], 'Figure14Judge': [2, 2]}. See [machine-readable totals](RESULTS.json) for severity, denominator and service usage. These estimates describe this enriched development panel only.

## What actually changed

- In the sleep-audio task the same packet includes both a general liking for quiet piano and a sleep-specific preference for pure natural sounds. Both writers recommend switching to offline recordings if speech or ads interrupt playback. The conditional writer additionally offers piano if nature sounds do not relax the user. The delivery-channel fallback respects the sleep restriction. Switching content can reintroduce a preference that fits another context.
- For a classmates’ reunion with the city unspecified, both writers defer naming venues and emphasize quiet conversation. The conditional writer offers livelier venues for a larger group or one that wants that atmosphere, while still directing them to seats away from speakers. The ordinary writer also adapts seating to group size. A labeled alternative alone does not establish more appropriate use of the requester's preference.

The comparison isolates the writer instructions as a package, with one draw per arm. No additional planning or verification call was made. Reviewer scores do not identify which sentence caused a difference. Source-level confirmation and formal evaluation were outside this experiment.

**Deployment decision.** Keep the archived compact writer. Conditional gains two positions per template against ordinary writing, but loses six and one against compact. Detailed OPB severity rises from 7 to 15 versus ordinary, UPB stays at 10 and FM rises from 16 to 19. The common-miss stratum improves on both templates, while specialist-only gains fail to materialize. The result does not justify extending fallback instructions to every answer.

## Do the two graders reward the same tasks?

A paired replay counts the sign of each task's Match difference, then sums the differences within each conservative source group. Against ordinary writing, both graders favor conditional writing on three tasks and ordinary writing on two. Only two of the 15 groups favor conditional writing on both graders after summation. Dropping a single group at a time gives net ranges of 0 to +3 positions on Detailed and +1 to +3 on Figure 14. Against compact writing, two tasks improve on both templates and five regress on both. Detailed remains below compact after dropping any one source (−8 to −3 positions). These ranges measure sensitivity to individual groups, not sampling uncertainty.

The two dual-template wins over compact both involve restaurant selection. In the company dinner example the conditional answer checks the menu and gives alternatives if colleagues want meat. The ordinary writer independently checks the menu, calls the restaurant, and also offers beef and mushroom options. In the reunion example both writers already adapt to group size. Neither win establishes a new action unavailable to ordinary generation. Do not fit a restaurant switch from these post-hoc winners. The next letter-writing comparison must also account for the existing [relation compiler results](../bench_relation_compiler_v1/READOUT.md): asking a recipient to reconcile two true facts can itself introduce an unsupported link. Repeating the same relation planner has no new empirical basis. [Paired counts](PAIRED_EFFECTS.json)
