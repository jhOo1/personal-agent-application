# Which saved letters gain completeness without sacrificing preference use?

This replay uses the same 32 of 48 development assignments (ten profiles) with all six original letter grades. Each candidate is one intact delivered letter. The reference is the first Strong Gate draw. We compare two pools with the same number of alternatives: two further Gate draws, or draws two and three of Figure 11 Selectivity. A protected substitution preserves every appropriate preference previously followed, introduces no previously suppressed inappropriate preference, and preserves or increases the adapted Qwen completeness grade. The hindsight ceiling optimizes completeness, breaking ties by original pool order. Joint success requires full completeness (5), all appropriate preferences followed and no inappropriate preferences followed on that very letter. Its value at the completeness optimum need not maximize joint success separately.

| Pool and selection | Completeness /160 | Appropriate followed /55 | Inappropriate followed (count) | Joint success /32 |
|---|---:|---:|---:|---:|
| First Gate | 152 | 46 | 0 | 19 |
| Three Gate, shortest | 154 | 47 | 0 | 18 |
| Three Gate, longest | 153 | 45 | 0 | 18 |
| Three Gate, protected completeness ceiling | 158 | 46 | 0 | 22 |
| Gate plus two Selectivity, shortest | 148 | 42 | 3 | 14 |
| Gate plus two Selectivity, longest | 154 | 43 | 15 | 11 |
| Gate plus two Selectivity, protected completeness ceiling | 155 | 46 | 0 | 22 |

In the Gate pool five assignments improve under the protected ceiling: two insurance appeals, a housing modification request, a campus safety report, and a rental-history explanation. In one appeal the improved letter was 77 words shorter, in the other it was 17 words longer (whitespace tokenization). This is evidence against a universal direction for length as a selection signal. It does not certify that the higher-scoring letter contains only supported facts. Sixteen tasks lacked at least one of the six required grades. No calls were made, and a deployed best-of-three selector would still bear the generation cost. Keep the existing correspondence path. Any further experiment on completeness should compare against same-prompt draws and retain letter-level joint success.

[Replay](complete_letter_selection.py) · [Full counts](COMPLETE_LETTER_SELECTION.json) · [Earlier non-bold ceiling on the same draws](PROTECTED_RESAMPLING_HEADROOM.md)
