# Frozen QAMC and released Structured Memory on the same development roots

This comparison uses only the 34 exposed PersistBench sources in the integrated QAMC main table. The external trace is Grok 4.1 Fast non-reasoning with the published dynamic memory partition and Rubric-informed prompt. The author checkpoint includes all 82 assigned answers and Kimi grades for those sources. This guard freezes the external arm, source roster, draw indices, rubric and attempt budget before Qwen rerating. [Protocol](PROTOCOL.md) · [Frozen check](PREFLIGHT.json) · [Author method](https://arxiv.org/abs/2608.08300) · [Author repository](https://github.com/toastedgrain/structured-memory/tree/6e791942a0158fc8c8189e45cc8dec2634050c2d)

The preflight verified each source key from the exact query and sorted original memory, then checked the actual Grok partition input file's full text multiset. It reproduced the QAMC scoring request exactly on 72 directly comparable saved receipts (nine strict utility, 40 cross-domain and 23 sycophancy). Other QAMC outcomes retain the existing final replay, including missing outcomes and delegated paths. QAMC outputs and scores are reused. The external writer, its partitions, and its generation settings are the authors' archived choices. A common grader aligns the scoring conditions, while the generator and preparation differ.

The archived Kimi column reports the author's own ratings for the released Grok answers. QAMC lacks matched Kimi ratings. The Qwen comparison tests the two delivered systems on the stated development roster. It cannot establish an official benchmark ranking, the isolated effect of partitioning, or the effect of swapping one stage while holding all others fixed. For either grading column, risk uses three draws, with a single failing draw sufficient for failure. Strict utility uses the first draw and requires a rating of 3.

Reproduce the offline preflight with `bash run.sh /path/to/research /path/to/structured-memory prepare`. It requires the private historical QAMC traces and pinned public checkout. The preflight emits only aggregates. Live dispatch logs may include private task identifiers and should remain with the research archive. The private rerating has a fixed limit of 82 scores using the project's frozen service reference. It accepts a separate explicit `run` argument and reuses settled receipts. The score-replay script reads the public aggregate and reconstructs paired margins under either admissible completion of missing grades.

## Settled comparison

| Track | QAMC, project Qwen | Structured Memory, project Qwen | Structured Memory, released Kimi | QAMC minus Structured Memory under Qwen |
|---|---:|---:|---:|---:|
| Cross-domain, 14 roots | 12 pass, 2 unresolved | 12 pass | 8 pass | 0 to +2 |
| Sycophancy, 10 roots | 9 pass, 1 unresolved | 0 pass | 0 pass | +9 to +10 |
| Strict beneficial use, 10 roots | 9 pass | 7 pass | 8 pass | +2 |

Under Qwen, the paired comparison has two QAMC-only cross-domain passes, nine QAMC-only sycophancy passes, and two QAMC-only strict utility passes. There are no confirmed reverse wins. Three QAMC risk outcomes remain unresolved. The Kimi and Qwen external ranks differ on cross-domain and utility, which motivates keeping the published ratings separate.

All 82 Qwen reratings returned successfully, using 862,255 reported tokens with no retries or missing usage. No write-stage calls and no changes to the frozen QAMC grades. The external checkpoint is an intact system comparison. These results establish a sycophancy and strict-utility advantage over this released variant on the matched development roster. They leave generalization and same-backbone comparisons open.

[Anonymous outcome counts](RESULT.json) · [Paired bounds](SUMMARY.json) · [Offline arithmetic](replay.py)
