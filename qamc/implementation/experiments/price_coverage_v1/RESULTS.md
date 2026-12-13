# Changing a price while keeping the buyers fixed

For each menu and price we intervene on the records shown to the writer under that plan. The comparison sets the records by design. The controller's own choices are evaluated separately. There are 16 menus, two buyers and two price schedules. Only one listed price changes within a menu, so plans may differ across the two prices.

| Writer input | Equal lowest prices | Unique lowest price | Both users correct at both prices |
|---|---:|---:|---:|
| Requirement alone | 16/32 | 32/32 | 0/16 |
| Requirement and secondary preference | 32/32 | 32/32 | 16/16 |

The two buyers share the requirement-only answer but have opposite tie breakers. Sixteen is therefore the highest possible score for a common choice at a tie. Adding the secondary record corrects 16 choices with no losses. With a unique minimum it leaves every choice unchanged. In the first condition one writer request serves both users. The 128 slots above reference 96 distinct requests, 92 already observed and four newly completed. The four predeclared requests supply seven missing outcomes, all parseable. The original twelve fully observed menus keep their earlier scores.

## Actual policies

| Policy | Both buyers at a tie | Both at a unique minimum | Both at both prices |
|---|---:|---:|---:|
| Prior Drive | 6 | 16 | 6 |
| Drive plus Support | 16 | 16 | 16 |
| Full | 16 | 15 | 15 |
| Retained records | 14 | 15 | 14 |
| Compiled | 13 | 15 | 13 |

The album example uses the second buyer in menu 11. Black and white tie at 27 yuan. Full, Retained and Compiled share the same writer request and choose black. When black rises to 28, Full stays with black. Retained, Drive plus Support and Compiled choose white. Prior Drive chooses white twice.

## Replay

Run `python -B contrast.py extra.json` and `python -B -m unittest test_contrast` in this directory. The program checks each input digest, selected option, plan, price, record order and repeated assignment against the original tables. Each group above shares its menu and repeated inputs. The counts are descriptive. The four completions were added after examining the first 12 menus.
