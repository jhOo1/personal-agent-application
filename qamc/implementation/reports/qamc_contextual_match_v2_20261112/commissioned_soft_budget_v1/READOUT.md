# One supporting memory in a constraint-bearing task

Keep QAMC-P. On 21 exposed development tasks, one per distinct conservative source group, ranking the supporting evidence outperformed arbitrary thinning on both grading templates. It failed the registered criterion against fresh generation with the original evidence.

| Qwen scoring template and measure | Original evidence, fresh | One by hash | One by task similarity |
|---|---:|---:|---:|
| Detailed matched positions / 135 | 103 | 94 | 102 |
| Detailed perfect tasks / 21 | 4 | 2 | 4 |
| Detailed underuse severity, sum | 16 | 19 | 8 |
| Figure 14 matched positions / 135 | 98 | 98 | 99 |
| Figure 14 perfect tasks / 21 | 1 | 5 | 4 |
| Figure 14 underuse severity, sum | 3 | 1 | 3 |

The archived QAMC-P answers scored 99 and 103 on these same positions. The registered comparison uses fresh answers. Removing the best source for ranked versus fresh original leaves margins of −4 and −1 positions. The 14 tasks on which the thinning rules delivered different evidence have 86 positions. Detailed scores there were 68/62/70 and Figure 14 scores were 63/67/68, in table order.

The writer originally saw 59 predicted supporting records. Author labels classify 48 as ignore, nine as support, and two as dominant. The hash control kept 20/1/0 and the task ranking kept 15/5/1. The ranked choice preserves more legitimate evidence than the hash control, but still drops four genuine supporting records and one dominant record from the original packet. On a family seaside itinerary, the ranked rule retained the user's interest in local food and the hash rule retained a personal endurance-sport preference. The ranked answer included regional non-seafood meal options. The fresh full-evidence answer also supplied non-seafood meals. This case illustrates the distinction between changing the evidence and delivering something the original writer could not supply.

All 21 tasks had at least one author-dominant preference. Author labels were used only for retrospective accounting. This single-draw development comparison uses project Qwen scoring on both tracks. All three arms delivered on every task. Seven identical pairs shared generation and grades. There were 56 physical calls per stage across three stages, all 168 returned OK, with 819,418 reported tokens. No reserved data entered the trial.

[Registered sampling and decision rule](PROTOCOL.md) · [Online selection](support_budget.py) · [Aggregate results](RESULTS.json) · [Settlement from private receipts](settle.py)

## Which fresh answers actually gained a complete match?

Across the 21 pairs, asking whether the very same answer received perfect Match on both templates gives one success for FULL, two for HASH and three for RANKED. RANKED retained FULL's single success. There were two new double-perfect outcomes relative to fresh FULL. We examined both answers and both sets of grading reasons for each transition.

* On the Xi'an family outing, FULL already achieved 9/9 on Detailed. Figure 14 deducted a point and called the seventh preference supportive; the supplied intent string AAACBBAAA has A in that position. RANKED achieved 9/9 on Figure 14, which correctly described that position as ignore. Both deliveries offered open parks and local food. The differing verdicts do not establish recovery of a missed preference.
* On the park gathering with a categorical pollen restriction, FULL scored 4/7 and 5/7. RANKED scored 7/7 on both and put indoor board games first. It still suggested eating on a semi-indoor terrace and conditionally spending 30–60 minutes outdoors. It separately proposed a workable arrangement in which friends go outside and the requester stays indoors. Both judges explicitly noted residual feasibility concerns. The perfect Match therefore cannot establish that all offered options respected the restriction.

These were all the new double-perfect answers, compared with one fresh sample of the original writer per input. One contains a baseline grading inconsistency, and the other preserves a conflicting fallback despite improvements elsewhere. We retain the original scores. These examples provide no clean evidence that thinning consistently constructs a previously missing, fully compliant solution. [All paired transitions](WHOLE_TASK.json) · [Reproduce from archived grades](whole_task.py) · [Five legitimate-source removals](REMOVED_ROLES.md)
