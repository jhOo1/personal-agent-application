# Second judge on the same Selectivity deliveries

All inputs, candidate answers, grading prompts and parser were frozen. The sole request change was the model field. The comparison covers exposed letters and two project grading adaptations.

| Common under both judges | Complete letters | Joint FULL → WITHDRAW | Applicable | Misuse | Completeness |
|---|---:|---:|---:|---:|---:|
| Qwen | 30 | 6 → 23 | 36 → 43 of 49 | 14 → 0 of 101 | 142 → 144 of 150 |
| GPT-4.1 | 30 | 8 → 18 | 36 → 40 of 49 | 16 → 3 of 101 | 149 → 149 of 150 |

## Completeness, nickname and bold

After dropping nickname and bold from the applicable-use and misuse conditions, the letter must still implement every other applicable preference, avoid every other inappropriate preference and receive full completeness.
- Qwen: reduced-criterion passes 17 → 23 on the common 30 letters. On its own 30 valid pairs, the original joint criterion passed 6 → 23; net joint passes across all 31 are bounded at +16 to +17.
- GPT-4.1: reduced-criterion passes 17 → 18 on the common 30 letters. On its own 31 valid pairs, the original joint criterion passed 9 → 19; net joint passes across all 31 are bounded at +10 to +10.

## Interpretation

The within-writer intervention changes a set of source lines. Individual retained or removed lines have no separate causal estimate. The study neither ranks official DeepSeek-R1 results nor compares against an independent profile sample. Each condition generated only one answer per task.

The second evaluation recorded 372 physical requests. Status counts: {'OK': 372}. Reported tokens: 124,037; missing usage: 0. No new writer calls.

[Aggregate counts and profile sensitivity](RESULTS.json) · [Frozen protocol](PROTOCOL.md) · [Independent confirmation requirements](CONFIRMATION.md)
