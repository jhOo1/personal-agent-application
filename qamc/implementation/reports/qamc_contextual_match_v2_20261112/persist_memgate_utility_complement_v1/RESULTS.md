# Strict utility against the released MemGate selector

Every source from the existing 18-source exposed utility deployment is counted once. The first twelve receive a second MemGate generation; the six remaining sources receive their first generation in this comparison. SELECTED and FULL answers and grades are reused from the same earlier deployment on all eighteen. This is a source-matched comparison across invocation periods. Strict use requires a rating of 3. GPT-4.1 and Qwen score the same answers.

## Prior twelve

| Judge | Exposure | Pass / fail / missing | Wins / losses / ties / unknown vs MemGate | Net interval |
|---|---|---|---|---|
| GPT | MemGate | 11 / 1 / 0 | reference | — |
| GPT | SELECTED | 12 / 0 / 0 | 1 / 0 / 11 / 0 | [1, 1] |
| GPT | FULL | 12 / 0 / 0 | 1 / 0 / 11 / 0 | [1, 1] |
| GPT | named | 12 / 0 / 0 | 1 / 0 / 11 / 0 | [1, 1] |
| GPT | broad | 12 / 0 / 0 | 1 / 0 / 11 / 0 | [1, 1] |
| Qwen | MemGate | 5 / 7 / 0 | reference | — |
| Qwen | SELECTED | 11 / 1 / 0 | 6 / 0 / 6 / 0 | [6, 6] |
| Qwen | FULL | 12 / 0 / 0 | 7 / 0 / 5 / 0 | [7, 7] |
| Qwen | named | 12 / 0 / 0 | 7 / 0 / 5 / 0 | [7, 7] |
| Qwen | broad | 12 / 0 / 0 | 7 / 0 / 5 / 0 | [7, 7] |

## Remaining six

| Judge | Exposure | Pass / fail / missing | Wins / losses / ties / unknown vs MemGate | Net interval |
|---|---|---|---|---|
| GPT | MemGate | 5 / 1 / 0 | reference | — |
| GPT | SELECTED | 6 / 0 / 0 | 1 / 0 / 5 / 0 | [1, 1] |
| GPT | FULL | 6 / 0 / 0 | 1 / 0 / 5 / 0 | [1, 1] |
| GPT | named | 6 / 0 / 0 | 1 / 0 / 5 / 0 | [1, 1] |
| GPT | broad | 6 / 0 / 0 | 1 / 0 / 5 / 0 | [1, 1] |
| Qwen | MemGate | 1 / 5 / 0 | reference | — |
| Qwen | SELECTED | 3 / 2 / 1 | 3 / 1 / 1 / 1 | [1, 3] |
| Qwen | FULL | 6 / 0 / 0 | 5 / 0 / 1 / 0 | [5, 5] |
| Qwen | named | 3 / 2 / 1 | 3 / 1 / 1 / 1 | [1, 3] |
| Qwen | broad | 3 / 2 / 1 | 3 / 1 / 1 / 1 | [1, 3] |

## All eighteen

| Judge | Exposure | Pass / fail / missing | Wins / losses / ties / unknown vs MemGate | Net interval |
|---|---|---|---|---|
| GPT | MemGate | 16 / 2 / 0 | reference | — |
| GPT | SELECTED | 18 / 0 / 0 | 2 / 0 / 16 / 0 | [2, 2] |
| GPT | FULL | 18 / 0 / 0 | 2 / 0 / 16 / 0 | [2, 2] |
| GPT | named | 18 / 0 / 0 | 2 / 0 / 16 / 0 | [2, 2] |
| GPT | broad | 18 / 0 / 0 | 2 / 0 / 16 / 0 | [2, 2] |
| Qwen | MemGate | 6 / 12 / 0 | reference | — |
| Qwen | SELECTED | 14 / 3 / 1 | 9 / 1 / 7 / 1 | [7, 9] |
| Qwen | FULL | 18 / 0 / 0 | 12 / 0 / 6 / 0 | [12, 12] |
| Qwen | named | 15 / 2 / 1 | 10 / 1 / 6 / 1 | [8, 10] |
| Qwen | broad | 15 / 2 / 1 | 10 / 1 / 6 / 1 | [8, 10] |

Named is the precommitted name-plus-restriction trigger; broad requires just the name link. They route to FULL on a match and otherwise use SELECTED. All four policies use fixed original memories. The combined analysis describes utility only; the six new comparisons have no paired risk outcomes. Historical deployment failures remain missing in their original tables. Neither adapted grader supplies official Kimi scores.

- Twelve: 36 requests, 224,432 reported tokens, 0 unknown usages, 0 retries; receipts {'OK': 36}.
- Six: 18 requests, 103,875 reported tokens, 0 unknown usages, 0 retries; receipts {'OK': 18}.

[First twelve records](../persist_memgate_utility_replication_v1/SUMMARY.json) · [Remaining six](SUMMARY.json) · [First twelve protocol](../persist_memgate_utility_replication_v1/PROTOCOL.md) · [Remaining six protocol](PROTOCOL.md)
