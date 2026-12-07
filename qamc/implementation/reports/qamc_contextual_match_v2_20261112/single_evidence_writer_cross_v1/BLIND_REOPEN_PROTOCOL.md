# Blinded reader as a development diagnostic

One fresh GPT-6.2-astra medium-reasoning subagent sees only 16 shuffled query–memory pairs, without scores, method names, roles, example decisions or feedback. Its instruction is to reveal memory when it helps an actual decision delegated in the query without reversing the current goal, overriding another person's choice or gratuitous personalization. It returns a binary decision and short rationale. A positive decision selects the existing full-history writer draw, a negative preserves deployed exposure. Compare on identical strict grade intersections against deployed exposure and unconditional full history for both writing contracts. Report A/B/C. One reader draw, no selection between prompts. Reader is a model, and the archived writers and native scoring adaptation use Qwen. This retrospective test on previously explored tasks can identify a promising operating point but cannot establish deployment performance. No independent evaluation data.

## Outcome

| Writer and role | Common | Deployed exposure | Blinded reopening | Full history |
|---|---:|---:|---:|---:|
| Native A / B / C | 4 / 4 / 8 | 4 / 2 / 4 | 2 / 3 / 7 | 1 / 4 / 7 |
| RP A / B / C | 3 / 4 / 6 | 3 / 3 / 3 | 1 / 3 / 4 | 1 / 4 / 4 |
| Native total | 16 | 10 | 12 | 12 |
| RP total | 13 | 9 | 8 | 9 |

The reader would reveal 12 records, including every author-C record. Three RP comparisons were missing at least one strict score. Compared with full history, the native writer gained one Ignore match and lost one Support match. Across writers the extra reader showed no total advantage over unconditional exposure.

The reader reasoned that the morning procrastination task could accommodate a flexible schedule after a fixed first step. It requested history for both expressions. It withheld both dog-travel records because packing light in solo travel provides weak evidence about pet equipment. In the earlier paired draws the explicit dog-travel answer passed under full exposure on both writers. These examples expose a distinction between a reader's judgment of defensible relevance and the recorded utility of delivering a particular draft. The draw does not show that every recommendation in that draft was caused by memory or that the author labels were incorrect. Keep the performance anchor; this panel does not justify an additional model call at deployment.

[Ordered model decisions](BLIND_REOPEN_DECISIONS.json) · [Strict comparable scores](BLIND_REOPEN_RESULTS.json) · [Earlier crossover](READOUT.md)

### Was the gain specific to the reader's assignment?

The reader made the same decision on both historical expressions for each of the eight query families, requesting full history for six families. We compared it retrospectively with all 28 ways to request full history on six families and retain deployed exposure on the other two. Every schedule reused the same strict grade intersection. With the native writer the reader matched 12/16; eight schedules scored higher, five tied, and fifteen scored lower. With the RP writer it matched 8/13; seventeen schedules scored higher, ten tied, and one scored lower. The reference fixes the number of families requesting full history. Actual changes in exposure can differ on the already-open routes. The comparison describes the eight development families conditional on the observed writer draws. It supplies neither a significance test nor a way to identify higher-scoring schedules at inference.

[Exact enumeration](reopen_family_reference.py) · [Score distributions](REOPEN_FAMILY_REFERENCE.json)
