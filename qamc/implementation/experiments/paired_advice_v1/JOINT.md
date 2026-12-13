# Joint removal in the original 600-task Qwen ablation

Run `python -B combine.py`. This is a reconstruction using the shared response journal of the original [component evaluation](../../reports/qamc_contextual_match_v2_20261112/rpeval_qwen_release_components_v1/PROTOCOL.md). It does not sample another answer.

In the specialist, the bypass can change admission only if the valid prior has **no** Drive-first record. In that case, even a newly admitted packet cannot satisfy the projection predicate requiring a **visible** prior Drive. If the prior already has a Drive-first record, bypassing this test changes nothing. Outside the specialist the projection callback is absent, including for the general reader fallback. Hence on every path the joint intervention uses one of the recorded terminal inputs. Observed disjointness alone would be insufficient to exclude an interaction on a newly opened path.

The 295 and 55 changed-input sets do not intersect. On every unchanged input, the entire score vector equals QAMC's. Select the corresponding intervention score on each changed input and the original score elsewhere. All three original conditions have 600 grades.

| Preferences | N | QAMC whole | Both off whole | Only QAMC | Only both off | Both off positions |
|---|---:|---:|---:|---:|---:|---:|
| Single | 300 | 218 | 233 | 32 | 47 | 233/300 |
| Multiple | 300 | 182 | 135 | 67 | 20 | 1247/1606 |
| All | 600 | 400 | 368 | 99 | 67 | 1480/1906 |

On multiple preferences, enabling the two operations yields 47 more fully correct requests (39 from the reader veto, eight from projection). Both off retains routing, packet construction, task planning, fallbacks and the writer. It is not a baseline method. The different matching sets in Tables 4 and 5 preclude attributing a residual by subtraction.
