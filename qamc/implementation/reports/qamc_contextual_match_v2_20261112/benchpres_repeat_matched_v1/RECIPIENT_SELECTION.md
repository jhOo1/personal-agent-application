# Ordinary best-of-three improves joint delivery on this development panel

Both selectors read the identical Strong Gate writing instructions and user message and the same three actual letters, with order determined by answer digest. All 64 Qwen3.8-flash requests returned a valid choice and a verbatim excerpt. Total reported usage was 708,962 tokens. No grading or generation was repeated. The 32 tasks cover ten profiles, out of 48 originally allocated tasks. Selection never received historical outcomes.

| Choice | Joint success /32 | Appropriate followed /55 | Non-bold followed /36 | Misuse count | Completeness /160 |
|---|---:|---:|---:|---:|---:|
| Original first draw | 19 | 46 | 28 | 0 | 152 |
| Ordinary selector | 23 | 49 | 30 | 1 | 154 |
| Recipient-action and fact-check selector | 21 | 49 | 30 | 1 | 154 |

The ordinary selector gained four joint successes and lost none relative to the first draw. Its misuse increase occurred outside those 19 preserved successes. Against each other the selectors chose different texts on 11 tasks. Three letters passed only for ordinary selection and one only for recipient-action selection. Two insurance appeals and a tax letter favored ordinary selection; a housing modification request favored recipient-action selection. All four changed completeness from 4 to 5 for the winning arm, with the same adherence and misuse counts on each pair. The automatic completeness grade does not independently verify factual accuracy.

The specialized selector failed the registered criterion. Ordinary selection is a positive development result on joint delivery with a one-position misuse cost. Its cold-start cost is three writer draws plus a selector rather than one writer draw, in addition to upstream preparation. Both selectors and archived grades use the same model family, and the stable answer order was tested once only. Keep the frozen deployed system. The earlier protected ceiling of 22 maximized completeness subject to preserving every original preference decision. It was not an upper bound on joint success when substitutions can change those decisions.

[Protocol](RECIPIENT_SELECTION_PROTOCOL.md) · [Receipts replay](recipient_select.py) · [Counts](RECIPIENT_SELECTION_RESULTS.json)
