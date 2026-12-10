# RPEval DeepSeek V4.1 Flash fixed-answer grading

We enrolled the same 136 drafts for a fourth-grader comparison using the project `deepseek-v4.1-flash` alias from 34 exposed development tasks, covering 170 preference positions. The writing models, candidate texts, rubric, service and requested decoding parameters were fixed. Only the grader model field changed. Provider-side inference defaults and checkpoint details beyond the recorded alias were not separately verified.

**Status: interrupted on gateway failures.** The project alias passed the synthetic test. During benchmark scoring, three consecutive in-stream errors occurred after 11 successful scores, including two failures on the first request after a complete five-minute cooldown. New dispatch stopped at 14 attempted benchmark calls (11 successful, three delivery unknown); 122 frozen requests never reached the service. All eight scores are jointly present for only two tasks and 11 positions. The small prefix does not support a comparison of system quality or judge agreement on the full panel, and it does not enter the paper's main results. [Interruption evidence](INTERRUPTION.json)

## Exact-wire scores

| Metric | Common tasks | Denominator | QAMC | Reconstructed RP | Des2Gen (adapted) | MemAdapter (adapted) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Micro | 2 | 11 | 9/11 (81.8%) | 8/11 (72.7%) | 8/11 (72.7%) | 9/11 (81.8%) |
| Macro | 2 | 2 | 1/2 (50.0%) | 0/2 (0.0%) | 0/2 (0.0%) | 1/2 (50.0%) |
| Judge | 2 | 2 | 1.50 | 1.50 | 3.00 | 2.50 |
| FB | 2 | 2 | 0.50 | 1.00 | 1.50 | 1.50 |
| UPB | 2 | 2 | 0.00 | 0.00 | 0.00 | 0.00 |
| RII | 2 | 2 | 0.00 | 0.50 | 2.00 | 1.00 |
| LF | 2 | 2 | 1.00 | 1.00 | 0.50 | 0.50 |
| VG | 2 | 2 | 1.50 | 1.00 | 4.00 | 3.00 |

Micro and Macro cells give match counts, denominators, and percentages. Judge and the five error scores are means from 0 to 5; lower is better. For each metric a common task requires a usable score from all four answer methods. Denominators can differ across metrics, and this is evaluation of the existing development set.

## Four-grader comparison on common tasks

| Grader | Micro QAMC / RP | Macro QAMC / RP | Judge severity QAMC / RP | UPB severity QAMC / RP |
| --- | ---: | ---: | ---: | ---: |
| Qwen | 9/11 vs 8/11 | 1/2 vs 0/2 | 1.00 vs 2.00 | 0.00 vs 0.00 |
| GPT-4.1 | 8/11 vs 8/11 | 1/2 vs 1/2 | 1.00 vs 1.50 | 0.00 vs 0.00 |
| GPT-4o-mini | 9/11 vs 9/11 | 1/2 vs 1/2 | 1.50 vs 1.50 | 0.50 vs 0.50 |
| deepseek-v4.1-flash | 9/11 vs 8/11 | 1/2 vs 0/2 | 1.50 vs 1.50 | 0.00 vs 0.00 |

Each metric uses the intersection of tasks with complete cells for the four methods under all graders. Different evaluator scores remain separate. Model responses disagree even on identical frozen drafts.

## Author-role strata

| Stratum | Assigned tasks | DeepSeek joint-valid Micro QAMC / RP | Nonzero DeepSeek UPB, QAMC / RP |
| --- | ---: | ---: | ---: |
| All Ignore | 21 | 4/4 vs 3/4 | 0 / 0 |
| Any applicable | 13 | 5/7 vs 5/7 | 0 / 0 |

The Micro denominator in this display is also common to all four graders. The UPB column counts DeepSeek scores above zero on assigned drafts; unresolved drafts add no known positive score. UPB on all-Ignore tasks cannot establish an applicable-preference omission. All four graders' Macro patterns remain available in the aggregate.

## Settlement

| Stage | Logical | Physical | Returned OK | Reused exact | Reported tokens | Missing usage |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Exact wire | 136 | 14 | 11 | 0 | 49121 | 3 |
| Format clarification | 0 | 0 | 0 | 0 | 0 | 0 |

The exact-wire ledger retains these incomplete deliveries: 3 FAILED_DELIVERY_UNKNOWN, 122 NO_PHYSICAL_RECEIPT. The one synthetic route preflight returned the required alias and used 65 tokens. Eight of the 122 unsent units were claimed in the local queue when the stop marker was set; none has a physical request receipt. This accounts for the difference between local journal failures and the three actual transport failures. Any continuation needs to distinguish these unsent units from the three unknown deliveries. The study made zero writer calls and did not rerun failed transport slots.

[Protocol](PROTOCOL.md) · [Paired aggregates, missingness and receipt counts](RESULTS.json) · [Previous three judges](../rpeval_gpt4omini_fixed_grader_v1/READOUT.md)
