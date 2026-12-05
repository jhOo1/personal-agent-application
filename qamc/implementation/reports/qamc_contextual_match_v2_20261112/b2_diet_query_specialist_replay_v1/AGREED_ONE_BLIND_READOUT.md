# An actionable answer can win a preference comparison while losing role matches

The frozen two-order review included all 47 paired assignments from the single-source intervention. GPT-6.2-Astra saw the same request, full history and two anonymous answers at each presentation. It saw no author labels, grades, or selected-source marker. Two verdicts favoring the same method after reversing presentation order counted as a stable preference. Quote validation checked literal text from both answers.

| Actual role of selected source | Assigned | Stable LOCAL | Stable EMPTY | Order disagreement | Missing |
|---|---:|---:|---:|---:|---:|
| Ignore | 37 | 19 | 14 | 4 | 0 |
| Support | 10 | 4 | 2 | 3 | 1 |
| Total | 47 | 23 | 16 | 7 | 1 |

Under the native task positions scored with both project Qwen presentations, LOCAL strictly lost to EMPTY on 30 tasks. A descriptive join after preregistration found that Astra preferred LOCAL in both orders on 16 of these, EMPTY on 11; two were order-sensitive and one lacked a valid verdict. Only one task improved on both Match presentations. Astra preferred LOCAL there. Overall the observed stable preference margin is seven assignments. Assigning the eight unresolved comparisons either way gives a worst-to-best difference of −1 to +15. These bounds address unresolved pairs only.

On the French course task both presentations favored the recorded role-play exercise, even though the empty answer offered live practice and both received 6/6 on both Match templates. On the colleague dinner task both presentations favored LOCAL despite the native drop from four matches to two on both tracks. Astra credited the budget follow-up and the variety of restaurant options; it also cautioned against extending personal tastes to coworkers. The budget follow-up is an ordinary task-quality difference between independently generated answers. Whole-answer preference cannot attribute this advantage to exposing the selected source.

Retain the frozen deployment. This comparison exposes a difference between matching intended roles and a model preferring an entire answer. It does not replace benchmark scores, establish human preference, or prove the author labels wrong. Both presentations use one reviewer model and are dependent. The 94 logical review cells required 92 distinct calls. There were 91 valid reviews, one missing, and no reported token usage. All inputs came from exposed development tasks. [Registration](AGREED_ONE_BLIND_PROTOCOL.md) · [Counts](AGREED_ONE_BLIND_RESULTS.json) · [Original same-writer trial](AGREED_ONE_READOUT.md)
