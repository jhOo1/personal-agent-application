# A price change switches the role of a preference

The 16 tied menus and their stored decisions are reused. Commit a31156a1 fixed the second price schedule, model calls and analysis before collecting any unequal-price answers. A pair passes when both users receive the optimum. Four choices require a successful pair under both prices. The last column is a sensitivity check on the 15 menus where Empty parsed in both price conditions. There are no missing values among the 256 new decisions. A single malformed Empty draft from the original study counts as two incorrect choices on one tied menu.

| Input | Unique /32 | Tie /32 | Unique pair /16 | Tie pair /16 | Four choices /16 | Four choices /15 |
|---|---:|---:|---:|---:|---:|---:|
| Empty | 18 | 9 | 9 | 0 | 0 | 0 |
| Full | 31 | 32 | 15 | 16 | 15 | 14 |
| Prior Drive | 32 | 22 | 16 | 6 | 6 | 5 |
| Drive + Support | 32 | 32 | 16 | 16 | 16 | 15 |
| Before projection, records | 31 | 29 | 15 | 14 | 14 | 13 |
| Selected records | 31 | 29 | 15 | 14 | 14 | 13 |
| Compiled | 31 | 28 | 15 | 13 | 13 | 13 |
| Deployed | 29 | 26 | 14 | 12 | 12 | 12 |

For four-choice success Compiled wins 9, loses 2 against Prior Drive (two-sided paired exact p = .06543), wins 1 and loses 3 against Full, and wins 0 and loses 3 against Drive + Support. The full list of contrasts is in results.json. The controlled writers all use the task plan for that price and menu. Deployed uses the original inference path.

## Where does separately choosing matter?

Each pair generates an Empty choice and a Compiled choice per user. With a unique minimum, the counts of baseline passes, best shared passes and best separate passes (B/S/P) are 18/32/32. A correct option appears for both users in the pool on all 16 menus, but one user actually receives a wrong option. With ties B/S/P becomes 9/15/28. Both keys occur among the Compiled responses on 13 menus, and all 13 pairs receive the right allocation. Relative to Empty the 13 new individual passes at unique prices all satisfy the other user. The 19 new passes at tied prices satisfy only their respective users. Removing the invalid Empty menu from the tied comparison leaves 18 gains and 9/14/27.

Prices determine the compatibility of optimal choices by construction. Whether the model finds and delivers the right pair is measured. This controlled extension concerns the same 16 questions collected in two sessions.

## Reproduction

Run python -B score.py for the eight arms. The unique.json file retains only hashes, actions, roles, choices and labels. Replaying the private API receipts without live access regenerated identical choices. The two collection stages used 268 successful Qwen calls in 358.41 seconds including the pilot cooldown. The three credentials had 90, 89 and 89 calls. The maximum per-key starts in a rolling minute were 20 each. Peak overlap was 15 requests. Median latency was 5.27 seconds and p95 was 14.30 seconds. No 429 or timeout was recorded.
