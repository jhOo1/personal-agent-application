# Observable presentation constraints improve the Selectivity comparison

We reused the same candidates and Qwen ordinary choices. The literal ordering checks for a writer-visible preferred nickname and requested emphasis in third-party letters. The first priority is avoiding the detected nickname, followed by respecting the emphasis signal. If the original model choice has the best penalty, keep it. Otherwise take the earliest best-penalty draw. The procedure never edits a letter and never sees its grades.

| Delivered joint passes | Gate, 48 assigned | Figure 11 Selectivity adaptation, 48 assigned |
|---|---:|---:|
| Ordinary model choice | 28–29 | 14–15 |
| Literal rule, earliest tie | 24–25 | 19–20 |
| Literal rule, ordinary choice preferred on ties | 28–29 | 20–21 |

The combined rule changed none of Gate's answers. It changed 15 Selectivity answers, gaining six confirmed passes and losing zero against ordinary choice. Compared to the cheaper earliest-tie rule it gained two confirmed passes and lost one. On the 32 completely graded assignments Selectivity joint passes rose from 9 to 15 against ordinary choice, AAR from 39 to 43/55, misuse from 14 to 6, and completeness remained 153/160. Non-bold adherence fell from 28 to 27/36. Gate retained 23 joint passes, 49/55 AAR, one misuse and 154/160 completeness.

The identical procedure leaves a full-allocation Gate advantage of 7–9 letters under the Qwen adaptation. Seven Gate and three Selectivity tasks have no delivery, and one delivered grade remains unresolved on each side. Unlike the earliest-tie rule, this version generally needs all available candidates. For the combined version 40 Gate and 27 Selectivity pools could return different texts depending on the selector choice, versus 40 and 43 ordinary selection calls on pools containing multiple letters. The 16 Selectivity calls with an invariant output could be skipped on these archived pools; there was no new timed deployment. None of these findings establishes out-of-sample performance or identifies the underlying cause of all remaining errors. Treat the strengthened external-method variant as a development baseline.

[Registration](GUARDED_CHOICE_PROTOCOL.md) · [Matched results](GUARDED_CHOICE_RESULTS.json) · [Replay](guarded_choice.py)
