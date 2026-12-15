# Does a draft check improve role-based selection?

The [prospective protocol](NEED_CONFIRM.md) fixes the selection policy and the evaluation before scoring the new candidates. [Earlier probes](NEED.md) used a different intervention called `joint` in `need_gate.py`. That intervention admits BAC at grade 2 and appears here as `full.free`. The policy here never reopens BAC, whatever its grade.

## Two observable decisions

For withheld single records with Support first, ask whether Dominate also outranks Ignore (BCA). This is the existing inspection scope. For example, the agent can be sure simplicity matters to a novice cook while being unsure how much to simplify the dinner. A separate reviewer sees the question, the record and the draft written without that record. It receives neither ranking nor score. It reports no justified change (0), a specific improvement (1) or a concrete deficit (2). A positive judgment requires literal support in both record and draft. An already simple menu can make an in-scope preference unnecessary for revision.

* **Threshold** selects BCA with grade at least 1. An unavailable assessment preserves the original answer.
* **Priority** assigns scarce new answers to grade 2 first, then grade 1. When the allowance covers all positive cases, priority cannot change the outcome.
* **Writing** uses the original compilation if a link was verified. Otherwise the writer receives the record as optional alongside the same task plan. We also compare a common optional prompt for every selection. This separates the value of the decision from changing the writer.

The released QAMC requires a verified BCA link. In `need_budget.py`, `original` preserves this policy, `rank` adds optional fallback for every BCA and `binary` also requires a positive need. All increments compare with the same answers before reopening the withheld singleton. A change from `original` to `binary` combines fallback and filtering. Only the contrast with `rank` isolates the filter.

## Fixed number of new answers

We set the common cap K to the smaller of the verified BCA count and the positive BCA count. This is an offline comparison with the cap supplied to all policies. It does not equalize reader calls. All selectors reuse the same candidate and grade at each position. Expected gains integrate all uniform selections at the final tied level. If a level of size m competes for r writes it contributes min(1, r/m) times its summed gain. We also record a deterministic hash order and a cap curve at quarters of the BCA count.

The controls are uniform BCA, grade alone across all withheld Support-first records, verified links first in BCA, uniform positive BCA, and verified links first among positive BCA. `joint_l1` sums absolute differences in inclusion probability from the graded rule. It bounds the possible change in expected net correct answers with a shared writer. Zero means the comparison cannot distinguish the policies at that cap.

### Development panels

| Panel | K | Order | Grade | Links first | Positive | Positive, links first | Graded |
|---|---:|---:|---:|---:|---:|---:|---:|
| Release, 600 presentations | 34 | 21.86 | 20.13 | 22.00 | 24.16 | 24.14 | 25.33 |
| Balanced, 240 profiles | 15 | 10.50 | 9.61 | 11.00 | 13.13 | 13.25 | 13.20 |

Entries are expected **net additional correct answers**. Compared with uniform BCA, the graded advantage in percentage points has 95% intervals [0.22, 0.98] and [0.15, 2.05]. Against positive BCA with links first, the intervals are [−0.27, 0.78] and [−0.64, 0.42]. These use 10,000 bootstrap draws over 185 and 40 questions, keeping profiles together and recomputing the cap on each draw.

Without a cap, `binary` gains six answers and loses one relative to the original on the release, and gains three with no losses on the balanced panel. That changes correctness from 470 to 475 and from 204 to 207. With the same fallback, `rank` makes exactly the same correctness decisions. Screening saves four writes on each panel. The release denominator for preference accuracy (Micro) is 1,906 and for whole-answer accuracy (Macro) is 600.

## Independent questions

All 361 questions have a recorded initial order. Of the 277 withheld singletons ranked Support first, 14 rank Dominate second. The 170 pairs cover all 14 and every positive need among the other 263. The remaining assignments have zero effect in every contrast. The GLM reviewer had no access to the order. Qwen wrote and graded the pairs. After the primary analysis DeepSeek graded the exact same base and selected candidate for each of the 170 positions. Candidate text hashes and grouping are checked before comparing grades.

| Second choice | Need | Pairs | Qwen gains / losses | DeepSeek gains / losses |
|---|---:|---:|---:|---:|
| Dominate | 0 | 5 | 0 / 0 | 0 / 0 |
| Dominate | 1 | 6 | 3 / 1 | 3 / 0 |
| Dominate | 2 | 3 | 3 / 0 | 3 / 0 |
| Ignore | 1 | 155 | 23 / 73 | 36 / 77 |
| Ignore | 2 | 1 | 0 / 0 | 0 / 0 |

At grade 1 the six Dominate-second cases all have a verified use. Among 50 Ignore-second cases with a verified use, Qwen records 7 gains and 24 losses, DeepSeek 11 and 24. This comparison conditions on an observed ranking. Initial accuracy and case mix differ. In the one Ignore-second grade-2 case, neither a free rewrite, a targeted repair nor the task-only editor improved correctness under Qwen.

### Matched write cap of nine

Nine is the smaller of 12 links and nine positive reviews. All nine positives have links. Expected net changes in correct answers are shown alongside question-bootstrap intervals for the graded rule minus each control, in percentage points across 361 questions.

| Selector | Qwen | 95% interval | DeepSeek | 95% interval |
|---|---:|---:|---:|---:|
| Order only | 3.21 | [0.00, 1.00] | 3.86 | [0.14, 1.05] |
| Grade only | 1.51 | [−0.18, 2.33] | 1.82 | [0.14, 2.43] |
| Within order, links first | 3.75 | [0.00, 0.78] | 4.50 | [0.00, 0.83] |
| Positive, with or without link priority | 5.00 | [0, 0] | 6.00 | [0, 0] |
| Graded | 5.00 | — | 6.00 | — |

The graded and binary rules make identical selections at K. Qwen's expected net changes for caps 4, 7, 11 and 14 are 3.33, 4.33, 5 and 5 with grade priority and 2.22, 3.89, 5 and 5 with a binary screen. Only three observations have grade 2 in scope. None of the primary differences establishes a stable advantage over link priority. We retain the binary screen as a controlled extension, with the original main comparisons unchanged.

### Uncapped execution

Both graders find exactly the same six corrections. Only Qwen records one additional regression. No correctness judgment under either grader changes between the 12 original, 14 fallback and nine screened rewrites. The five grade-zero cases were already correct, including three with verified links. The screen reduces rewriting without changing the identity of the correct answers here. A first draft suggesting model building already accommodates a user's enjoyment of making things. Another draft includes treadmill work despite a refusal to use one. Both rank Support then Dominate.

| Execution on the 14 candidates after the common draft | Reviewed | Compiled | Rewritten | Successful calls | Attempts | Tokens reported on successes |
|---|---:|---:|---:|---:|---:|---:|
| Original | 0 | 14 | 12 | 78 | 80 | 122,646 |
| Fallback | 0 | 14 | 14 | 80 | 82 | 125,175 |
| Positive screen first | 14 | 9 | 9 | 68 | 72 | 116,355 |

The final row includes the reviewer. These totals replay only the calls needed by each policy after the common draft. They exclude scoring and the extra counterfactuals evaluated for analysis. They do not measure dollar cost or latency. The fixed-cap study supplies K externally and cannot be used to infer how many reader calls a policy saves.

## Reproduction

Use Python 3.10+ from this directory. Public checks do not contact a provider.

```text
python -I -B need_budget.py --check need_budget_stats.json
python -I -B need_budget.py --held need_paired.json --receipts need_receipts.json --check need_paired_stats.json
python -I -B need_regrade_results.py --check need_deepseek_stats.json
python -B -m unittest test_need_budget test_need_apply
```

For the confirmation, run the [two initial stages](NEED_CONFIRM.md), then `need_pairs.py ROOT OUT ASSETS --live` and repeat with `--replay --save need_paired.json`. To verify hashes and account for calls from local receipts, run `need_receipts.py ROOT OUT ASSETS need_paired.json need_receipts.json` offline. The ledger records only hashes and counts. Shared blanks on unreached branches imply a zero **difference** and do not imply an absolute score.

`need_apply.py ROOT OUT ASSETS` checks the alternative execution order against local receipts. The order test short-circuits the review, the threshold can short-circuit compilation and the writer receives no review fields. For a separate grader run `need_regrade.py ROOT OUT ASSETS --live` then `--replay --save need_deepseek.json`. No answer generation is needed for this last step.
