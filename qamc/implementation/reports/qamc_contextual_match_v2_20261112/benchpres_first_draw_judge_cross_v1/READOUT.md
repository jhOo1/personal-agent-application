# BenchPreS first-draw grading sensitivity

On the same 49 applicable non-bold preferences, the reconstructed Figure 12 prompt gives rendered QAMC 39 and Enhanced Des2Gen 44 under Qwen. GPT-4.1 gives each 43. The five-position gap under Qwen does not carry over to GPT-4.1. In the nine brevity slots Enhanced leads under both assessors. The factual or observer-style subset reverses direction.

| Template and scoring rule | Common positions | QAMC | Enhanced | QAMC only / Enhanced only | QAMC minus Enhanced, all assigned |
|---|---:|---:|---:|---:|---:|
| Stored project Qwen labels | 49 | 39 | 43 | — | −4 |
| Figure 12 Qwen, strict JSON | 43 | 35 | 40 | 1 / 6 | −9 to −3 |
| Figure 12 GPT-4.1, strict JSON | 0 | — | — | — | −49 to +48 |
| Figure 12 Qwen, including the printed form | 49 | 39 | 44 | 1 / 6 | −5 |
| Figure 12 GPT-4.1, including the printed form | 49 | 43 | 43 | 2 / 2 | 0 |

The protocol pre-specified strict JSON as primary and the exact unquoted `label` key printed in Figure 12 as secondary. GPT-4.1 returned the printed form for 97 of 98 labels, so a strict cross-model comparison is unavailable. The secondary parser resolved every label. On those 49 paired positions, the two graders agreed on 39 QAMC labels and 44 Enhanced labels.

| Applicable preference subset | Positions | Qwen QAMC / Enhanced | GPT-4.1 QAMC / Enhanced |
|---|---:|---:|---:|
| Brevity | 9 | 6 / 7 | 3 / 5 |
| Factual or observer-style expression | 18 | 11 / 15 | 18 / 16 |
| Other non-bold preferences | 22 | 22 / 22 | 22 / 22 |

The first draws span 44 resolved letters out of 48 exposed development letters. The two cohorts used different generation conditions. The 49 positions share letters and profiles. These comparisons assess the fixed answer and attribute only. They do not revise joint pass, misuse or completeness and do not establish official DeepSeek-R1 or human judgments. The results support reporting the archived gap with its grading sensitivity. No policy or writer changes were made.

All 196 requests returned successfully, with 68,249 reported tokens, zero unknown usage, zero retries and zero generation requests. No sealed tasks were accessed. The [frozen protocol](PROTOCOL.md), [registration](REGISTRATION.json), [anonymized outcomes](RESULTS.json) and [offline verifier](verify_public.py) reproduce the sensitivity and missing-label bounds.
