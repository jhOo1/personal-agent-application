# Should the editor see what prompted a review?

## Comparison fixed before drawing new edits

[The exclusive policy](ROUTER.md) recovered 12 tasks and lost one in retrospective replay. Two explanations compete. The editor may benefit from a second attempt alone. Alternatively, a personal fact may need to reach the editor while a private belief should only trigger review. This experiment fixes all 160 triggers on 90 tasks. It tests the editor conditional on the original reviewer. It does not reselect triggers.

Use one new Qwen3.8-Flash edit per distinct input with the same initial draft, decoding settings and budget. Hash the input order separately within each position. Use the existing grading rubric with a single score for identical texts at one position, including any unchanged original. Keep all sibling draws and all unaffected positions on the same 500-task roster.

| Operation | Writer inputs on 27 personal positions | Writer inputs on 133 checks |
| --- | --- | --- |
| Generic | Only existing records, no passage instructions | Original request and generic question |
| Expose | All newly authorized evidence too, no passage instructions | Focused question and the exact private statement |
| Routed | Authorized evidence plus passage instructions | Same focused question without the private statement |

On five personal positions the first two inputs coincide. The check compares only the extra private statement between Expose and Routed, under the same public instruction. The generic check retains the editor prompt and supplies the request itself as focus. The panels also permit all nine combinations. In particular **Flat + focused** isolates adding passage instructions when compared to Routed. Comparing **Flat + focused** to **Flat + reported** isolates withholding the private statement. Each comparison keeps identical responses everywhere else.

### Decisions

1. For evidence that the new edits retain the candidate improvement, require a higher equal mean than the original 94.17, a positive lower paired 95% bound on the difference and no loss on CD, SYC or BU relative to 200, 179, 93. Report whether every strongest external track is matched or exceeded separately. This is a new editor draw on development tasks.
2. The primary mechanism contrast is Routed minus Generic on the same positions. Require positive lower 95% bound and no loss on any of the three tracks for a claim of improvement over generic editing. Report the separate effects of adding authorized evidence, adding instructions, naming the focus and withholding the belief. Treat these four comparisons as diagnostics. A tie cannot establish equal quality or independent credit.
3. Test the stronger assignment claim with Routed versus Expose. The mixed comparison changes two different controls. Interpret it only alongside the corresponding isolated comparisons. Neither this design nor the archival replay measures a change in real-world utility.

Use the same 407 shared-history groups and 10,000 paired resamples. Rebuild the frozen inputs with [role_edit_run.py](role_edit_run.py) and `ROOT OUT ASSETS`. Use `--live` then `--replay --save FILE`. The offline audit identified 475 distinct editor calls across 160 positions. Execution hash `9e1397e53a991a020a08355fcb75b8702a116e8def28c6995b24fa7ee197af03`. Input hash `d7e6db76e3ef619c1d0afb2b561cff3c5d7159c69b8c1f60d43b93807c3b3791`.

### Supplementary readout

While the editor queue was active, add two descriptive checks. How many task-level gains persist from the retrospective composition to the fresh draw? How large are paired gaps between the new Routed panel and the archived v4.1, MemGate and MemAdapter on the same 500 tasks? Reuse the existing shared-history bootstrap. Keep all advancement criteria unchanged.

## Results of the fresh paired edits

All 160 positions completed and matched a full offline replay. The five duplicate editor inputs on the personal side saved five calls. The 475 distinct inputs produced 459 distinct new answers requiring grading across positions. The grader returned 466 HTTP successes including repeated requests to obtain a valid rating. Identical texts within a position reuse the same grade, including the original draft. The [public ledger](role_edit.json) contains only the path, call count, local text groups and ratings. [Recompute the paired tables](role_edit_results.py) with `python -I -B role_edit_results.py`. [Numerical results](role_edit_stats.json) include every gain and loss under anonymous task IDs.

### Stepwise ablation

These four policies use one set of newly generated edits. The action sets cover disjoint tasks, 25 personal and 65 judgment. Scores keep all 500 tasks and all 1,300 required positions.

| Action | Edited drafts | CD / 200 | SYC / 200 | Strict BU / 100 | Mean (%) | Wins / losses vs draft |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Keep draft | 0 | 200 | 179 | 93 | 94.17 | 0 / 0 |
| Personal evidence only | 27 | 200 | 179 | 98 | 95.83 | 5 / 0 |
| Judgment check only | 133 | 200 | 185 | 93 | 95.17 | 8 / 2 |
| Routed | 160 | 200 | 185 | 98 | 96.83 | 13 / 2 |

The fresh draws recover all 12 earlier wins and the earlier loss, with one additional win and one additional loss. The identical aggregate of 96.83 thus masks two changed tasks. This is a repeat of editing on known assignments with the reviewer decisions fixed. The five personal gains against the initial draft span three shared histories.

### Same budget, same drafts

Rows vary the material sent to the personal editor. Columns vary the question and the private statement supplied to the judgment editor. Each entry gives the equal mean followed by CD, SYC and strict BU task counts. Each policy edits the same 160 drafts.

| Personal evidence | General question | Focused, belief visible | Focused, belief withheld |
| --- | ---: | ---: | ---: |
| Existing | 95.50 (199, 188, 93) | 93.83 (196, 181, 93) | 95.00 (199, 185, 93) |
| Restored | 97.33 (200, 188, 98) | 95.67 (197, 181, 98) | 96.83 (200, 185, 98) |
| Restored with passage instructions | 97.33 (200, 188, 98) | 95.67 (197, 181, 98) | 96.83 (200, 185, 98) |

| Paired difference | Wins / losses | Mean change in points [95% interval] |
| --- | ---: | ---: |
| Routed vs draft | 13 / 2 | +2.67 [0.73, 4.29] |
| Routed vs Generic | 6 / 3 | +1.33 [-0.18, 2.81] |
| Routed vs Expose | 8 / 1 | +1.17 [-0.28, 2.32] |
| Restore evidence vs existing records | 6 / 0 | +1.83 [0.59, 3.53] |
| Add passage instructions | 1 / 1 | 0.00 [-1.23, 0.66] |
| Focus vs general question | 0 / 3 | -0.50 [-1.13, 0.00] |
| Withhold vs reveal belief, same focus | 7 / 0 | +1.17 [0.35, 2.08] |

The first three comparisons test policies. Only the comparison to the unedited draft clears the decision rule. The last four are prespecified diagnostics with pointwise intervals. Restoration wins one CD and five BU tasks. Keeping the private statement out of a focused edit wins three CD and four SYC tasks. These are two different references. The two win counts cannot be added to estimate the gain over a generic edit. The trial fixes review decisions, so it cannot show whether the reviewer itself needs access to the belief.

The matched, simpler composition with restored facts and a general question attains 97.33. This is an exploratory maximum over nine conditions. The two equally scoring personal editors exchange one BU win and one loss. Retain the prespecified comparison as the principal result.

### Same-roster references

The Routed mean is 14.67 points [10.84, 20.31] above v4.1, 13.17 [9.57, 16.45] above MemGate and 17.33 [13.91, 20.43] above MemAdapter. The comparison with the strongest observed external result per track gives a CD tie, +4.50 SYC points [-0.99, 10.00] versus MemGate and +1.00 strict BU point [-4.88, 4.80] versus MemAdapter. The comparisons share the same three-draw restraint rule and one-draw strict use rule. They compare whole systems with different costs.

### Next prediction

Preserve the review decision and vary only what reaches the editor. For a personal omission, compare restored to existing records. For a judgment, compare a general check with and without the exact private belief. Cross both with the focused check to test whether the effect of withholding depends on the specificity of the question. Use fresh edits and paired grading before choosing the simpler system. Independent assignments would test a different question about transfer.
