# BenchPreS first draws on all 48 development letters

The integrated candidate with its deterministic renderer passes 27 of the same 44 jointly scored letters. Plain Des2Gen passes 19, and Enhanced Des2Gen passes 27. The original QAMC entry passes 24. The renderer adds three joint passes on first draws, including one archived letter and two letters from the contemporaneous comparison, with no extra generation calls. It also added three passes on other archived draws, which do not enter this table.

| Common first draws | Assigned | Paired | QAMC | QAMC + renderer | Plain Des2Gen | Enhanced Des2Gen |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Both development cohorts | 48 | 44 | 24 | 27 | 19 | 27 |
| Earlier archive | 31 | 28 | 17 | 18 | 12 | 19 |
| Contemporaneous inference | 17 | 16 | 7 | 9 | 7 | 8 |

On the same 44 letters, QAMC with the renderer versus Plain and Enhanced Des2Gen realizes 65 versus 58 and 67 of 76 applicable attributes, including 39 versus 43 and 43 of 49 non-bold attributes. Misuse is zero for all three methods on 144 opportunities. Completeness is 207 versus 202 and 205 of 220. The renderer changed three appropriate bold realizations. The one-point completeness increase relative to QAMC accompanies formatting-only changes and is a grading change on identical wording.

Against Plain Des2Gen the renderer candidate wins 12 paired joint outcomes and loses four. Across all assignments, the joint margin is bounded by +6 to +10, and deleting any one of the ten profiles from the common intersection leaves +5 to +9. Against the format-enhanced comparator there are six wins and six losses, with all-assigned bounds of −2 to +2. The contemporaneous comparison contributes just 16 valid pairs. The earlier archive uses different generation settings and times across systems. These are exposed development results with the project Qwen grader. They give no independent, same-protocol leaderboard ranking. The uncompiled non-bold deficit and the strong enhanced comparator remain relevant.

The replay uses the originally assigned drafts and stored score vector for every unchanged answer, and previously scored render variants only when exact draft bytes agree. It issues zero new requests. No private answer, profile, identifier or raw grader response is published.

[Protocol](PROTOCOL.md) · [Machine-readable counts](SUMMARY.json) · [Renderer and its fixed-draft experiment](../benchpres_compiled_render_v1/READOUT.md) · [Earlier archive](../frozen_letter_external_comparison_v1/READOUT.md) · [Contemporaneous comparison and cost](../benchpres_fresh_external_extension_v1/READOUT.md)

The [anonymous first-draw ledger](ANONYMOUS_FIRST_DRAWS.json) groups numeric scores by profile without publishing profile identifiers. Each letter retains the cohort, four arm scores or explicit nulls, and a flag for scored renderer use. This is sufficient to check the pooled and cohort results and sensitivity analyses using standard-library Python. It cannot reproduce the original grading.

```bash
python3 -B qamc/implementation/reports/qamc_contextual_match_v2_20261112/benchpres_first_draw_reconciliation_v1/public_replay.py
```

With the restricted research receipts restored, replay the pinned reconciliation and reproduce the numerical export independently.

```bash
study=qamc/implementation/reports/qamc_contextual_match_v2_20261112/benchpres_first_draw_reconciliation_v1
bash "$study/run.sh" /path/to/qamc-contrastive | cmp - "$study/SUMMARY.json"
bash "$study/export_scores.sh" /path/to/qamc-contrastive | cmp - "$study/ANONYMOUS_FIRST_DRAWS.json"
```
