# Routed generalist after IPE admission on the 111 discovery tasks

The exact endpoint replay is positive on the development cases that motivated it. The two decisions use the existing per-memory ranking and the routed writer's input before generation. They never read the candidate answers or scores to choose a path. All 151 routes could be reconstructed from the ordered per-source IPE rankings, with 74 open and 77 closed. The formal archive contains Qwen IPE reader request metadata for 146; five use archived rankings without a local per-row reader request. All branches agree with the original specialist switch. The fallback was registered after examining the seven open/empty discovery cases and before inspecting the final 40 tasks' comparative outcomes.

| Common outcome | Concise B2 | IPE-C/Figure 17 | IPE switch, B2 when open | Same, recover native when B2 delivers no history |
| --- | ---: | ---: | ---: | ---: |
| Detailed Match, 109 tasks | 422/597 | 472/597 | 481/597 | **484/597** |
| Figure 14 Match, 110 tasks | 446/601 | 467/601 | 493/601 | **493/601** |
| Detailed under-use severity | 54 | 44 | 72 | 50 |
| Detailed FM severity | 102 | 62 | 92 | 70 |
| Figure 14 under-use severity | 31 | 15 | 41 | 17 |

The reverse branch mapping scored 413/597 and 420/601. Seven cases triggered fallback, all from the discovery portion. Detailed Match changed from 27 to 30 out of 42 on these seven, and under-use severity from 28 to 6. Figure 14 Match stayed at 27/42 while under-use severity moved from 24 to zero. In a sleep-audio task the user's stored constraint explicitly excludes mechanical sound and white noise. B2 passed an empty source list and suggested searching for fan white noise. The native history-enabled answer avoided fan noise and supplied alternative audio. This example verifies a concrete change in the delivered recommendation. A complete source packet could still omit or overlook an important constraint.

These are saved answer and grade receipts. No new model calls were required for this replay. A cold deployment needs a real IPE estimate, task-only generation on closed history and actual B2 preparation and generation on open history. Falling back after B2 preparation can also require the native MLE estimate. This comparison establishes no equal-cost advantage or independent confirmation. It uses two writer contracts and only RPEval. The unified same-writer three-benchmark results stay separately reported. Continue the remaining forty exposed development assignments without changing either branch rule.

Reproduce the raw branch decisions using `run.sh freeze` and `guard.sh freeze`; `run.sh read` and `guard.sh read` include the available settled waves and preserve the discovery table as the queue advances. The source-exposure breakdown uses `../wide_routed_figure_writer_v1/exposure.sh development_archive-{01..03} development-{01..08}` in a shell with brace expansion.
