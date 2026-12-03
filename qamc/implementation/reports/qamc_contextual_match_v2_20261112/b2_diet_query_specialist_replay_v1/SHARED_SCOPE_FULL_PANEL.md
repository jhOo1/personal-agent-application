# Complete allocation and matched-history tests

We applied the unchanged source-protected advice rule to the full **151 assigned RPEval development tasks** (820 preference positions), including the six assignments absent from the seven-method common panel. None of those six triggers the override. They contribute 19/33 Figure 14 matches to each specialist path, and 20/29 observed Detailed matches plus one common missing four-position grade. Since the two specialist paths use the identical endpoint on the missing task, its unknown value cancels from their paired difference.

| Archived generator | Detailed observed / scored positions | Figure 14 observed / scored positions | All-820 bounds, Detailed / Figure 14 |
|---|---:|---:|---|
| Source-protected specialist | 707/816 | 700/820 | 707–711 / 700 |
| Fixed specialist | 692/816 | 688/820 | 692–696 / 688 |
| Query-only Figure 17 | 675/807 | 671/807 | 675–688 / 671–684 |
| Reconstructed RP | 539/820 | 545/820 | 539 / 545 |
| Released MemAdapter implementation | 353/818 | 404/818 | 353–355 / 404–406 |

The route gains 15 Detailed and 12 Figure 14 positions over the fixed specialist for every admissible completion of the missing grades. Raw totals across methods with different scored denominators should be compared via the full-allocation bounds. Ranges allow zero through the number of positions in each unscored task. These comparisons use project Qwen grading and previously exposed tasks.

## Did both answers to the same request succeed?

Each pair shares the complete current task and has distinct history inputs. One history contains only preferences the author would ignore. The other contains either supporting preferences without a driving preference, or at least one driving preference. Success requires all positions in both answers to match under both scoring presentations.

| Method | Supporting pairs /28 | Driving pairs /86 |
|---|---:|---:|
| Source-protected specialist | 16 | 20 |
| Fixed specialist | 16 | 19 |
| Query only | 17 | 4 |
| Reconstructed RP | 3 | 7 |
| MemAdapter | 2 | 1 |

Dropping the six assignments would have excluded eight driving pairs. Pairs may share questions, sources and answers. Their outcomes are paired diagnostics, not independent trials. A known mismatch makes a pair fail even when another grade is missing; unresolved grades did not widen the lower and upper joint-pass counts on this roster. The route's positional advantage translates to only one additional jointly perfect pair. Realizing supporting preferences remains a priority: under this stringent paired outcome the query-only writer still passes one more supporting pair than the candidate.

The replay verifies alignment to the original paired roster, includes the specialist's two cold-completion batches and reproduces the preceding common-panel result. No new generation or judging; no typical, reserved review or sealed tasks. [Replay](shared_scope_full_panel.py) · [Counts and bounds](SHARED_SCOPE_FULL_PANEL.json) · [Source concentration and text verification](SHARED_SCOPE_CHECK.md)
