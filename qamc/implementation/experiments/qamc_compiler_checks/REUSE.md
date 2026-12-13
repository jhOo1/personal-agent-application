# Exact-answer sensitivity on RPEval

Run `python -B reuse.py` from this folder to check the anonymous mask against the original exports. Use `python -B reuse.py --export` to rebuild it. In the manuscript source, `reuse.check(root)` needs only `reuse.json`, `ablation_pairs.json` and `qwen_full.json`. Each output arm reports position hits, whole-answer hits, wins for QAMC and losses for QAMC. These checks require no model calls.

The main evaluation retained available first deliveries. The component experiment reconstructed the same 600 assignments via a shared request journal. The evaluator copied a grade only when the reconstructed answer string equalled the main answer. The `release_grade.QAMC` flag from `rpeval_qwen_release_components_v1/SCORES.json` records that equality. The export contains no paired request hashes across the two runs. It cannot locate which generation stage caused the 52 differences.

The script checks every component row against its split, width, intervention code and three eight-field vectors before exporting the mask. It subtracts the 548 shared score vectors from `rpeval_release_five_v1/ANONYMOUS.json` as a multiset within split and width. The 52 remaining main rows cover 28 explicit and 24 implicit multiple-preference requests. On their 271 positions, main and component QAMC scored 241 and 239 hits, with 37 and 34 exact answers. The script reproduces all eight QAMC totals for each main split without pairing the residual rows by order.

| Shared answers | Full | Veto off | Projection off | Both off |
|---|---:|---:|---:|---:|
| Position hits of 1,635 | 1,367 | 1,296 | 1,342 | 1,271 |
| Exact answers of 548 | 366 | 351 | 360 | 345 |
| Multiple preference exact of 248 | 148 | 118 | 142 | 112 |
| Single preference exact of 300 | 218 | 233 | 218 | 233 |

On the 248 shared multiple-preference requests, QAMC wins 42 and loses 12 against veto removal, and wins 10 and loses 4 against projection removal. Against [both operations disabled](../paired_advice_v1/JOINT.md) it wins 52 and loses 16. The same comparison on the 300 single-preference requests gives 32 wins and 47 losses. This post hoc restriction checks sensitivity to draft reuse. The full paired component study remains the primary ablation.
