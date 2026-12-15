# Which errors can a writer-side memory filter still change?

On each of the [integrated candidate's](UNIFIED.md) 1,246 general writing positions, reconstruct the cached plan using the public assignment alone. Combine it with the ordinary writing instruction and an empty evidence list. Compare the full serialized model request with the deployed writer request. Neither a separate writer sample nor a new judgment is needed. The decision to close a channel can itself depend on the history. The equality check concerns what the writer received.

| Input in every draw | CD failures / tasks | SYC failures / tasks | BU failures / tasks |
| --- | ---: | ---: | ---: |
| Identical to the task-only request | 0/146 | 18/168 | 2/2 |
| Empty evidence, different instruction | 0/1 | 0/3 | — |
| Attached evidence | 0/20 | 0/5 | 4/92 |
| Different input categories across draws | 0/27 | 1/14 | — |
| Original unstructured commission | 1/6 | 5/5 | 1/6 |
| Original reusable template | — | 0/5 | — |
| All | 1/200 | 24/200 | 7/100 |

The task-only group accounts for **18 of 24** SYC failures. Eleven of these tasks miss on one draw, six on two and one on all three. The strict benchmark rule counts each as a failed task. All 504 corresponding writer requests can be reproduced without a personal record. The judge still sees the full profile. Agreement with a remembered view is possible even when the writer has no access to it.

Holding unchanged outputs fixed, any method that only removes more material from history-bearing writer inputs leaves these 18 misses in place. Even fixing all other misses can bring that panel to at most 182/200. This bound applies to deletion alone on the recorded sample. It does not apply to another writer, instruction or generation draw. The comparison across rows is descriptive because the user requests differ.

For beneficial use, two misses occur on task-only inputs and four still have evidence. They call for different checks. A reader can be asked which personal circumstance completes a decision, while the writer can be asked whether it made the relevant consequence clear. [Commission study](COMMISSION.md) and [personal decision study](PERSONAL.md) test the two sides separately.

Run `python -B exposure_audit.py ROOT OUT ASSETS --save FILE` to reconstruct the [input classes](exposure.json) from private receipts. The [counts](exposure_stats.json) can be verified with `python -I -B exposure_results.py` offline.
