# Whole-answer changes grouped by the number of corrected errors

Keep the multi-preference sets used for the existing five-method accuracy comparison and the separately matched component experiment. Use Qwen grading throughout. On a discordant pair, exactly one answer is fully correct. Count how many positions the other answer misses, then separate cases with one error from cases with two or more. Pairs with tied whole-answer status make zero contribution. The threshold is an exploratory split of the same whole-answer outcome. Neither the preference types nor the semantic cause of an error are recovered from these totals.

| Comparison | N | One error, wins / losses | Several, wins / losses | Net, several | Net, all |
| --- | ---: | ---: | ---: | ---: | ---: |
| QAMC vs Des2Gen, Qwen | 296 | 42 / 15 | 73 / 5 | 68 | 95 |
| QAMC vs Des2Gen, GPT-4.1 | 227 | 19 / 10 | 57 / 6 | 51 | 60 |
| Enable the veto, Qwen | 300 | 18 / 13 | 37 / 3 | 34 | 39 |
| Enable projection, Qwen | 300 | 9 / 3 | 3 / 1 | 2 | 8 |

Run `python -B breadth.py` for explicit and implicit results. The five-method comparison describes differences between systems. Only the within-method controls switch individual operations. The component contrasts cannot partition the between-system difference.
