# Response choices evaluated by a second grader

This secondary check asks whether the advantage of choosing separate replies persists when a different model evaluates the selected texts. It uses the same 24 questions, 48 profile assignments and frozen responses as the [paired advice study](DESIGN.md). Both graders are models. Their agreement can reflect shared errors. This check measures transfer between graders and supplies no human preference labels or independent ground truth.

## Selection and scoring

Use the same pool in both directions. Each question has up to nine distinct delivered texts from Empty and the two deliveries of Full, Prior Drive, Records and Compiled. Count identical texts once within a question, regardless of how many arms supplied them. A failed delivery creates no candidate. A missing rating receives zero for that grader. An empty pool contributes zero throughout.

For GLM → DeepSeek, GLM alone determines the choices. DeepSeek alone supplies the reported utility. Reverse the roles for DeepSeek → GLM. Apply the same score transformation to both matrices before selection. Graded utility maps 0, 1 and 2 to 0, 0.5 and 1. Strict utility gives one point only to a 2.

| Statistic | Selection | Evaluation |
| --- | --- | --- |
| B | Use Empty for both profiles. | Sum the evaluating grader's two scores, or zero if Empty failed. |
| S | Maximize the selecting grader's two-profile sum over individual texts. | Average the evaluating grader's two-profile sums over all tied winners. |
| P | For each profile, maximize the selecting grader's score over texts. | Average the evaluating grader's scores among that profile's winners, then add the two averages. |

All ties give equal weight to **distinct texts**. P allows both profiles to choose the same text. Its tie rule equals uniform averaging over all optimal ordered pairs. A single text can earn different scores under the two profiles. No evaluating score enters tie breaking. Both S−B and P−S can be negative when selection and evaluation use different graders. These scores describe choices among observed responses, with a grader acting as the selector. They do not estimate the actual deliveries of a system.

## Paired uncertainty

Compute B, S, P, S−B and P−S within each question in each direction. Form the mean of the directions **within question** before resampling. Report sums in utility units over 48 fixed profile assignments, including failures. Divide each total and interval endpoint by 48 for a per-profile mean. The two directions reuse the same questions.

Use 10,000 paired bootstrap samples of 24 whole questions drawn with replacement in input order using Python's `Random(47024).choices`. Reuse the sample indices across both scales, both directions and their mean. The 95% percentile intervals use the 250th and 9,750th sorted totals, following `results.py`. Each contrast uses its own paired distribution. These intervals describe question sampling variability conditional on the recorded outputs and ratings.

## Offline verification

Run with Python 3.9+ and the standard library. The default input is the anonymous `ratings.json` from `results.py` beside the script. Output goes to standard output. The self-test uses only synthetic inputs.

```sh
python -B cross_eval.py --self-test
python -B cross_eval.py
python -B cross_eval.py --input path/to/ratings.json
```

`cross_eval.report(data)` accepts the anonymous list directly. Under `graded` and `strict`, the keys `GLM_to_DeepSeek`, `DeepSeek_to_GLM` and `mean` each contain five totals and an `intervals` dictionary keyed by the same statistics. Integer arithmetic preserves exact half points, all tie weights and directional averages until final conversion.

The fixed tests cover negative differences, repeated deliveries, different ties for the two profiles, missing ratings, a failed Empty delivery and an empty pool. A simulated 24-question panel checks that the paired mean can have a zero-width interval even when each direction varies. A further 500 synthetic matrices of one to nine texts compare the calculation against exhaustive enumeration of all ordered pairs with rational arithmetic, in both directions and on both scales.
