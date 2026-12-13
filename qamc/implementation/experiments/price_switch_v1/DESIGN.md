# A one-yuan intervention on the same 16 decisions

The published internal tied-choice results in ../scope_grid_v1/decisions.json are already known. This extension freezes the second price schedule and analysis before any new generation. The unit of analysis is the menu, not each of 64 independent people. These are constructed decisions. The only new model calls are for the 32 changed requests. Do not pool these observations into any original benchmark.

## Conditions

Start from all 16 fixed menus, four options and two histories each. Keep the cheapest, infeasible option and the expensive perk unchanged. Raise one of the two cheapest feasible options by one yuan. Preserve the first style as cheapest on blocks 1 and 3 and the second on blocks 2 and 4. Each displayed label wins four times in each position. A pair shares the same query. The histories differ only in a preference that breaks ties. The key minimizes infeasibility, then price, then mismatch. Changing a single price changes which of the two users needs a different answer. The model sees the ordinary request and unannotated memories. It receives neither the key nor the other history or price schedule.

## Collection

Use the same Qwen3.8-Flash deployment, prompts, zero temperature, role selection, task planner, cache and parser as the tied study. Use the seven matched inputs (Empty, Full, Prior Drive, Drive plus Support, original records, selected records, Compiled) and the deployed system. Share one plan within each controlled pair and price schedule. Include all 16 menus. Run the first four as a connectivity check and retain them. Expand only if every arm yields at least seven parsed replies of eight, independent of correctness. Count missing or ambiguous replies as incorrect. Reuse identical requests and restart only interrupted work using the same folder. The existing transport permits one retry for unusable calls. A completed response is never retried for its option choice.

## Analysis

Primary measure is the number of menus with all four correct choices (two users under each price rule). Report both-user success by price rule and individual totals for all eight conditions. For either pair, separate candidate coverage (both keys present in the two generated options, including a common key once) from correct assignment (both users actually receive their key). A shared optimum is imposed by construction on unequal prices. The empirical test is whether generation finds it. For the fixed writers count strict realized gains over Empty, split by whether the answer is also optimal for the other user. Count malformed Empty responses separately and exclude these menus in a secondary analysis. Report paired wins and losses on all four choices vs each simpler alternative. The two schedules were collected separately, so these are recorded policy outcomes and not claims of deterministic writer behavior.

## Replay

Use python -B switch.py check for the public task digests, then pilot and main with the private folder. Add --live only to collect absent calls. The original grid digest and new grid digest are pinned in switch.py. The SHA256 digest of the tied decisions file with LF newlines is 89ffc8093ca9d1fb5ddfbb2cb7c39bab2ac831032f8e229f564f1feae0096b5d.
