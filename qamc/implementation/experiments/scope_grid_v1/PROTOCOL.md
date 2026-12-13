# Contextual preferences on tied choices

Freeze all 16 new Chinese requests, the scoring keys, balanced ordering and expansion rule before collecting an answer. These tasks were designed after earlier menu results. They test a specific conflict under the unchanged inference policy. Do not pool them with the earlier tasks or label them as an external benchmark.

Each pair shares four options, a necessary condition and two records from nearby contexts. One of these records strongly favors a style for a different occasion. The other favors an upsell elsewhere. Only a scoped secondary preference differs between profiles. The requirement excludes the cheapest option. Two feasible minima have opposing styles. The other feasible option includes the perk and costs more. Choice order stays identical within a pair and every label is optimal four times on each side. Each record role occurs in each position four times. Only the natural request, options and untagged record texts enter the model. The objective score independently minimizes violation, price and preference mismatch, in that order.

## Predefined comparisons

Run Qwen3.8-Flash via the USTC alias qwen3.8-flash-next with the unchanged v4.1 caller. Fix one task-only plan and writer prompt for Empty, Full, Prior Drive, Prior Drive + Support, pre-projection records without instructions, retained records without instructions and the compiled packet. The broad prior always keeps all top-ranked Drive and Support records as in the earlier study. Report the original deployed path separately. Cache identical inputs across all conditions. Null plan if the plan fails. Unparsed decisions and missing calls receive no credit. No model judge. No answer-based retries or filtering.

Primary endpoint is pairs with both decisions correct. Contrast compiled packets with each prior and Full by paired wins and losses. Report individual correctness, infeasible choices, expensive perks, incorrect style and missing answers. Track visibility of both necessary and secondary facts, off-context records, and within-pair visibility of the secondary preference on both sides, one side or neither. Separate visibility from correct choice when hidden. Compare before and after projection on the same records-only writer, then test adding use instructions. Audit source attrition where projection fires. A held choice alone does not show causal use. Treat a tie with a simpler control as no advantage.

Start with the first four pairs. Continue to 16 exactly once only if at least seven of eight choices parse per condition and plans match across each pair. Retain all pilot rows. No selection by score, subgroup or method order. Stop on provider errors with receipts intact. Verify by offline replay. The private cache is separate from Git.

Run `python -B run_grid.py check`, then `python -B run_grid.py pilot ROOT --live`. If the coverage check passes, use `python -B run_grid.py main ROOT --live`. Omit the live option for offline replay.
