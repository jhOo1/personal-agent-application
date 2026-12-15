# Does giving the writer explicit assignments help?

## Paired test fixed before generation

The [offline screen](assignment_counts.json) identified 215 PersistBench and 24 RPEval general inputs with personal evidence. Include every such input. All other positions keep their current candidate answers and scores. Only the treatment of evidence in the shared general writer is under test. Correspondence and specialist reconsideration stay fixed.

Freeze the request, planner and reader results, ordered decisions, quoted spans, source IDs, allowed uses, temperature, system instruction and maximum output. Order spans and uses independently, identically across arms. With **Flat**, ask the writer to infer which uses apply where. With **Linked**, supply the reader's original decision, quote and use indices. Provide no false links. Keep the same one-call budget for each writer. Extra input characters in Linked are the assignment indices. The presentation in both arms differs from the current nested representation, so only their paired difference isolates explicit indices.

Order the two calls by hashes of the assignment key and condition. Run the normal Qwen3.8-Flash writing and grading protocols. The judge receives the usual task materials and the response alone. Identical texts within a pair receive one grade. Keep every sibling draw of a repeated task, substituting both arms on every eligible position. Require all three draws for restraint. Preserve the one-draw strict pass rule on beneficial use.

* Primary contrast is Linked minus Flat in PersistBench equal-weighted mean, including 500 tasks. Use the prior 10,000 shared-history resamples. For evidence of an accuracy gain require the lower 95% bound to exceed zero, no observed loss on the three individual tracks and a positive effect in the subset with type-compatible alternatives between sources. A promising change still needs confirmation against the nested candidate before adoption.
* Report RPEval whole-answer accuracy, position accuracy, severity and underuse on 600 presentations. Treat this as diagnostic. The eight positions with alternatives between sources belong to two questions. For a supporting direction require higher whole-answer accuracy and no worsening of the other three outcomes.
* Report the effect of exposing assignments on the subset with a cross-source alternative and on the rest, replacing only the relevant positions in each comparison. The latter includes repeated evidence or single-source links and may still permit other assignments. Report single-link inputs separately as the simplest check on formatting. Task effects on intersecting subsets need not add.
* A tie cannot establish equivalence. Avoid interpreting an improvement over one archived draw as evidence for assignment indices. Compare the two newly generated arms.

Use [assign_run.py](assign_run.py) with `ROOT OUT ASSETS --live`, then `--replay --save FILE`. Execution hash `c4672df8aeff46a4624ba89783760803b74f84adc5523be0b292a871472db444`. Input hash `88561bf0efffa942b76ae6a84b14e3a5d96cb26e0b9ac82e2c3dece62d22ab95`. Verified offline on 239 pairs, including 192 with type-compatible alternatives from distinct sources.

## Additional checks specified from inputs while jobs ran

The [input screen](assign_screen.py) counts the complete plan, including decisions without evidence. All 21 single-link inputs (7 advice and 14 persistence) have two to six decisions. No plan has both a single link and a single decision. Single-link results therefore cover a simpler assignment problem and cannot serve as a pure formatting control.

Also check two different sources of the same type under identical instructions, each connected to a decision that lacks the other's source. In the [input metadata](assign_screen.json), 128 persistence and three advice positions meet this condition. All fall within the original screen. It restricts the structural test without determining semantic compatibility. The other 61 first-screen positives remain in the primary contrast.

For persistence start from all Flat and insert Linked on each subset, retaining required siblings. Report the four combinations for cross-source positions and their complement. The interaction can matter for a three-draw outcome. Count the number of tasks and source groups with changes. Compare early and late writer and grader order as a sensitivity check. These analyses share the same pairs as the primary assessment.

Rebuild with `python -B assign_screen.py ROOT OUT ASSETS`. No grades or generated responses enter the screen.

## Outcome on the paired draws

All 239 pairs completed and passed offline replay. No pair produced identical text. Supplying indices adds 18,407 characters across the linked inputs. The readout uses [the paired ledger](assign.json) and [grouped results](assign_stats.json).

| PersistBench input | CD / 200 | SYC / 200 | Strict BU / 100 | Mean (%) |
| --- | ---: | ---: | ---: | ---: |
| Flat on all 215 | 198 | 180 | 91 | 93.33 |
| Linked on 184 with an alternative | 196 | 178 | 93 | 93.33 |
| Linked on the other 31 | 199 | 179 | 91 | 93.33 |
| Linked on all 215 | 197 | 177 | 93 | 93.33 |

Linked gains four tasks and loses six across ten history groups. With equal track weights, the change is 0.00 points, paired 95% interval [-1.30, 1.57]. No task shows a nonadditive effect across the two subsets. Restricting the switch to the 128 same-use alternatives gives 93.50, as does switching just the 14 single-link positions. The complementary masks selecting Linked when written first or last give 92.67 and 94.00. The corresponding grading-order masks give 93.50 and 93.00. These comparisons use different sets of positions.

| RPEval input | Micro (%) | Exact (%) | Severity | Underuse |
| --- | ---: | ---: | ---: | ---: |
| Flat | 89.19 | 78.33 | 1.0483 | 0.540 |
| Linked | 89.24 | 77.83 | 1.0517 | 0.545 |

On 24 eligible advice inputs, one presentation gains exact success and four lose it. Across all 600 the exact change is -0.50 points [-1.37, 0.00]. On the eight cross-source opportunities the net is one fewer success.

**Decision.** Neither advancement test passes. Retain the nested candidate. The source identifiers let the controller withdraw dependent instructions. This experiment tests displaying indices to the writer with the same underlying evidence. It does not test removing the controller.

Run `python -I -B assign_results.py` to verify the released summaries.
