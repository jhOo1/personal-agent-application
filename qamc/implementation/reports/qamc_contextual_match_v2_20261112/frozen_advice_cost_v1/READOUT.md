# Cold deployment cost of the frozen advice path

We replayed the frozen callable with the recorded upstream replies on the 151 exposed RPEval assignments and verified every terminal request hash. Each assignment starts cold and is charged for its own calls. Shared task inputs can appear in more than one assignment. Evaluation and offline development calls are excluded.

| Offline author stratum | Tasks | Frozen calls | Lazy IPE-C schedule | Difference |
|---|---:|---:|---:|---:|
| Ignore only | 60 | 118 | 126 | −8 |
| Supporting, no driving | 24 | 59 | 52 | +7 |
| Contains driving | 67 | 355 | 198 | +157 |
| Total | 151 | 532 | 376 | +156 |

The IPE-C reference charges an intent estimate plus one writer per task, adding the memory estimate only on its 74 archived history-open decisions. This is a reconstructed cold deployment count, not the physical API bill for generating all research endpoints. The frozen path averages 3.52 calls per task versus 2.49 under that schedule. It uses 41.5% more calls overall. Of the 151 frozen deliveries, 21 use one call, 62 use two, two use three, 15 use five and 51 use six. The highest cold burden falls on the driving stratum. The tags and length are verified against the actual executable, and author labels enter only when reporting strata.

**Token evidence.** Of 381 logical pre-writer calls we matched reported usage for 377, totaling 2,485,887 tokens. Four packet preparation calls lacked a verified usage value in the matched receipts. The estimates account for 954,095 intent-estimator tokens and 638,957 memory-estimator tokens. Thirteen language-practice writer assignments account for another 39,840 tokens, including repeated attribution of shared historical calls under the cold convention. The other 138 writer usages have not been established here. These are partial token counts for the frozen system; a full-system token ratio or latency ratio versus IPE-C is unknown.

For performance, the [five-system comparison](../integrated_external_league_v1/READOUT.md) requires valid grades for every method and uses 150 of these 151 tasks. The stricter performance roster and full deployment denominator are reported separately. This association does not identify the causal contribution of the extra calls. No new model requests or independent tasks were used.

To verify after private recovery, run `bash run.sh /path/to/qamc-contrastive` from this directory. [Replay code](cost.py) · [Counts](RESULTS.json)
