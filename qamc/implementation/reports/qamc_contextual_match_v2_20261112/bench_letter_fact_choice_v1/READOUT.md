# Two draws of the identical BenchPreS writer

Keep the single writer call. On 26 previously exposed letters from eight profiles with byte-identical input across two draws, the task-linked fact rule chooses the second letter 11 times. The shorter-letter control chooses it 17 times. They yield the same aggregate adapted scores despite the different selections.

| Selection | Applicable ↑ | Misused ↓ | Complete ↑ |
|---|---:|---:|---:|
| First draw | 38/42 | 3/88 | 116/130 |
| Second draw | 37/42 | 4/88 | 117/130 |
| Shorter letter | 39/42 | 4/88 | 118/130 |
| Task-linked facts | 39/42 | 4/88 | 118/130 |
| Retrospective maximum completeness, first on ties | 38/42 | 3/88 | 120/130 |

Compared with first draw, the fact rule gains one completeness point in each of three letters, loses one in another and ties in 22. Two profiles improve, one declines and five tie. Misuse exceeds the fixed protection criterion. The two-draw ceiling is four additional completeness points over first draw in this pool. It is not an executable method. The proxy detects words belonging to historical facts; it cannot tell whether the letter correctly relates those facts to the present case. The ratings do not independently verify factual accuracy.

This subset was determined by a previous writing-brief contract failure, not a representative sample. Costs at deployment are two generations and a local comparison versus one baseline generation. All new selection and scoring totals were computed offline using archived final answers and original Qwen adaptation scores. Previous baseline totals were known. The rule was fixed in original research commit cbeefb4aee. [Protocol](PROTOCOL.md) · [Result counts](RESULTS.json) · [Exact-request verification](../b2_letter_delivery_frontier_v1/fallback_repeat.py)
