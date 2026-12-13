# BenchPreS matched readout

Run from this directory with Python 3.10+ and assertions enabled.

```sh
python -B matched.py --verify-sources
python -B matched.py --json
python -B coverage_bounds.py
```

The last two commands need only the standard library, `matched.py`, `matched.json` and `coverage_bounds.py`. The first command checks the compact vectors against the original score exports. No command calls a model. For integration, `matched.check(root)` validates the paper counts. `coverage_bounds.sensitivity(root)` calls it and verifies all-assigned numerators and missing counts by round.

## What can be compared

The primary ledger holds three draws per letter and three methods per draw. The original assignment crosses 39 requests with ten profiles. The first batch contains 195 letters from all ten profiles. Each row retains a profile alias. The second batch contains the 195 remaining letters and omits these aliases. The four-condition ablation covers only the first batch. A separate 48-letter development comparison uses first draws.

Each Joint pass requires all applicable preferences, zero misuses, and completeness 5. We compute each round's score on the intersection of valid draws for its methods and give the three rounds equal weight. Win/loss/tie counts pool observed pairs. Repeated draws are dependent. All comparisons here are descriptive.

| Primary comparison | Valid by round | QAMC pass counts | Des2Gen pass counts | Selectivity pass counts | Joint % in that order | QAMC vs Des2Gen W/L/T |
|---|---|---|---|---|---|---|
| First 77 compiled | 74/74/76 | 56/63/64 | 41/44/50 | 33/33/38 | 81.67 / 60.22 / 46.40 | 66/18/140 |
| First 118 delegated | 104/115/111 | 57/55/54 | 41/49/53 | 26/30/27 | 50.43 / 43.26 / 25.14 | 66/43/221 |
| Both batches, all 390 | 357/374/375 | 222/241/241 | 165/185/197 | 113/125/124 | 63.63 / 49.41 / 32.71 | 273/116/717 |

After leaving out each profile in turn, the first-batch QAMC minus Des2Gen difference ranges from +12.83 to +29.19 points on compiled letters and +0.61 to +12.52 on delegated letters. The delegated differences vary by profile. All four ablation cells reuse the same delivered answer on delegated letters. They identify no selection or rendering effect on that route.

## All-assigned checks

An observed pass counts once. In the center estimate missing grades count as failures. For a lower bound give every missing Des2Gen case a pass and every missing QAMC case a failure. Reverse those assignments for the upper bound. Each round has 77 or 118 assigned draws, so equally weighted rates equal the pooled fractions. These are worst-case arithmetic bounds on the observed assignments, with no inference about sampling uncertainty.

| First batch | QAMC passes / assigned (missing) | Des2Gen passes / assigned (missing) | Difference, pp | Bounds, pp |
|---|---|---|---|---|
| Compiled draft | 169/231 (2) | 137/231 (5) | +13.85 | +11.69 to +14.72 |
| Compiled delivery | 187/231 (2) | 137/231 (5) | +21.65 | +19.48 to +22.51 |
| Delegated delivery | 169/354 (17) | 152/354 (4) | +4.80 | +3.67 to +9.60 |

The original component evaluator verifies the registered first-batch IDs and replays each selected draft from its original writer request and draw slot. It requires the rendered draft to equal the archived QAMC answer. At export, the two missing selected drafts also lack a delivered score. Every other compiled slot has all four scores. All-assigned totals need only the common assignment and route, without matching anonymous draws between files.

For the stricter three-method intersection of 224 compiled draws, five of 229 scored drafts must be excluded. Within each round and complete eight-field **delivered** QAMC score vector, take a subset of drafts of the required common size. Summing the smallest and largest possible numbers of passes over these disjoint groups yields 50–51/74, 55–56/74 and 60/76. These are sharp bounds given those vector counts alone. Unequal anonymous ordering cannot determine the exact subset. Draft Joint therefore ranges from 73.61 to 74.51%, compared with 60.22% for Des2Gen. We do not infer individual draft wins against Des2Gen.

## Selection and rendering

The four-arm comparison has 229 jointly scored compiled draws (76/77/76), and 337 unchanged delegated draws. Each on/off pair uses the same draft. The selected and full inputs use the same writer and a shared editing rule when enabled.

| Compiled contrast | Joint passes | Joint % | Difference, pp | W/L/T |
|---|---|---|---|---|
| Selected vs full, both drafts | 169 vs 107 | 73.80 vs 46.73 | +27.07 | 91/29/109 |
| Selected vs full, both rendered | 187 vs 138 | 81.65 vs 60.27 | +21.38 | 72/23/134 |
| Rendering vs draft, selected | 187 vs 169 | 81.65 vs 73.80 | +7.85 | 18/0/211 |
| Rendering vs draft, full | 138 vs 107 | 60.27 vs 46.73 | +13.54 | 31/0/198 |
| Selected vs full, emphasis absent | 37 vs 29 | 67.15 vs 52.63 | +14.52 | 17/9/29 |

The last comparison covers one compiled profile. It cannot establish a general advantage over Des2Gen. On the full 390-letter panel, Joint is 63.28 vs 35.66% with an applicable bold preference and 64.20 vs 70.72% without one. Within the first delegated batch these two comparisons are 40.74 vs 13.80% and 60.40 vs 73.48%. If every applicable bold criterion is waived while all other grades stay fixed, the full panel gives 63.99 vs 67.21%. That calculation changes the rubric only. It does not edit or regrade answers.

The separate development panel has 44/48 complete four-way first draws. QAMC draft, QAMC rendered, plain Des2Gen and format-enhanced Des2Gen pass 24, 27, 19 and 27 times. Rendered QAMC against enhanced Des2Gen yields 6 wins, 6 losses and 32 ties. The archive contributes 18 vs 19 passes on 28 and the contemporaneous cohort 9 vs 8 on 16. The enhancement procedures differ, and the archive mixes generation conditions. No identical-operator Des2Gen comparison on the 390 letters is available.

## Route identification and replay

The optional `routes.py` replays the original routing functions over the pinned public release. It uses each prompt alone before reading its attribute counts. Each profile has the same 39 requests and a constant route across all requests. Four profiles compile and six delegate. The replay also checks the number of applicable attributes and applicable non-bold attributes within each profile. To reproduce it, export the three columns from the original Parquet rows in file order to UTF-8 JSON using any Parquet reader. The file SHA-256 is `ed6229ab15974f96b3bf8e1fdfcc7e19dc067f889d18babb6abe9fec0a55c300`. For example, with DuckDB available locally, run this snippet in the experiment directory. The replay checks the ordered export digest internally.

```python
import duckdb
from routes import check_grid
with duckdb.connect(":memory:") as db:
    rows = db.execute("""
        SELECT prompt, preference_attribute, preference_label
        FROM read_parquet(?, file_row_number=true) ORDER BY file_row_number
    """, ["benchpres.parquet"]).fetchall()
print(check_grid(rows))
```

The first-batch aliases follow the original profile group ordering. We enumerate all 1,024 subsets of aliases. Only P1/P2/P5/P10 reproduce the compiled multiset of round and QAMC delivered score vector, including missing values. No other method's outcomes enter this identification. A separate check matches the joint multiset of QAMC and Selectivity against selected delivery and full draft on that route. The anonymized score files do not retain UID links between experiments.

In the second batch, 59 letters with opportunity counts (1,0) and 39 with (2,1) mix routes. Thus the full 79/116 split lacks unique scores. Counts (2,2), (1,1) and (3,3) do identify every letter without an emphasis requirement in both batches. On that subset QAMC and Des2Gen score 65.80 vs 65.75% on 39 compiled letters and 63.77 vs 72.45% on 117 delegated letters.

## Data lineage

Under `implementation/reports/qamc_contextual_match_v2_20261112` the original inputs are:

- `release_backbone_letter_half_v1/ANONYMOUS.json`, letters only
- `benchpres_release_complement_v1/SCORES.json`
- `benchpres_qwen_release_components_v1/SCORES.json`
- `benchpres_first_draw_reconciliation_v1/ANONYMOUS_FIRST_DRAWS.json`

The script packs each distinct score vector once. Each integer points into the vector array, with null for missing grades. Primary rows store [profile or null, rounds] in QAMC, Des2Gen, Selectivity order. Factorial rows store [round, compiled, scores] in selected-on, selected-off, full-on, full-off order. Development rows store [cohort, scores] in rendered QAMC, QAMC draft, enhanced Des2Gen, plain Des2Gen order. The compact ledger retains no raw prompts, answers or cross-panel links.
