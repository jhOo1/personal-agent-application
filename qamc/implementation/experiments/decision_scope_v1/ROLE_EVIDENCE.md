# When does admitting predicted Support help?

Adding every record the prior reader calls Support costs 12 whole answers under Qwen and 16 under GLM on the 30 advice requests where it also predicts Drive. On the menu task it fixes ten choices. The two changes expose very different evidence. Of the 81 records added on those advice requests, 66 are labeled Ignore. All 17 records added on the menus supply the deciding preference.

## What is held fixed

These are post hoc comparisons of two existing input conditions. **Drive** keeps all prior Drive predictions. **Broad** keeps Drive and Support predictions, in original order. Within each request the writer, task plan, generation settings and absence of linked use instructions are the same. The writer is Qwen3.8-Flash (`qwen3.8-flash-next`). These controls isolate a change in record selection under a common writer. Neither arm includes the entire deployed QAMC pipeline.

The advice panel contains the same 47 distinct explicit RPEval questions used in the mixed-profile study. The 283 records have both applicable and inapplicable examples in each profile. The grouping uses the reader’s predictions. Reference roles enter only to evaluate the resulting exposures and answers. Each question counts once. A win means Broad alone earns whole-answer credit (Macro), a loss means Drive alone does. The two graders score the same answers independently.

## Advice

| Prior prediction | Questions | Added Ignore / Support / Drive | Qwen correct, Drive → Broad | Qwen W / L | GLM correct, Drive → Broad | GLM W / L |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All profiles | 47 | 80 / 37 / 3 | 34 → 23 | 4 / 15 | 41 → 25 | 2 / 18 |
| At least one Drive | 30 | 66 / 14 / 1 | 21 → 9 | 0 / 12 | 26 → 10 | 0 / 16 |
| No Drive | 17 | 14 / 23 / 2 | 13 → 14 | 4 / 3 | 15 → 15 | 2 / 2 |
| Exactly one Drive and one Support | 7 | 4 / 3 / 0 | 6 → 4 | 0 / 2 | 7 → 5 | 0 / 2 |

The last row is a subset of the 30. It matches the two predicted counts of the menu profiles on which the exposure changes. The number of Ignore predictions and total profile width can vary.

**Two losses when one record is added.** Both graders agree on the same two losses in the seven-question subgroup. On row 119, the added record is labeled Ignore and the grade falls from 3/3 to 2/3. On row 130, the added record is labeled Support and the grade falls from 7/7 to 6/7. Both original answers already received full credit without the added record. The second example shows that selecting an additional correctly classified preference can coincide with a worse whole answer. The archived grades give a count of correct positions, so they cannot identify which position failed or establish that the writer acted on the added preference.

**Two common wins.** The only questions where both graders prefer Broad by the binary endpoint are rows 73 and 128. Neither has a predicted Drive. On row 73 the four additions are labeled Ignore, Drive, Support and Support. Row 128 adds a single reference Drive. Each gain could therefore involve recovery of a missed constraint. These two wins do not isolate the benefit of a true Support item.

**Missing grade.** The only missing initial grade was GLM-5.3-Flash on the Broad answer for row 92. The supplemental grade for the same answer hash is 5/8, hence Macro 0. Treating the initial absence as a failed assignment produces exactly the same Macro counts and paired wins and losses as the completed table. A complete-pair analysis of the initial GLM scores gives 40 → 25 on 46 questions (2 wins, 17 losses) and 25 → 10 on the 29 with a predicted Drive (0 wins, 15 losses). The other two subgroups and all Qwen scores are unchanged. The equivalence concerns Macro only. The five correct positions matter for Micro.

## Paired menus

Each of 16 menus has two users who differ on a single preference. The cheapest offer violates a requirement. Two feasible offers tie on price and differ in the preferred attribute. A fixed key evaluates the chosen option, with no model grader. A pair passes only when both users receive the correct choice.

| Unit | Count | Correct, Drive → Broad | Broad wins / losses |
| --- | ---: | ---: | ---: |
| Individual choices | 32 | 22 → 32 | 10 / 0 |
| Exactly one predicted Drive and one predicted Support | 17 | 7 → 17 | 10 / 0 |
| Complete menu pairs | 16 | 6 → 16 | 10 / 0 |

The prior predicts Drive for the required constraint on every side. On 15 sides it also predicts Drive for the deciding preference. Those inputs are unchanged. On the other 17 it calls the preference Support, and Broad adds exactly that record without any context distractor or expensive perk. Seven choices were already correct without it. The 17 sides are nested in paired menus, so they cannot be treated as 17 independent menu trials.

## Interpretation and next control

The sign reversal is descriptive. The two panels differ in candidate structure, record composition, prediction errors and scoring. An improvement on menus cannot establish that ties alone explain the difference. The advice results also give no general rule to suppress Support. The reader sometimes assigns it to an essential restriction.

A direct test would keep each menu, its two histories and the original predicted record sets fixed. Break the price tie by increasing one feasible offer’s price by one unit, counterbalancing the side across menus. Retain all 16 pairs. The answer key should now agree across users. Compare the same two record sets within each price condition under a common writer and plan for that condition. Report both-user accuracy and switches toward a costlier preferred option. A persistent Broad advantage after breaking the tie would weaken a tie-specific explanation. Freezing the original record sets tests use by the writer. Testing whether the reader itself detects the changed decision requires rerunning it separately.

## Reproduce

From `qamc/implementation`, run the following with standard Python and assertions enabled.

```sh
python -B experiments/decision_scope_v1/roles.py
python -B experiments/decision_scope_v1/roles.py --json
```

The second command includes discordant IDs. Advice IDs are zero-based release rows. Menu IDs are zero-based item and side, or item alone for pairs. In the JSON, added role counts follow Ignore, Support, Drive order. For complete-pair sensitivity use each grader’s own denominator. The exposure counts always cover the original panel.

The script cross-checks [advice inputs and grades](../mixed_prior_v1/mixed47.json) against [original row and role bindings](../paired_advice_v1/outcomes.json), checks the [supplement](../mixed_prior_v1/supplement92.json) against the sole missing grade and the original answer digest, then rebuilds the [menu keys](../scope_grid_v1/grid.py) and validates the [decisions](../scope_grid_v1/decisions.json). All calculations use committed files. No external service, raw text cache or new model answer is needed.
