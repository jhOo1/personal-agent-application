# First 12 follow-up tasks after registration

The first 12 of 40 later exposed tasks had all four paths scored under both Qwen tracks. Their 66 positions are measured after freezing the admission rule and empty-packet fallback. These tasks are separate from the 111 discovery assignments but can share source groups with them.

| Measure | Concise B2 | IPE-C specialist | Registered admission policy | With empty-packet recovery |
| --- | ---: | ---: | ---: | ---: |
| Detailed Match | 46/66 | 50/66 | 53/66 | 53/66 |
| Detailed whole tasks | 4/12 | 5/12 | 6/12 | 6/12 |
| Detailed UPB severity | 0 | 4 | 0 | 0 |
| Detailed FM severity | 13 | 4 | 11 | 11 |
| Figure 14 Match | 49/66 | 53/66 | 56/66 | 56/66 |
| Figure 14 whole tasks | 5/12 | 6/12 | 7/12 | 7/12 |

Relative to the specialist, three tasks improved in Detailed and two in Figure 14, with the remainder tied on matched positions. Relative to concise B2, two tasks improved on each track and ten tied. No task in these 12 triggered open history with an empty B2 packet, so these results test the base composition only. Detailed FM remains materially higher than the specialist. The remaining 28 tasks and the full legal-use review are pending.

The Figure-derived writer comparison has separately reached 75 assignments, 15 reused and 60 additional. On the **additional** four-way intersections, ordinary concise / derived / specialist were 223 / 216 / 256 of 323 on Detailed (59 tasks) and 228 / 219 / 244 of 309 on Figure 14 (56). Derived achieved lower UPB than concise on both tracks. These outputs did not select the admission policy's chosen endpoints. They show why writer instruction and actual access to memory deserve separate experiments.

Use `deploy.py` for the executable branch order and `verify_deployment.py` in the restored research checkout for an offline callback check. The check inspects actual B2 source IDs and, when available, recovers rankings from the original IPE response. It invokes stand-in endpoints to verify that computing both final answers is unnecessary; actual historical answers and grades underpin the score replay. No new API call was made for the admission comparison. The original IPE and General-One pipelines incurred real generation costs.
