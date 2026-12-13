# Scope change on new fixed-price menus

The cases and scoring were frozen in 1b3dff32. The first four item pairs delivered all eight responses. All 16 pairs and all four conditions are included. Use `python -B run_choice.py outcomes.json scores` with the same dependencies as ../paired_advice_v1.

| Arm | Applies /16 | Inactive /16 | Both /16 | Wrong attribute while active /16 | Irrelevant perk /32 | Invalid | Cold calls /32 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Plain empty | 4 | 12 | 0 | 12 | 0 | 0 | 32 |
| Plain full | 15 | 14 | 13 | 0 | 1 | 0 | 32 |
| Both operations off | 13 | 14 | 11 | 3 | 0 | 0 | 146 |
| QAMC | 13 | 14 | 11 | 3 | 0 | 0 | 107 |

The delivered choice switches correctly on 11 pairs. The writer receives nonempty history in 15 active contexts and none of the inactive ones. One family-related request takes the shared path in both profiles. Among the other 15 pairs, the history switch matches the assignment but the choice still fails in four pairs. The plain full-profile writer has the highest paired count. Disabling the two controls yields the same total as QAMC. Two inactive choices improve and two worsen. Identical requests reuse outcomes. Cold calls count the stages per assignment before cache sharing.

The options cross constraint compatibility with a perk that is useful elsewhere and costs more here. Each item uses the same menu under both histories. Item selection has no model judge. The hand-authored tasks are a test of the difference between exposure and realization. They do not measure open-ended recommendation quality.
