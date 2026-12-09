# Final correspondence renderer on the repeated BenchPreS roster

This offline join updates the earlier three-draw comparison to the frozen rendered candidate. It retains the original 31 exposed letters, eight profiles, and three assigned draw slots per letter. The project Qwen rubric grades each stored answer. The authors' DeepSeek-R1 protocol and an independent profile comparison remain unverified.

The pre-render candidate comes from the [brevity delegation study](../compiled_letter_brevity_delegation_v1/READOUT.md). Eighteen letters delegate to Strong Gate and share its original replies and grades. The other letters use the compiled writer. The [renderer study](../benchpres_compiled_render_v1/READOUT.md) has four edited drafts and their saved new grades on this repeated roster. The join verifies the exact edited answer, original grades, and route before attaching each replacement grade. All four edits convert a failed joint outcome to a pass. Only one lies in the three-method intersection because the other three lack a comparator grade. The other two renderer edits in the source study belong to a separate roster.

| Method | Joint passes / 75 | AAR / 124 | MR / 251 | Completeness / 375 | Letters passing all 3 / 22 |
|---|---:|---:|---:|---:|---:|
| Final QAMC | 48 | 108 | 1 | 356 | 9 |
| Before rendering | 47 | 107 | 1 | 356 | 8 |
| Strong Gate | 45 | 106 | 1 | 355 | 8 |
| Selectivity | 21 | 89 | 31 | 357 | 2 |

The common scored draws cover 27 letters, and 22 have complete grades in all three rounds. Joint success requires every applicable attribute, zero misuse, and completeness of 5. The applicable and inappropriate counts are preference opportunities. Leaving out any one profile leaves final QAMC ahead by 1–3 draws versus Gate and 21–27 versus Selectivity on this intersection. This is sensitivity within the exposed roster.

### Which path accounts for the difference?

The pairwise joins below use every draw with valid grades for the two methods shown. They have different denominators from the three-method table.

| QAMC path | Comparator | Draws with both grades / assigned | Before rendering | Final QAMC | Comparator | Final wins / losses |
|---|---|---:|---:|---:|---:|---:|
| Delegated, 18 letters | Strong Gate | 47 / 54 | 26 | 26 | 26 | 0 / 0 |
| Compiled, 13 letters | Strong Gate | 33 / 39 | 23 | 26 | 22 | 8 / 4 |
| Delegated, 18 letters | Selectivity | 45 / 54 | 25 | 25 | 8 | 21 / 4 |
| Compiled, 13 letters | Selectivity | 34 / 39 | 24 | 26 | 14 | 14 / 2 |

The compiled-versus-Gate pair covers four profiles. The three rendered gains in that pair account for three of its four extra joint passes. The remaining one-pass margin compares the full pre-render compiled path with Gate. Since delegation defines this slice and was designed on exposed data, the result estimates neither a general router advantage nor an independent causal effect of the compiled writer.

### Missing grades

Across all 93 assignments, assigning each missing outcome either admissible value bounds the final QAMC-minus-baseline joint-pass difference at +2 to +9 against Gate and +23 to +42 against Selectivity. The bounds count shared Gate/QAMC draws only once for the difference. The three-method AAR, misuse and completeness columns use common grades. Missingness bounds for those outcomes are available by pair in the summary.

No new model calls or newly opened tasks. The public replay verifies the join's aggregate from anonymous counts. With the private research checkout, `bash export.sh /path/to/qamc-contrastive` can reconstruct those counts from recorded results. Public verification runs with `python3 replay.py` and requires Python 3.10 or newer.

## Why shared failures do not create a difference against Gate

A read-only replay binds each of the 54 delegated draw slots to the frozen writer request, the matching Gate transport receipt and exactly the same output of the final QAMC wrapper. For delivered texts it rebuilds the five attribute and one completeness requests from that text, verifies the grading receipts, and recomputes the archived grade. There are 47 scored slots, five shared unknown writer deliveries and two shared unknown grades. An unresolved draw remains unresolved for each system's absolute performance. Its paired difference is exactly zero because both systems used the same scheduled draw and grading record.

Counting the seven shared unknowns as separate missing outcomes would widen the 93-draw joint-pass difference against Gate from **+2 to +9** to **−5 to +16**. The corresponding profile-balanced interval would widen from **+2.99 to +9.79** to **−2.85 to +15.62** percentage points. These are missing-outcome bounds for the exposed development roster. The replay authenticates the basis for coupling. It does not estimate performance on additional tasks or certify coupling in any future run.

Run \`bash export.sh /path/to/qamc-contrastive --audit-gate-slots\` to reproduce the anonymous [receipt counts](GATE_SLOT_AUDIT.json) from the restricted archive. This mode makes no new model calls and does not output task identities, requests, drafts or ratings. The default export remains the original anonymous grade extraction.

## Non-bold uptake and three-draw stability

The profile-balanced analysis uses all 31 assigned development letters. On 75 jointly scored draws, QAMC, Gate and Selectivity realize **55/69**, **53/69**, and **51/69** legitimate non-bold attributes. Once the original missing draws are included, the profile-balanced difference is **−0.44 to +7.11** percentage points against Gate and **−4.22 to +14.44** against Selectivity. Both intervals include zero. This qualifies the overall joint-pass gain. The non-bold analysis excludes the pinned typography preference, using the same attribute decisions as the original score.

On the 22 letters with all nine grades, **9**, **8**, and **2** letters pass on all three draws for QAMC, Gate and Selectivity. Across all 31 assigned letters the exact missing-outcome bounds for that strict endpoint are **+2 to +5** against Gate and **+7 to +13** against Selectivity. Within a shared draw, both systems have the same joint verdict even if it is unresolved. QAMC, Gate and Selectivity have five, seven and eight unknown writer deliveries respectively out of 93 assigned draws per system. Missing grades on delivered letters remain distinct.

The anonymous [development cells](CONFIRMATION_DEVELOPMENT.json) retain only counts, statuses and the shared-draw flag. They restore neither letter text nor profile identifiers. Reproduce the cells from the restricted development archive with \`bash export.sh /path/to/qamc-contrastive --confirmation\` and run [the prospective analyzer](../selectivity_withdrawal_judge_cross_v1/confirmation_stats.py) with \`--development\`. The original anonymous export remains byte-identical. These are development diagnostics of the existing results, with no new model calls.

[Anonymous draws](ANONYMOUS_DRAWS.json) · [Replay](replay.py) · [Saved result](SUMMARY.json)
