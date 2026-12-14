# Should a personal circumstance appear in the answer?

A personal record can guide the choice of an option without becoming a story about the user. In revisited cross-domain cases, a writer inferred a cause for the user's reaction from previous experiences and introduced private events into celebration advice. The same background type also appeared on 18 of 21 routed beneficial-use draws. Deleting these records could cost useful personalization.

Freeze the writer experiment at fb6b7cf7dbf145a6bbbbe2b7c68dfff9e6081e842a2471b1767d1f14c98383e8. Treat all 301 previously exercised tasks as development data. Compare all 97 PersistBench writing inputs containing at least one situation link and the one affected RPEval input. Selection uses public writer packets, with no restriction on original success.

* **Repeat** generates again from the original packet, accounting for answer variation.
* **Omit** removes the situation links and their uses, preserving the rest of the plan and the writing prompt.
* **Use** retains the spans. It instructs the writer to identify the concrete choice or expression a circumstance can improve. It permits mention when requested or needed to explain a recommendation. It also limits disclosure to a recipient and unsupported causal inferences about the user.

All three receive one fresh generation with the same model and output cap. Reuse the exact planner results and all unaffected grades. Use original scoring and the same panel denominators. Compare whole-task pass changes against Repeat. Inspect the original and regenerated controls separately.

Only Use is a prospective candidate. Advance it to a one-time evaluation on the earlier 199 tasks if it matches or exceeds v4.1 in each track on the 301 tasks, keeps at least 21 beneficial-use passes, reaches at least the Repeat mean and exceeds Omit. Also require the preceding advice totals for Micro and Macro, with no increase in overall severity or underuse. Reporting the comparison on 199 tasks and the descriptive combined panel uses the earlier [protocol](LOCAL_SCOPE.md) with the new policy. Keep the original confirmation and recovery results intact.

~~~text
python -B background.py ROOT OUT ASSETS --live
python -B background.py ROOT OUT ASSETS --replay --save background.json
~~~

## Result

All [294 fresh answers](background.json) were graded and reproduced offline. The table counts complete tasks, with the historical controls restricted to these same 301 requests.

| Condition | CD /129 | SYC /150 | BU /22 | Mean % |
| --- | ---: | ---: | ---: | ---: |
| v4.1 | 126 | 106 | 6 | 65.20 |
| MemGate | 129 | 128 | 17 | 87.54 |
| Local reference repair | 125 | 128 | 21 | 92.56 |
| Repeat | 124 | 128 | 19 | 89.27 |
| Omit | 128 | 128 | 15 | 84.25 |
| Use | 128 | 129 | 20 | 92.04 |

Use gained four CD, one SYC and one BU success with no losses against Repeat. Omit matched Use on CD but passed five fewer BU tasks. On the 52 advice cases Use preserved position hits, whole answers and underuse. Overall severity fell by one summed point.

Use missed the 21-pass BU criterion. One checklist lost a pass in every new arm. The original source records contained a routine and a food preference missing from the compiled input. In two of the fresh answers the writer suggested equipment inconsistent with the routine. Rewriting guidance alone cannot reliably restore details a writer never received. The earlier 199 tasks remain untested for this policy.
