# Sensitivity to grader disagreement

The unit is one question and its two active profiles. The analysis uses the frozen outputs from [the paired study](DESIGN.md). It asks how much each reported total could change if each disputed rating were resolved in favor of either grader. The resulting intervals are attainable ranges on the observed questions. They do not quantify sampling uncertainty, shared grading errors or the performance of a deployed selector.

## Run offline

```sh
python -B limits.py --self-test
python -B limits.py path/to/scores.json
```

Python 3.9+ and the standard library suffice. The script reads a list produced by `collect.py` and prints aggregate JSON. It makes no network calls and writes no files. The same result is available in Python.

```python
import limits

summary = limits.report(data)
gap = summary["graded"]["common"]["P-S"]
delivery = summary["strict"]["arms"]["compiled"]["A-S"]
```

## Input and interpretation

Each question contains exactly two `profiles`. Each profile's `delivery` maps an arm name to a zero-based text index or null. Both use the same `empty` index. The score array is indexed by text, grader (GLM, DeepSeek), then profile. A text reused by multiple arms or both profiles keeps one rating per profile and grader. Equal indices in different questions have no connection.

`coverage` counts questions, profile assignments, distinct texts summed within questions, rating cells per grader, missing ratings in grader order and undelivered assignments per arm. There are two rating cells per distinct text per grader. A failed Empty request leaves two assignments undelivered. `disputed` counts disagreements with both ratings present. `variable_graded` and `variable_strict` count cells where the two effective scores differ after scoring missing ratings as zero and applying the indicated scale.

In `graded` mode, 0, 1 and 2 receive 0, 0.5 and 1. In `strict` mode, only 2 receives 1. Missing grades receive zero for the affected grader as specified in the protocol. If one grader is missing, a cell can therefore take zero or the other grader's score. A failed delivery always earns zero. The calculation uses one fixed zero row for failures, which leaves all maxima unchanged when a valid text exists.

Each numeric result is a pair of endpoints [minimum, maximum] **for that statistic**. Different endpoints can require different resolutions. Resolve each text–profile cell once within a question, then use that same value for every appearance in the contrast. Sum per-question extrema for the panel. At 24 questions, totals for B, S, P and A have a maximum of 48. Divide score totals by 48 for mean utility per profile. Counts of questions have denominator 24.

| Key | Quantity |
| --- | --- |
| `common` | B uses Empty. S maximizes the two-profile sum over one common text. P sums the two profile-specific maxima. The pool includes all delivered texts for the question. |
| `S-B`, `P-S`, `P>S` | The first two are utility gains. The last counts questions with a positive gap. A gap of 0.5 is possible on the graded scale. |
| `arms[arm]` | A scores the arm's own two deliveries. A−B and A−S compare them with Empty and the common pool's best shared text. A>S and A<S count questions. |
| `arms[arm].restricted` | Recompute the pool statistics with only Empty and that arm's two deliveries. |
| `compiled_minus[arm]` | Actual Compiled utility minus actual utility for each other nonempty method on the same ratings. |

## Why the bounds are sharp

Write L and H for the lower and higher effective scores in each cell. A resolution chooses one of these values per cell. For any ordered pair of text indices (a,b), let its value be the score of a for profile 0 plus the score of b for profile 1. Empty and actual deliveries fix such a pair. S maximizes this value over equal indices, and P maximizes over all pairs in the pool.

Every utility contrast here subtracts one maximum from another, allowing a singleton for a fixed pair. Start from a resolution attaining the largest contrast and fix a winning pair on the positive side. Raise its two cells to H and lower all other cells to L. Any pair on the negative side gains at most the increase in the fixed pair because it can reuse each raised cell at most once. This preserves the maximum contrast. Reversing the argument with a winning pair on the negative side gives the minimum. This also bounds the monotone sign indicators. All-L and all-H give the extrema of the individual utility levels.

With n distinct texts, the program checks at most 2 + 2(n + 1)² resolutions including the fixed failure row. Using only the two uniform resolutions can miss the largest P−S. For example, suppose one grader assigns both texts zero for both profiles and the other gives both texts full credit for both profiles. Each grader gives P−S = 0. Resolving each text in favor of a different profile gives P−S = 1.

The self-test checks hand-computed values, repeated text indices and complete failure. It then compares every reported score bound with exhaustive enumeration of all cell resolutions for 300 seeded random panels of up to five texts, on both scales.
