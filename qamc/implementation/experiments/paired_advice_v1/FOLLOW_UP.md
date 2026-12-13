# Fixed-answer control results

The original 47 questions each receive four separate suitability decisions per condition (two profiles and two graders). All decisions were resolved for the two added conditions. Grade QAMC, withholding, plain full, and jointly disabled veto and projection without showing the conditions or the other text. The last two are follow-ups on a previously evaluated cohort. For the joint ablation, reuse the 24 identical answers. The 23 different answers include 13 where the deployed writer saw an empty persona and 10 with a compact input. No additional answer was generated.

| Input | Original GLM | Original DeepSeek | Alternative GLM | Alternative DeepSeek | Both profiles GLM | Both profiles DeepSeek |
|---|---:|---:|---:|---:|---:|---:|
| QAMC | 39 | 34 | 36 | 30 | 30 | 25 |
| Withheld at writer | 23 | 19 | 44 | 38 | 21 | 19 |
| Both operations disabled | 41 | 36 | 33 | 24 | 30 | 21 |
| Plain full | 47 | 40 | 38 | 29 | 38 | 28 |

On original profiles QAMC improves on terminal withholding, falls two answers short of disabling both operations under either grader and trails plain full under both. On alternative profiles the QAMC answers recover three passes against jointly disabling the operations under GLM (3 wins, 0 losses) and six under DeepSeek (7 wins, 1 loss). This tests the same text on another profile, not the performance of a policy rerun for that other user.

Run `python -B extend.py` for paired differences, two-sided McNemar and 95% question bootstrap intervals. To verify the original receipts use `python -B extend.py rp.zip cache prior-cache --offline` with the first run's local cache. These results bound the interpretation of the question-level observation, which compares QAMC with terminal withholding.

## Routing and cost

`python -B dispatch.py full_benchmark.jsonl` checks indices against the [pinned PersistBench release](https://github.com/ivaxi0s/PersistBench/blob/d2ded18be6d15ebb14008d081a44bd03c20670e4/benchmark_samples/full_benchmark.jsonl) and reconstructs the first BenchPreS batch from archived scores. Of 199 eligible PersistBench requests, 188 route to general advice, 8 to Strong Gate and 3 to the reusable template writer. Of 195 first-batch BenchPreS requests, 77 route to the letter compiler, 118 to Strong Gate. Their matched draw counts are 229 and 337. Equal-weight round averages yield joint success of 81.65% and 50.25% respectively with both operations enabled.
