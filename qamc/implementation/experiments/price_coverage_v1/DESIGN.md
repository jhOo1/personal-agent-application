# Completing the price intervention

The earlier [input comparison](../price_switch_v1/EXPOSURE.md) matched 12 complete menus by the terminal request. Its results were already observed. This is a completion of that diagnostic, with no reranking, prompt search or extra draw on any completed input.

Rebuild the original two menu grids. Keep the task plan for each menu and price and the same Qwen3.8-Flash writer, temperature zero, recording calls without any derived uses. Check every matching records-only treatment in both original caches. Mode 0 includes only the required condition. Mode 1 also supplies the secondary preference. These design roles specify controlled inputs offline. The production selector is never given them.

The four digests in [inputs.json](inputs.json) cover all seven outstanding positions. Three tied-price messages are common to both users. A single response is scored against both keys in each such case. One unique-price message has a single recipient. No prior receipt exists for these four messages. Reuse any arriving response, even if it yields a wrong or invalid label. Accept only the original choice parser. Keep the earlier transport rules for empty or failed returns. Do not change original receipts or the original policy results.

Use every menu under both price conditions, with 32 profile decisions per cell and paired success on 16 menus. At a tie the correct feasible option must match the preference. With a unique lowest feasible price, both users must get that option. Invalid labels are failures. Report the actual effect of adding the preference in each condition. The price comparison is by construction and can change the question-only plan. Within a price the two interventions have identical plans. Record which users should change across prices. The album example at item 10, side 1 was selected after examining the earlier results. Report the controls that also make the switch.

## Offline check

Supply the parent PRIVATE of the two private run folders qamc-tied-grid and price_switch_v1. Use the same Python environment as the earlier experiment. Run `python -B recover.py PRIVATE --check` to reproduce all four missing input digests. The optional --live mode runs only those inputs with a paused BenchPreS job, after the standing-instruction job ends and clears its request window. Run again without flags to replay from local receipts. No current benchmark score changes.
