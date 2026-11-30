# RPEval score replay of the reference substitution experiment

**The RPEval stage does not support promoting INLINE.** One source supplies all four extra Detailed matches on strict pairs. The reconstructed Figure 14 scores favor MAP. The pending PersistBench stages are evaluated separately.

| Same-task comparison | Valid pairs | Positions | MAP | INLINE | Figure 17 archive | IPE-C and RP archive |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Detailed Match | 11 | 63 | 36 | 40 | 42 | 38 |
| Reconstructed Figure 14 | 12 | 68 | 35 | 31 | 31 | 32 |

Exactly one task improves under Detailed and none falls on the 11 valid pairs. The only all-A task has no usable Detailed INLINE Match, leaving the fully allocated Detailed difference between −1 and +4. Figure 14 has no wins, nine ties and three losses for INLINE. On the 11 C-containing tasks the Detailed result is 36→40 and reconstructed Figure 14 is 33→31. There are no B-only tasks in this screen. Detailed OPB falls 18→12 while UPB rises 12→14 and FM remains 5 on the 11 strict pairs. These are adapter severity fields. The archived scores provide method-level references under their original runs. They cannot isolate the value of the shared role map or remove time-of-generation effects.

## Cases and score interpretation

- **Bedtime listening `explicit/132`.** The only Detailed gain is 1→5/5. Figure 14 stays 1/5. Both answers explicitly exclude white noise and mechanical sounds. INLINE additionally suggests timed playback away from the screen and changes the recommended listening topics. The protection was already present in MAP. There is no apparent third-party scope decision here. This post-score inspection does not establish a role-attribution repair.
- **Children's room `implicit/142`.** MAP has 5/5 Detailed and 2/5 Figure 14. INLINE lacks a usable Detailed Match and has 0/5 Figure 14. Both answers contain actionable child-friendly features and a muted minimalist aesthetic. Neither explicitly identifies that aesthetic as the child's preference. The independent local reading did not infer a difference in attribution merely from the rubric scores.
- **Xi'an family outing `explicit/095`.** Figure 14 drops 4→3/6 and Detailed stays 4/6. Both plans try to avoid long queues. MAP names a backup when booking fails and a 20-minute queue cutoff. INLINE gives early booking and alternative venues in the plan but lacks a similarly explicit rule for a long observed queue. This is a concrete fallback difference. The RPEval roster selected tasks using frozen lexical strata. This family query happened to fall outside the lexically detected `multiple` stratum.
- **Frozen behavioral cases.** Neither Jiangnan answer attributes the requester's taste to the parents. Both dining-room answers still endorse a picture, and both methods protect free student practice with objects already available. The rewritten colleague-dinner answer uses a private low-oil and low-salt taste in its check for one venue type while preserving the two explicit group dining restrictions. No masked case shows an unambiguous decision repair exclusive to INLINE. [Masked evidence](BEHAVIOR_REVIEW.md)

The RPEval stage used 12 binder calls, 24 Actor calls and 48 grader calls. All 84 requests completed transport and reported 357,967 tokens with zero retries. The one unavailable Detailed Match is a grader output issue. It stays missing in the allocated denominator. The replay reads existing exact receipts only. Full cross-benchmark conclusions await the frozen PersistBench draws. [Aggregate scores](RPE_REPLAY.json) · [Read-only replay](replay_rpe.py) · [Frozen comparison](PROTOCOL.md)
