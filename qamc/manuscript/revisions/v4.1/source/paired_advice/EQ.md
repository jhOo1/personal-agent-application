# Expanding an answer pool at a fixed generation budget

## Design

The unit is one of 24 fixed questions with the same two active profiles. Keep the existing Empty answer and both first-batch Compiled and Full deliveries. In a second batch, request one additional answer for each Compiled and Full input on each side, using the same question-only plan, temperature and writer settings. The new draw has its own generation slot even when the request matches the earlier one exactly. This gives four added slots per question. Keep failures and all duplicate outputs. Reuse a rating whenever the text and target profile coincide within a question.

The two expansions in a comparison share the same three starting slots. Each adds two slots, one per profile. Subscripts mark batches. Each C or F symbol below represents both deliveries from its batch.

| Comparison | Base | Repeat | Mix |
| --- | --- | --- | --- |
| Compiled first | E, C₁ | E, C₁, C₂ | E, C₁, F₂ |
| Full first | E, F₁ | E, F₁, F₂ | E, F₁, C₂ |

**Primary outcome.** With Compiled first, compare P(Mix) − P(Repeat) separately for GLM and DeepSeek. A positive difference favors adding Full in the second batch. With Full first, a positive difference favors adding Compiled. The mirror reuses the same questions and second-batch replies. Report the two comparisons separately.

Both expansions have 120 scheduled slots across 24 questions. The number of distinct usable candidates can differ. The contrast compares these two ways to spend the next two generation slots. It cannot isolate a general effect of diversity from the properties of the two policies, repeated outputs or failed deliveries.

## Scoring

The anonymous ledger has the same structure as the paired rating file. Each question has two `profiles`, each with a `delivery` mapping from `empty`, `compiled`, `full`, `compiled2` and `full2` to zero-based indices or null. Empty has the same index on both sides. The `scores` array is indexed by distinct text, grader (GLM, DeepSeek) and profile. It stores first-line grades of 0, 1 or 2, or null for an unusable grade. Divide the integer by two. Missing grades score zero. The collection process supplies the text indices and first-line grades. The anonymous ledger alone cannot verify the original generation settings.

Within each pool, remove duplicate text indices and failed deliveries before choosing. A failed Empty receives zero for the baseline. An empty pool scores zero throughout. Every question retains its two profile assignments.

- B sums the two scores for Empty.
- S takes the best two-profile total available from a single text.
- P sums the two profile-specific maxima. Each profile can use any text from the pool.
- S−B measures the available improvement from sharing. P−S measures the extra value of choosing separately.

Compute these statistics within question and sum them over 48 profile assignments. Report the quantities for each pool, each expansion minus its base, and Mix minus Repeat. A contrast in P−S equals the change in P minus the change in S.

Under a single grader, a shared solution exists if P = S. This includes ties at zero, which do not establish that a useful answer exists. Separate choices improve the maximum when P > S. Report the four transition counts and zero-based row indices for Base → Repeat, Base → Mix and Repeat → Mix. Even when P and S both increase, their difference can decrease.

For the secondary cross-grader check, one grader selects the maximizing text for S or the maximizing texts separately for P. Give every distinct tied optimum equal weight for each choice. Evaluate using only the other grader's scores, including for B. Reverse directions and take the arithmetic mean within each question. These transferred differences can be negative. The transition tables use the two single-grader views only.

## Uncertainty and reproduction

Resample 24 whole questions with replacement 10,000 times using `Random(47024).choices`. Reuse identical draws across all views and pools. Form the paired contrasts within each question before resampling. The 95% percentile intervals use sorted totals at ranks 250 and 9,750. Score intervals use totals out of 48. Transition intervals count questions out of 24. They describe variation across questions conditional on the recorded responses.

Run offline with Python 3.9+ and the standard library.

```sh
python -B equal_budget.py --self-test
python -B equal_budget.py --input path/to/ledger.json
```

The second command prints JSON. In Python, use `equal_budget.report(data)` with the anonymous list. For example, the following fields extract the primary GLM contrast and list questions where a previously separate optimum becomes shared.

```python
import equal_budget

result = equal_budget.report(data)
view = result["compiled"]["GLM"]
gain = view["mix_minus_repeat"]["P"]
interval = view["mix_minus_repeat"]["intervals"]["P"]
rows = view["transitions"]["base_to_mix"]["separate_to_shared"]["rows"]
```

The two anchors are `compiled` and `full`. Each has `GLM`, `DeepSeek`, `GLM_to_DeepSeek`, `DeepSeek_to_GLM` and `mean` views. The mean averages only the two cross-grader directions. Under `coverage.pools`, each pool reports scheduled slots, delivered slots, total distinct texts summed within questions and the distribution of distinct pool sizes. `undelivered` counts missing profile assignments by arm, so a failed Empty counts twice. `repeated_text` counts successful second-batch deliveries identical to the same arm's first-batch answer for that profile.

The self-test uses synthetic profiles to check the mirror, repeated indices, opposite transitions, paired differences, tied choices, missing ratings and complete failures.
