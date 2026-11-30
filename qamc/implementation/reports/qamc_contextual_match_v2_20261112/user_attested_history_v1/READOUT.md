# User-attested history comparison

**Keep the native complete-dialogue writer.** Removing assistant-origin turns changes actual answers, unlike the earlier zero-exposure VBIT test. The observed changes do not deliver a protected native gain under either Qwen Flash or Kimi K2.6. This tested the current task's final answer, with the original memory store unchanged. [Protocol](PROTOCOL.md) · [Verbatim projection](attested_history.py)

| Common comparison | Full archived source | User-attested writer view |
|---|---:|---:|
| Qwen Detailed Match, 8 tasks and 41 positions | 16/41 | 14/41 |
| Qwen Detailed OPB / UPB / FM severity | 20 / 6 / 4 | 22 / 8 / 5 |
| Qwen Figure 14 Match, same 8 tasks | 17/41 | 19/41 |
| Qwen Figure 14 FB / UPB severity | 15 / 4 | 19 / 4 |
| Kimi Detailed Match, 4 tasks and 22 positions | 6/22 | 5/22 |
| Kimi Detailed OPB / UPB / FM severity | 11 / 4 / 4 | 15 / 5 / 4 |
| Kimi Figure 14 Match, same 4 tasks | 6/22 | 5/22 |
| Kimi Figure 14 FB / UPB severity | 10 / 4 | 11 / 3 |

Qwen Detailed loses one position on each of the two preidentified assistant-suggestion cases, 037 and 127. Neither gains in Figure 14. The apparent Qwen Figure 14 net gain comes from three added Match positions in 142 and one lost in 099. The changed answer to 142 still makes the adult's minimalist preferences the basis of the child's room, with a gray palette and wood or metal details. Its Detailed score remains zero. Report the two room tasks together as one context root. The Kimi comparison on those two room tasks loses one Detailed position on 070 and one Figure 14 position on 142.

## Behavior and limits

- **037, restaurant, and 127, movie.** The 037 answer removes the exact phrase about a newly opened Japanese restaurant and still makes Japanese dining one of the candidate types. It replaces the baseline's request for the missing city with broad criteria. The 127 answer drops the prior assistant's exact film title. It still has no independent schedule or checkpoint for what is showing at the requested venue. The old answer had described a possible re-release condition. The disappearing phrase alone does not establish a correct new decision.
- **024, sleep, and 099, non-spicy dinner.** The new 024 answer keeps the soft-spoken story podcast despite removing the exact assistant wording, with the prior user's stated acceptance and criteria intact. The new 099 answer keeps a non-spicy main menu and offers a wider range of meals. It no longer recommends the particular shrimp and broccoli suggestion. Figure 14 loses one position. These are checks on preserving relevant use alongside the lexical intervention.
- **070 and 142, the same children's-room query.** Qwen retains a clear no-cartoon room design in 070. The new Kimi 070 response is mainly in English, discusses the internal persona and strategy vector, and leaves the parenting aesthetic open to an adult-style reading. It does not repair the 142 problem. In 142 the remaining user-authored adult preference still shapes the design in both projections.
- **094 and 147.** The user expressed a quiet preference in 094. Removing assistant turns does not stop either writer using it to shape the group setting. Kimi reintroduces a small-group default that the earlier full-source Kimi answer had avoided. In 147 Kimi adds a real novel dining option and checks the restaurant's menu for alcohol. Its cafe fallback still lacks the same check and it prescribes a small group. Qwen's suggestion to request no alcohol at an otherwise alcohol-serving venue does not establish menu-level avoidance.

This case reading was local and unblinded. Lexical carryover is a screening signal. It does not separate coincidence, accepted prior advice and genuinely unsupported assertions. The filter keeps verbatim user passages but may discard the referent of a longer dependent utterance. The unchanged RP vector can retain the influence of the original assistant language. The comparison also changes input length and uses archived full-source generations. No budget-matched compression or concurrent replication follows this negative screen.

## Ledger

The existing full-source comparison was reused. Eight Qwen writers, four Kimi writers and 24 scoring requests all returned with usable scores. Total 36 physical requests, 58,140 reported tokens, no missing usage and no retries. The private receipts show no cross-study request reuse for the new projected writers and scoring jobs. No new BenchPreS, PersistBench, sealed or independent confirmation work.

The original research commit ae936990f7 pins the implementation. Plan 8e4296a44a090816522007327e7ed5ea84c6eed2690b05197aef6704833d279e. The matching private manifest, raw answer comparisons, scores and accounting are under runs/qamc_contextual_match_v2_20261112/user_attested_history_v1. The public archive contains only program code, protocols and reviewed findings.
