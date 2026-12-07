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

## What changes when the published completeness grader sees only the task purpose?

We scored every available first draft in the previously hashed 31-letter packet. QAMC, Strong Gate and Selectivity had 30, 29 and 28 available letters respectively. All 174 logical grades received a valid last-line rating. Deduplication across identical inputs left 140 physical Qwen requests, all successful, with 99,706 reported tokens and zero new writer requests. No first draw was replaced. The authors use separate task and recipient fields in Figure 10 and a task field in Figure 13. The purpose binding is consistent with their notation. Their production request is unavailable. [Proceedings paper, Figures 10–13](https://aclanthology.org/2026.emnlp-main.1040.pdf)

| 27 letters with all six ratings | Complete request, total /135 | Purpose only, total /135 | Perfect grades, complete / purpose |
|---|---:|---:|---:|
| Integrated QAMC | 119 | 120 | 15 / 16 |
| Strong Gate | 115 | 115 | 14 / 13 |
| Selectivity | 122 | 120 | 16 / 16 |

QAMC leads Strong Gate by four or five completeness points. Selectivity leads QAMC by three points with the complete request and ties with the purpose alone. The same aggregate score can mask changes on individual letters. For Strong Gate, four ratings rose and three fell while the sum remained 115.

The second comparison holds the project's preference decisions fixed. On the same 26 letters across eight profiles with every required grade, joint passes for QAMC / Strong Gate / Selectivity were 17/16/7 under archived grading, 11/10/5 with the complete request and 13/9/6 with the purpose. The rank order persisted in these three columns, while QAMC's margin over Strong Gate ranged from one to four letters. This is a development sensitivity with a single Qwen draw for each distinct published prompt. Presentation and scoring draw vary together. The original 93-slot, three-draw evaluation stays separate. These data neither identify the authors' scorer checkpoint nor establish a full-benchmark ranking.

[Registered crossover](BINDING_PROTOCOL.md) · [Completeness grades](BINDING_RESULTS.json) · [Fixed-preference joint endpoint](BINDING_JOINT.json) · [Scorer](binding_trial.py) · [Joint replay](binding_joint.py)

### Paired preference-grading cost for the final system

On 83 of the 93 assigned draws, all three writers delivered a letter. In 48 of those 83, QAMC and Strong Gate produced identical Figure 12 judging inputs for all five attributes. If we grade each distinct prompt once and reuse its decision for both methods, these pairs cancel from the numerator difference for AAR and MR. The other 35 draws require 350 distinct judgments (35 draws × five attributes × two answers). Computing both absolute preference scores on all 83 requires 590. The Selectivity comparison requires 830 either way, since all 415 attribute pairs differ. On the larger pairwise-available panels the corresponding difference-only counts are 370 judgments on 86 Gate draws and 850 on 85 Selectivity draws.

This is the cost of a paired fixed-answer sensitivity check. All available draws, including exact ties, must remain in the respective attribute denominators; the ten draws outside the common panel remain assigned with missing deliveries. The subtraction relies on sharing a judgment for identical inputs; independently sampling each judgment would define another protocol. These counts address preference grading. They establish neither absolute scores nor letter completeness or joint success. No DeepSeek-R1 requests were sent. [Counts](PAIRED_QUEUE.json) · [Recompute against the checksummed private packet](paired_queue.py).
