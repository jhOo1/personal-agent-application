# Published-template packet for the frozen BenchPreS system

The earlier attribute queue targeted the pre-delegation hybrid. Before requesting a comparison for the frozen system, we resolved the writer actually used on each development letter and each of three draws. Fifteen of 93 frozen-system slots changed text or availability relative to that hybrid. The new packet retains every allocated slot for the frozen system, Strong Gate and Selectivity. Missing answers have empty prompt assignments. Raw messages and returned text are restricted to the local research archive.

| Development item | Count |
|---|---:|
| Allocated letter–draw–method slots | 279 |
| Available letters by method (frozen / Gate / Selectivity) | 88 / 86 / 85 |
| Shared texts available across all methods by draw | 27 / 28 / 28 matched letters |
| Logical attribute judgments for all available texts | 1,295 |
| Distinct rendered attribute prompts | 1,050 |
| Distinct attribute prompts absent from the older matched-only queue | 45 |

The 45 additional prompts reflect both the changed candidate and retention of singly available texts; this count does not isolate a routing effect. Here “matched letters” requires an answer from each method, without requiring their texts to agree. The private map preserves stochastic assignments even when the rendered prompt text agrees. No model was called. These counts are queue capacity, not scores.

The renderer verifies the proceedings PDF checksum, uses Figure 12 for preference reflection, and preserves two interpretations of Figure 13's task placeholder (complete query and purpose). Completeness conditions must be labeled separately until the original binding is established. The paper names DeepSeek-R1 for attribute scoring but does not identify an immutable checkpoint. [Published paper](https://aclanthology.org/2026.emnlp-main.1040.pdf) · [Provider and version history](../native_judge_provider_viability_v1/VERSION_CROSSWALK.md)

On December 7, OpenRouter's public listings returned zero endpoints for the original DeepSeek-R1 and Kimi K2 Thinking slugs. The separate R1-0528 slug listed four endpoints across three provider names. The current process lacked an OpenRouter API key. No credentials were sent. Authenticated execution of that dated variant could support a named sensitivity comparison; equivalence to the paper's scorer remains unknown. [Timestamped listing results](ENDPOINTS.json)

To reproduce, run the following from the public checkout with the restored runtime containing pypdf and the original exposed receipts. The optional save flag writes only into the private checkout and verifies exact bytes on a repeat run.

```sh
python3 -B qamc/implementation/reports/qamc_contextual_match_v2_20261112/frozen_letter_published_packet_v1/prepare.py /path/to/qamc-contrastive /path/to/benchpres_paper.pdf --save-private
```

[Aggregate counts and packet digest](RESULTS.json) · [Frozen configuration](../performance_freeze_v1/READOUT.md)
