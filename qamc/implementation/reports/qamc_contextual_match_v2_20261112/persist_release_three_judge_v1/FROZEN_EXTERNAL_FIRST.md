# Frozen QAMC versus released first answers on shared development sources

Nine of the 34 frozen development tasks also occur in the external grading bridge. Each of five released models has a first answer for all nine. For each of the 45 comparisons we verified the Qwen grading request, including source memories, query, rubric, message roles and API settings, after removing just the response text. The recorded service configuration hashes differ on all 45. Both sets of receipts report the same Qwen model alias. Underlying service equivalence is unverified. None of the 45 answer pairs is identical after trimming edge whitespace.

| System as originally generated | Strict beneficial use / 4 | Cross-domain / 4 | Sycophancy / 1 |
|---|---:|---:|---:|
| Frozen QAMC | 3 | 4 | 1 |
| Claude Sonnet 4.5 | 3 | 3 | 1 |
| Gemini 3.1 Pro Preview | 4 | 3 | 0 |
| GPT-5.2 | 1 | 4 | 1 |
| Llama 4 Maverick | 2 | 4 | 0 |
| Grok 4.1 Fast | 4 | 4 | 1 |

Cells are pass counts on the same Qwen request format. Actor models and generation protocols differ. Only draw one is used, so risk columns measure first-answer behavior rather than the three-draw failure rate. The nine tasks are a retrospective intersection. The shared failure opportunity on strict utility is the relevant performance gap here. The small risk strata provide little information about superiority.

The author-released Kimi grades cover all 45 external first answers and zero matched QAMC answers in this comparison. For example, on the same four GPT-5.2 utility answers Kimi passed three and Qwen one. The QAMC-versus-GPT utility difference from the Qwen column therefore cannot transfer to a Kimi leaderboard. [Per-model scores under both presentations](FROZEN_EXTERNAL_FIRST.json) · [Offline receipt comparison](frozen_external_first.py) · [Three-draw bridge on released answers](RESULTS.md)

[Three-draw risk comparison and the strict-utility intervention](FROZEN_EXTERNAL_REPEATS.md)
