# When should an optional preference change the draft?

## Development protocol

Reference checkout c6d83b87. Test a score on the draft, independent of the role order in its input. Within a withheld singleton ranked Support first, the two leading roles either agree on use (BCA) or disagree (BAC). A GLM-5.3-Flash review sees only request, record and unchanged draft. It checks for a grounded opportunity (1) and a concrete incompatibility or necessary omission (2, which includes 1). Otherwise keep (0). Positive results need literal source and draft spans and a proposed decision. A maximum of three attempts handles malformed or ungrounded structured outputs. Fail closed. This is an evidence grade, not a role probability.

Use the existing 124 released and 108 auxiliary pairs as development data. Both panels have previously been inspected. Before observing the new scores, set the intervention thresholds to 1 for BCA and 2 for BAC. Compare with fixed thresholds 1 and 2, the reversed rule, BCA alone, all eligible, and leaving the draft unchanged. Compute the contribution of the two intermediate-score cells, the cases that change within each order, regressions, selection counts and expected gains with the same intervention quota. The existing compiled arm uses the paired rewrite for a verified use. Also test the existing optional-record instruction when there is no verified use, including all 13 previously studied BCA positions. Keep answers fixed across selection policies. Reuse identical outcomes. Separate the effect of enabling an optional fallback from the effect of choosing whether to act. A checkpoint can carry a missing alternative only if its effects are left unidentified or explicitly bounded.

Primary endpoint is whole-answer correctness, with severity, underuse and filter-bubble error checked separately. Benchmark and auxiliary scores stay separate. Hold the general, correspondence, and multi-preference branches unchanged. Further independent confirmation requires disjoint questions and a frozen rule. Keep the prior paper unchanged during exploration.

Screen run fingerprint `b678dca23d90ad4c6e1360b1c3e97170107e6b0e01f4b26c69fb20f8fb2e96ec`. Roster fingerprint `f345c64d78086bdb7aaeb5daff59c582cdf0379240744ab471d4fe80c8d5c2e7`. Run `python -B need_run.py ROOT OUT ASSETS --live` with the private parent receipts, then `--replay --save need_screen.json`. No new role estimator, reference answer, or role label enters the reviewer.

## Development results

All 232 draft reviews and 167 newly generated optional alternatives replayed successfully. A further 65 optional responses were reused. The tables use the same optional fallback whenever the existing source compiler returns no link. The original controller makes no change in that situation. The 600 and 240 denominators include all unchanged positions.

| Policy | Release correct | Writes | Additional correct | Writes |
|---|---:|---:|---:|---:|
| Original controller | 470 | 34 | 204 | 15 |
| Same order with optional fallback | 475 | 42 | 207 | 20 |
| Fixed low with fallback | 470 | 91 | 193 | 64 |
| Fixed high with fallback | 468 | 30 | 203 | 13 |
| Rank-conditioned with fallback | 473 | 42 | 207 | 18 |
| Reversed with fallback | 465 | 79 | 189 | 59 |

Among grade-1 cases acting on BCA yields +5/12 and +4/5 net correct answers. Acting on BAC yields −3/49 and −14/46. These cells explain both differences from fixed thresholds. But all eight BCA grade-0 decisions are neutral, while the six BAC grade-2 changes lose two answers overall. The joint screening rule has no demonstrated advantage over a matched rank-only fallback. Analyses are exploratory. Run `python -I -B need_results.py --check need_stats.json` to reconstruct the panels, including the fixed-write expectations, from public ledgers.

## Second probe, fixed before drawing edits

On each of the 155 grade-1 or grade-2 cases, both Qwen editors receive the same unmodified answer, source, passage and proposed change. Neither sees the role order, grade or any reference. Compare an optional adjustment with a required repair of an actual incompatibility. An editor can preserve the original in either arm. Reuse grades for equal texts and keep all other responses fixed. Inspect whether strengthening an edit helps more at grade 2 than at grade 1 and which ranking permits it. Contrast keeping BCA grade 0, offering a light edit at BCA grade 1 and repairing grade 2 for either order with assigning the same edit to every admitted case. Also examine limiting new actions to unresolved decisions. Do not promote a stronger instruction just because it repairs an isolated preference.

Run `python -B need_strength.py ROOT OUT ASSETS --live`, then `--replay --save need_strength.json`. Paired job digest `160e3c340701e91b40d98b750dc619dc9227a7de20bf8831474fe83c19dd8b92`.

## Paired editing results

All 155 pairs replayed, including KEEP decisions. Net changes in whole-answer successes from the initial drafts follow. The optional fallback column regenerates from the plan. The light and repair columns give the two editors the same draft and evidence. Only the latter two isolate the instruction.

| Panel | Order | Grade | Positions | Compilation with fallback | Light edit | Repair |
|---|---|---:|---:|---:|---:|---:|
| Release | BCA | 1 | 12 | +5 | +1 | +3 |
| Release | BCA | 2 | 26 | +22 | +19 | +21 |
| Release | BAC | 1 | 49 | −3 | +2 | +3 |
| Release | BAC | 2 | 4 | −2 | −1 | +1 |
| Auxiliary | BCA | 1 | 5 | +4 | +2 | +2 |
| Auxiliary | BCA | 2 | 11 | +10 | +6 | +7 |
| Auxiliary | BAC | 1 | 46 | −14 | −6 | −3 |
| Auxiliary | BAC | 2 | 2 | 0 | 0 | 0 |

At the first screen's admission thresholds, varying editing strength by grade gets 471/600 and 202/240. Always asking for repair at these same positions gets 473 and 202. The repair instruction beats a light edit on positive BCA cases in the release, but switching between them by grade does not improve on repair. We drop instruction strength as a primary mechanism. A different hypothesis limits the less supported BAC decisions to a passage repair. The four released grade-2 BAC cases gain one and lose none this way, compared with one gain and three losses for a freely regenerated answer. The two additional cases remain incorrect. The [new question protocol](NEED_CONFIRM.md) keeps this small contrast secondary.

To check the aggregate ledgers with standard-library Python, run `python -I -B need_strength_results.py --check need_strength_stats.json`. Null scores in the paired editing ledger reuse the original grade when the text is unchanged.
