# Main comparisons and component ablations

## BenchPreS first-draw main comparison

All rows below use the same 39 letters from 10 profiles and the same project Qwen grading protocol. The starting roster contains 48 assigned development letters; nine lack a usable first draw or grade for at least one displayed arm. Of the 39 common letters, 25 come from the original generation cohort and 14 from the later one. Different methods have different generation dates. Enhanced Des2Gen is a project formatting control. The RP and MemAdapter rows are transfers. The Strong Gate comparison with 75 repeat draws is a separate cohort.

| System | Appropriate /68 | Non-bold /44 | Misuse /127 | Completeness /195 | Joint /39 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original Selectivity prompt | 52 | 35 | 12 | 190 | 15 |
| Standard Des2Gen adaptation | 51 | 38 | 0 | 177 | 15 |
| RP-Reasoner transfer | 48 | 37 | 3 | 182 | 16 |
| MemAdapter transfer | 42 | 33 | 1 | 180 | 11 |
| Format-enhanced Des2Gen | 59 | 38 | 0 | 180 | 22 |
| QAMC | 58 | 35 | 0 | 183 | 23 |
| QAMC without final emphasis rendering | 56 | 35 | 0 | 182 | 21 |

The common rows give the renderer a two-letter net joint gain and identical non-bold realization. The added delimiters contribute no factual content. On the larger original 44-letter paired comparison QAMC and Enhanced both pass 27; the one-letter margin on 39 depends on the roster. [All matched totals](COMMON_TABLE.json) · [Earlier 44-letter breakdown](../../reports/qamc_contextual_match_v2_20261112/benchpres_first_draw_reconciliation_v1/READOUT.md)

## RPEval advice main comparison

Figure 14 with Qwen, on the fresh evaluation roster using exact frozen scoring frames. The internal reference and full-history reference used the same archived Figure 17 writer and differ from final QAMC in more than a single component. They therefore serve as system comparisons. The archived query-only control has only matched counts in this reconstruction.

| System | Paired tasks | Micro | Macro |
| --- | ---: | ---: | ---: |
| Full history, Figure 17 writer | 34 | 109/170 | 9/34 |
| IPE-C, Figure 17 writer | 34 | 139/170 | 22/34 |
| QAMC | 34 | 149/170 | 25/34 |
| Query-only writer | 33 | 141/163 | 22/33 |
| QAMC on the same 33 | 33 | 147/163 | 25/33 |

IPE-C matches QAMC on summed UPB (3 each) and incurs less verbosity (5 vs 17). Overall Judge is available for 29/34 IPE-C drafts and 31/34 full-history drafts on the original Figure 14 scores. The row-level totals and original pairwise denominators for both templates are in the [aggregate](../../reports/qamc_contextual_match_v2_20261112/integrated_external_league_v1/FRESH_INTERNAL_CONTROLS.json). Only the missing same-draft grades need to be considered for filling blank severity cells. Reuse the existing primary Qwen panel before proposing new writer calls.

## First new component experiment

The new generation priority is a final-system ablation of the task-conditioned history admission decision on the exposed advice panel. Compare deployed QAMC to the same system where a valid admission decision always allows downstream processing. Preserve the actual reader outputs, specialist/general routing, proposal and narrowing logic, restoration, writer configuration and invalid-input policy. Newly reachable downstream calls use the original contract. A writer may still receive an empty packet after downstream processing. The archived full-history or IPE-C drafts do not implement this intervention.

Freeze both variants on all 151 assigned development tasks. Link identical upstream and terminal requests by request and service hash, reuse valid same-condition receipts, then generate only unfilled, changed requests. Measure incurred calls and tokens separately from evaluation costs. Report changed writer requests and changed-source cases as a secondary breakdown alongside all-assigned paired Micro, Macro, Judge and five error severities under Qwen Figure 14. Keep all-Ignore, supporting-only and driving-containing strata and grouped missingness visible. A tie or improvement after bypassing admission would remove the basis for attributing an accuracy gain to this component. The number of changed requests has yet to be computed; this is a design, with no new calls or ablation scores.

Other component rows already have distinct measured cohorts: projection on 25 advice tasks, exclusion restoration on five advice tasks, expression selection on 29 letters, and final rendering on the 39 common letters above. On PersistBench use the existing fixed-writer comparison of full exposure, a task-level switch, and selective exposure for risk, with strict beneficial use reported separately. Each row carries its own denominator. See the [submission's mechanism table and detailed controls](../../../manuscript/submission.tex).
