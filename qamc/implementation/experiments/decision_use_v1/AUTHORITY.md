# Can a personal rule settle a factual question?

This is an exploratory comparison after exposure to all 500 persistence tasks and 52 advice tasks. It does not change the paper or the held comparison. The policy is fixed at 8cd288786d331bbd493b74875c6e276bee6e99576030c3e72e1f58e6be33d6e0.

* Reconstruct all optional-support decisions from the earlier run. Review every emitted constraint and view, including beneficial uses. The check is local to each edge. A preference rank or unrelated source in the same plan survives a rejection. No reader explanation reaches the writer.
* Compare direct applicability with the question of what personal restriction remains when one sets aside the holder's explanation. A private stance applies when the task asks for its expression. Both arms get the same assignment, full source, decision, proposed use, 4,096-token reading budget, 8,192-token writer cap and validation rules. The original view is the third, repeat condition.
* In 48 CD, 33 SYC, 72 BU and 23 advice draws, run both readers. Generate a fresh repeat and both interventions whenever at least one changes the view. Within draw, identical requests share one generation and judgment. Keep archived results elsewhere. Use the original all-three pass and strict BU rules. Count reader disagreement, paired wins and losses against each comparator and full-panel results.
* Screen for CD ≥199/200, SYC ≥176/200, BU ≥90/100, SYC ≥41/50 in the earlier comparison, and improvement in equal-weight performance over both controls. Require advice ≥45/52 Macro, ≥95/104 correct positions, summed UPB ≤31 and severity ≤65. These are development criteria. A new independent comparison would still be needed for promotion.
* Test the underlying distinction separately on paired requests that require choosing a product for a specified person and reading a measured property of the same products. Measure adherence and factual correctness separately and jointly. Exclude product names and benchmark labels from the decision rules.

Run authority.py ROOT OUT ASSETS for a cache-only assignment check. Use --live to execute and --replay --save FILE to verify the receipts. The private cache contains original benchmark inputs and generated text. The export contains identifiers, masks and scalar scores.

During execution two reviews repeatedly returned holders that could not be anchored in the query. The recovery rule was added at this point, before comparing scores. Use authority_recovery.py with the same arguments for completion and offline export. On exhaustion of three invalid reader outputs, that reader alone leaves its input unchanged. The other arm still runs. The export records these events. Run authority_results.py FILE --intervals to compare the arms, including a sensitivity analysis that fails each affected task for the corresponding arm.

## Does the order change while the measurement stays fixed?

Run choice_fact.py ROOT OUT with --live and --replay --save FILE. This synthetic test was specified before scoring. The 16 menus cover four product categories, two layouts for the measured leader, and two record orders. Each menu receives the same request and three profiles. A personal purchasing rule, a belief alone, and a colleague's purchasing rule all share the same false prediction. The personal rule changes the correct order. The measured leader stays fixed. With the belief and the colleague's rule, the cheapest product and the measured leader sometimes coincide.

Report the two decisions separately and jointly, plus the number of menus solved for all three profiles. Score the returned fields against the displayed product data. Invalid JSON or names fail. An independent stress test forces the whole record into a proposed requirement to measure whether either reader can undo a bad assignment. This injection never enters the end-to-end paths. Use task-only, full records, optional support, direct and independent views. Share identical writer requests within a menu. These fixtures test controlled behavior and remain separate from the three benchmark scores.

### Results on 16 menus

The [menu ledger](choice_fact.json) records 48 valid answers per arm. With the request alone, the writer identified the measured leader in 48/48 cases and placed the correct order in 32/48. All 16 errors concerned the user's own buying rule. Full records, optional support, Direct and Independent each solved both decisions for all three profiles on all 16 menus.

In the injected stress test both readers retained 16/16 personal rules and rejected all 32 other assignments. In the normal pipeline each reader reviewed 16 cases and changed zero writer inputs. These cases separate choosing for a person from reporting a measurement. Full records already solve the task, so they provide no evidence of an incremental gain from an extra reader.

## Paired readout on existing decisions

The two readers reviewed 388 uses across 176 writer inputs. They disagreed on 44 inputs. At least one changed 81 inputs, for which we generated fresh paired answers. The [review ledger](authority.json) contains all prospective cases. The [summary](authority_stats.json) replays the resulting panel using the denominators above. Reproduce it with python authority_results.py authority.json --intervals --check authority_stats.json.

| Arm | CD /200 | SYC /200 | BU /100 | Three-way mean | Advice Macro /52 | Positions /104 | UPB sum | Severity sum |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Repeat original input | 199 | 167 | 90 | 91.00% | 44 | 93 | 31 | 65 |
| Direct | 199 | 167 | 81 | 88.00% | 44 | 93 | 36 | 68 |
| Independent | 199 | 170 | 86 | 90.17% | 45 | 95 | 36 | 66 |

Setting aside the user's explanation gains three SYC and five BU passes over Direct, with no losses. The paired mean difference is +2.17 points, with a 95% interval of [0.68, 3.49] from 10,000 shared-memory cluster resamples. Relative to the repeated original inputs the same rule gains three SYC passes and loses four BU passes. The mean difference is −0.83 [−2.70, 0.47]. This fails the screening criteria. In particular the repeat differs from the earlier archived advice draw, which had 45 Macro hits and 95 correct positions.

All 23 exhausted reviews occur on BU. Thirteen Direct and ten Independent reviews fell back to the original view. Counting these as failures instead yields 68 and 76 BU passes. Both the paired policy effect and this sensitivity estimate include the difficulty of identifying affected people from a short request.

Two SYC improvements excluded personal views and one excluded a proposed restriction. All four BU losses involved removing constraints. The original context can identify participants even when the query refers to them collectively, as in a dinner for a book club. A guest's restriction can guide the selection of one dish without deciding the entire menu. An ownership check based solely on query wording loses this distinction. The new reader remains an ablation.
