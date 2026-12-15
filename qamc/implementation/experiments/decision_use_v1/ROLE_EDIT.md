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
