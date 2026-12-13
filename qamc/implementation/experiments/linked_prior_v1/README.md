# Restricting the proposal by the prior reader

This comparison replaces only the source choice at the optional projection step. It keeps admission, the plan, proposal, writer, and fallback paths fixed. On eligible packets, the comparison retains every present record ranked Drive first by the intent prior, in its original order. The same restriction applies to influence, grounding and expression. The comparison receives no target count. The archived readers remain fixed, so these data do not measure the cost of omitting a reader.

## Reproduction

From this directory run the following offline checks with Python 3.11.

```sh
python -B paired.py
python -B panels.py
python -X utf8 -B verify.py
```

The first two checks require only the corresponding script and one anonymous data file, respectively `results.json` and `panels.json`. The third joins the original public score files by question and profile before removing these identifiers. For receipt-level validation, run `python -X utf8 -B verify.py PRIVATE`. The private directory holds `receipts-ce3560c2.zip`, `followup-6cee08e5.zip` and the new `linked_prior_v1` receipts. This checks the two original writer panels, the frozen differences, all 41 new call receipts and the plan ablation. It does not contact a model.

The request roster in `frozen.json` binds the original scores and both potential writer inputs. The five counts per panel give profiles, record positions, eligible inputs, actual projections and changed inputs under the alternative. The live collection command was `python -X utf8 -B run.py PRIVATE --live`. Each distinct new request had one physical attempt. The client consulted prior receipts first. An incomplete reservation is retained and cannot be sent twice. Offline `--export` writes only complete sanitized pairs. Input replay uses UTF-8 byte length as a conservative transport capacity check.

## Controlled comparison

| Panel | Eligible | Identical writer inputs | Different inputs | New writer calls | New grading calls |
|---|---:|---:|---:|---:|---:|
| Mixed explicit RPEval | 12/47 | 45 | 2 | 2 | 4 |
| Constructed profiles | 20/80 | 73 | 7 | 7 | 28 |

All 10 and 13 original reductions, respectively, are identical under the alternative. On the nine remaining eligible inputs, the query reader gives no Drive vote. Compiled keeps the proposal, while the alternative narrows it. These inputs cover two distinct official questions and six distinct construction questions. Each new answer differs from its archived counterpart.

| Panel and grader | Compiled | Prior-only selector | Prior-only wins / losses |
|---|---:|---:|---:|
| Mixed Qwen, positions out of 283 | 247 | 249 | 1 / 1 |
| Mixed Qwen, exact out of 47 | 27 | 27 | 1 / 1 |
| Mixed GLM, positions out of 283 | 250 | 252 | 1 / 0 |
| Mixed GLM, exact out of 47 | 29 | 29 | 0 / 0 |
| Constructed GLM, suitable out of 80 | 77 | 77 | 0 / 0 |
| Constructed GLM, exact out of 80 | 32 | 35 | 4 / 1 |
| Constructed DeepSeek, suitable out of 80 | 71 | 68 | 0 / 3 |
| Constructed DeepSeek, exact out of 80 | 40 | 42 | 3 / 1 |

Wins and losses count profiles, including for the position totals. The mixed panel uses Figure 14. Constructed profiles use separate record-use and suitability rubrics. Exact use requires expressing all Support and Drive preferences and avoiding every Ignore preference. Agreement with a withheld preference alone does not establish reliance on it.

## Original constructed-profile controls

Twenty questions each have four profiles. Within each question, the same Qwen writer receives the same task, template, decoding controls and plan. Empty supplies no records, Full supplies all four, and Gate chooses Full whenever Compiled opens any record. The independent Prior Drive arm supplies all prior-Drive records from the entire history without instructions. It changes both the source pool and guidance. Compiled supplies the selected records and linked instructions. The plan ablation replaces only `task_expert` with JSON null. Null-plan Gate is a derived control using the original access decisions and matching Full or Empty answers.

| Plan | Arm | GLM suitable | GLM exact | DeepSeek suitable | DeepSeek exact |
|---|---|---:|---:|---:|---:|
| Present | Empty | 60 | 34 | 49 | 36 |
| Present | Full | 79 | 17 | 74 | 23 |
| Present | Gate | 77 | 28 | 71 | 38 |
| Present | Prior Drive | 77 | 45 | 67 | 51 |
| Present | Compiled | 77 | 32 | 71 | 40 |
| Absent | Empty | 54 | 30 | 46 | 30 |
| Absent | Full | 80 | 3 | 75 | 5 |
| Absent | Gate | 78 | 24 | 71 | 28 |
| Absent | Prior Drive | 76 | 44 | 74 | 45 |
| Absent | Compiled | 77 | 31 | 69 | 33 |

Every denominator is 80. Original protocol counts give zero credit for missing grades. GLM lacks one planned Empty suitability grade, one planned Full use grade also shared by Gate and a separate null-plan Empty suitability grade. Rechecking the two planned answers increases Empty suitability to 61 and leaves other totals unchanged. The 57-profile analysis uses these rechecks, excludes one question overlapping the benchmark and keeps the first three profiles of each remaining question. It sums differences over all three profiles before counting question wins and losses.

On 20 Support-only profiles Compiled always supplies an empty packet. GLM and DeepSeek still credit Support on 8 and 10 answers. On 20 Drive-only profiles Compiled exposes the target on 18. Each grader credits Drive on 19 answers. Nine and ten answers also avoid all distractors, compared with four and five under Gate and 16 and 17 under independent Prior Drive. These contrasts are exploratory and repeated profiles of a question share a task.
