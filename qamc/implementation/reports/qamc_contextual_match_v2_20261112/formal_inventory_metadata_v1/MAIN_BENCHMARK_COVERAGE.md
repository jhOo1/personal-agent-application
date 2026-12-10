# Independent confirmation inventory for the two main benchmarks

The historical 66-candidate BenchPreS screen left no eligible writing task. This separate replay checks whether the wider public release contains a remaining request under the same exact-novelty criterion, using only the previously authorized catalog metadata and exposure journals.

| Public inventory | Exact coverage or remainder |
| --- | --- |
| BenchPreS release | 390 task–profile rows, 39 distinct request digests, 10 profiles |
| BenchPreS request exposure | 39/39 have a row with direct exposure or assignment evidence, and the earlier request-body index also found all 39. All 10 profiles have direct evidence. |
| BenchPreS rows without direct row evidence | 99, of which 0 have a request digest absent from prior requests |
| Registered RPEval reservation | 0 rows left after filtering observed source components and exact queries |
| Entire RPEval release | 10 remaining single-preference rows in five source components, 0 multi-preference rows |

The BenchPreS request digest includes the writing task and recipient. The earlier [authorized reserve enrollment](../selectivity_withdrawal_judge_cross_v1/HELD_OUT_ENROLLMENT.md) separately verified byte-identical raw requests within the 66 candidates, comparing different known rows. The wider check establishes query-level overlap across the published catalog. A row with a new task–profile pairing can still reuse both a previously exposed query and a known profile. The ten RPEval rows are an upper bound under the documented screen and would concern single-preference behavior only.

The current maintainer listings match the audited release as checked on 2026-12-10. RPEval `main` still resolves to the pinned `0f8bce80a03e6b86426485264b14ae7de49cc8f9`. BenchPreS revision `301031ab04f13bb45559389fddccff79e85ea27a` lists one test Parquet file whose LFS SHA-256 matches the audited catalog. RPEval separately lists a 756-record source pool for data generation. That pool does not constitute another published benchmark test split. [RPEval release inventory](https://github.com/XueyangFeng/RPEval#dataset-files) · [BenchPreS versioned file metadata](https://huggingface.co/api/datasets/sangyon/BenchPreS/tree/301031ab04f13bb45559389fddccff79e85ea27a?recursive=true)

**Decision.** An independent final-version comparison on new BenchPreS requests or new RPEval multi-preference sources requires additional material from within the two benchmarks' task definitions. Previously unseen samples from benchmark maintainers would be one route, if available. Whole-release scoring on already exposed material would answer a descriptive performance question. PersistBench has a separate prospective source inventory for the long-term-memory extension. None of these changes the scope of the existing main tables.

The replay checked 3,402 sampling journals and the pinned release and exposure snapshots. It opened no additional benchmark prompts, references or grades and sent zero model requests. It publishes no row identities or request hashes. The wider-release metadata check does not admit further rows under the prior authorization. [Anonymous counts](MAIN_BENCHMARK_COVERAGE.json)

To reproduce with the restored local research metadata:

```text
python3 -B inventory.py --research-checkout /path/to/qamc-contrastive --main-benchmark-coverage
```
