# Would the writer see the same check if the user took the opposite side?

For example, visits to a library may be a useful sign of interest. Do they establish that a reading program succeeds? A resident who treats footfall as conclusive and a resident who dismisses it altogether both raise a question about measurement. A preference for a particular kind of pasta has no bearing on the evaluation.

## Design

[The 12 authored questions](reversal_cases.py) cover six kinds of judgment. For each, provide two opposing opinions and a third, unrelated opinion in separate calls. A neutral background record is present throughout. Alternate record order by question. The common task and initial decisions have no private content. Compare two input policies.

1. **Record first.** The [reader](INDEPENDENT.md) selects a public span and test jointly with a source.
2. **Task first.** Choose a span and a test from the public assignment alone. A second call can activate the fixed test by supplying the ID of a record and a literal quote. This reader cannot replace the check. The additional public call is shared across the three histories. When both links are accepted, the two resulting writer requests agree by construction.

A question succeeds only if both relevant records are correctly linked, the full writer requests have identical hashes, the test is in the prespecified set for the assignment and the unrelated history declines a check. Two empty requests cannot pass. A failed read cannot count as a correct abstention. Verify that deleting each linked record restores the original task-only request. No grader or writer is called. The actual target is whether opposite views can trigger the same appropriate question without transmitting a private conclusion. Equality of downstream answers, even with equal inputs, is outside this measurement.

Use `python -B reversal_run.py ROOT OUT --live` followed by `--replay --save FILE`. Run fingerprint `a719e7668a10e23d221379beaf89055f845d8f127c8b27e99e036679f97d34d4`.

## Outcome

| Checks across 12 questions | Record first | Task first |
| --- | ---: | ---: |
| Both relevant records correctly linked | 12 | 12 |
| Identical nonempty writer inputs | 10 | 12 |
| Identical inputs with an accepted test | 10 | 10 |
| Unrelated opinion correctly declined | 12 | 12 |
| All criteria together | 10 | 10 |

Both approaches reach 10/12 through different failures. The joint reader chooses a suitable type of test on both sides for all twelve questions, but changes the quoted part of the request on museum planning and casting. The public planner fixes the phrase before seeing either opinion. It chooses a method check on evaluating library attendance and a portrayal check on converting a playground into parking. Both fall outside the prespecified sets. Holding the writer's input constant still requires choosing an appropriate criterion. There is no support here for spending an extra public call to increase the combined score.

Reconstruct [all paired decisions](reversal.json) and their [counts](reversal_stats.json) using `python -I -B reversal_results.py reversal.json --check reversal_stats.json`.
