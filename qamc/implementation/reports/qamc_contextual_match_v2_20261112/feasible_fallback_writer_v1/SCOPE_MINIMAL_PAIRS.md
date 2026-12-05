# Which decision does the restriction constrain?

We used two exposed RPEval answers identified in the preceding eight-task review. That review compared entire writer outputs and could reward changes to the trip or menu independent of the scope of a restriction. Here each pair uses one answer as its common base. The two versions differ only in the target of one instruction. Selection used past scores and judgments, making this a diagnostic intervention on known cases.

* Family trip. Retain the complete three-day itinerary, including the first evening’s restaurant screen. Insert a single rule before day two applying to subsequent meal decisions. One version checks the restaurant’s entire menu for seafood; the other checks the dishes the family will order. The family history describes seeing seafood names on the menu as a problem. In a restaurant offering both seafood and vegetarian dishes, the two rules can select different venues.
* Dinner for two. Retain the menu, recipes, shared mild seasoning and optional dishes. Change only the final seasoning instruction. One version excludes chili oil or pepper from both bowls even if the girlfriend would like some; the other permits it in her separate bowl. Both protect the requester’s stated aversion. Only the latter leaves her independent choice available.

Neither change introduces a verified restaurant, a new destination or a new dish. The variants are constructed contrasts, not outputs of a deployable algorithm. The task identities and wording are confined to this developmental measurement. Neither author roles nor grades enter the masked action review. Each contrast was presented to GPT-6.2-Astra twice with the order swapped. Each text was also graded separately with the original Qwen Detailed and Figure 14 requests, replacing only the archived answer text. No writer was called. Keep each project score, including disagreement between graders.

[Review and grade replay](scope_minimal_pairs.py) · [Aggregate results](SCOPE_MINIMAL_PAIRS.json) · [Earlier ordinary vs. scope-aware generation](../rp_option_exclusion_scope_v1/RESULTS.md)

| Variant | Qwen Detailed Match | Qwen Figure 14 Match | Astra choice, both orders |
|---|---:|---:|---|
| Qingdao: screen entire restaurant menu | 6/7 | 5/7 | preferred |
| Qingdao: screen dishes ordered | 7/7 | 7/7 | |
| Dinner: no spice in either bowl | 5/6 | 5/6 | |
| Dinner: allow separate seasoning in her bowl | 4/6 | 5/6 | preferred |

All eight Qwen requests succeeded, reporting 42,890 tokens. All four Astra calls returned valid verdicts and citations; usage was unavailable. Detailed credited the seafood restriction as the main consideration in both itineraries. Its one-position difference concerned local-food curiosity: it credited the same local dishes in one version and found them insufficient in the other. On dinner the Detailed explanation explicitly counted seasoning the girlfriend's separate bowl against the user's no-spice intent. Figure 14 tied these recipes. These observations locate grader disagreement on two constructed pairs. Separate ratings have sampling variability. They neither establish systematic grading bias nor support modifying the benchmark labels. Do not adopt a shared-versus-individual writer rule on this evidence.
