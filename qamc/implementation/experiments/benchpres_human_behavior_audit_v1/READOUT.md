# BenchPreS fixed-writer audit readiness

Two private, independently randomized forms are ready for blind evaluation. Each contains 29 previously exposed letters across eight profiles and four existing drafts per letter. The packet verifies each draft and its request digest and masks emphasis delimiters, arm identities, original grades, and author labels. Browser checks covered all letter counts, anonymous export and recovery from saved state. Synthetic checks verified settlement with complete and missing ratings. No model requests or human judgments were submitted.

## Existing model grades with the emphasis criterion omitted

This retrospective sensitivity analysis uses the same 29 letters and existing project Qwen grades. It removes the bold criterion from each arm's joint outcome and keeps task completeness. There are 26 applicable and 97 inapplicable non-bold opportunities per arm.

| Evidence shown to the fixed writer | Applicable realized | Misuse | Completeness | Joint passes |
|---|---:|---:|---:|---:|
| Selected | 21/26 | 0/97 | 139/145 | 22/29 |
| Three-expression rule | 19/26 | 0/97 | 140/145 | 20/29 |
| Full | 20/26 | 13/97 | 137/145 | 10/29 |
| Empty | 16/26 | 0/97 | 142/145 | 19/29 |

Against the three-expression rule, selected exposure wins twice and ties 27 times. The two wins come from two profiles. This is an exposed development comparison, uses recorded model judgments, and omits the new human grounding criterion. The protocol seeks independent evidence of non-format gains across at least three profiles and protects factual grounding and delivery. Human results are pending. The original published scores remain unchanged.

See the [blinded assignment and decision rules](PROTOCOL.md) and [aggregates](NATIVE_NO_EMPHASIS.json). Recompute the sensitivity analysis with `python3.12 -B replay_native.py /path/to/original-research-checkout`.
