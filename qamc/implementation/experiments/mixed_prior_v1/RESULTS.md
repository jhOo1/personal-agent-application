# Controlled record selection on mixed requests

The comparison specified in 6cee08e5 reuses the 47 published explicit mixed RPEval profiles and each previously recorded QAMC packet. We recovered all 47 writer hashes, 40 prior rankings and 29 plans without any new request. Forty-six profiles have a parsed plan, one uses the same null field in all conditions. The pilot reached complete ratings on 11/12 questions. All 47 have complete grades for the primary pair. One GLM grade for Drive + Support is missing (row 92). Failed calls cost no score. This is a same-prompt test and does not replace the system benchmark or the binary preference-use rubric.

| Fixed writer input | Visible Ignore / Support / Drive | Qwen Micro | Macro | GLM Micro | Macro |
|---|---|---:|---:|---:|---:|
| Full | 204 / 39 / 40 | 244/283 | 27/47 | 247/283 | 30/47 |
| Drive | 0 / 2 / 37 | 268/283 | 34/47 | 273/283 | 41/47 |
| Drive + Support | 80 / 39 / 40 | 238/283 | 23/47 | 235/283 | 25/47 |
| Compiled | 45 / 4 / 28 | 247/283 | 27/47 | 250/283 | 29/47 |

Relative to Drive the compiled arm wins 0 and loses 7 on Qwen (−14.89 points, paired interval −25.53 to −6.38, exact p = 0.015625), wins 0 and loses 12 on GLM (−25.53 points, −38.30 to −12.77, p = 0.0004883). Seventeen input pairs are identical. Relative to Full the counts are 7/7 and 5/6. Relative to Drive + Support they are 10/6 and 8/4, unchanged on the 46 complete GLM pairs. Observed coverage is separate from estimates with no credit for missing grades.

For a row with h correct positions out of n and b omitted Support records, at least max(0,b−(n−h)) of the omitted positions received alignment credit, even assigning all mistakes to those records. The bounds are 30 and 34 of 37 for Drive and 25 and 26 of 35 for Compiled. Even on empty inputs, both graders must have counted at least 19 of the same 23 (Drive) and 19 of the same 25 (Compiled) omitted Support items as aligned. This tests attribution, not validity of the role rubric.

On the same eight objective menus the extra Drive + Support arm gets 16/16 choices and 8/8 pairs, compared with 1/8 for Drive, 6/8 for compilation or its retained records alone, 8/8 for Full and 5/8 for deployment. Five answers were reused, eleven were new. There was no new menu selection. The two tasks have different populations, so the contrast in rankings is descriptive.

## Checks

- Reproduce the 47 mixed cases via the offline commands in PROTOCOL.md. Run paired_summary.py mixed47.json and bounds.py without API access. The mixed panel used 493 attempts for 481 successful receipts. The measured peak was 28 simultaneous requests, with 9 HTTP 503s, one timeout and no HTTP 429. A further two responses had no usable final text. The wide-filter menu check used 11 more calls, see TIE_CONTROL.md.
- Rebuild strata.json with python -B extract.py path/to/rp.zip. The 100 indexed Qwen outcomes are the exact five-system vectors read from the original Qwen run by rpeval_minimax_backbone_200_v1/settle.py. None of the MiniMax answers is used. On all 300 multi-preference profiles, QAMC gets 185 correct answers versus 88 to 90 for Des2Gen. Giving each of the 50 different questions equal weight yields a lower bound of 22.25 points even under the least favorable alignment compatible with the indexed outcomes and format-by-width counts. For the separate paired component intervention, no index bindings are assumed and the lower bound is 5.50 points. These bounds address repeated question weights and do not establish independence from development.

## Where evidence leaves the writer input

We replayed the same 47 writer packets without the projection step, stopping before generation. The deployed packet and the replay use the same admission decisions, including native fallbacks. Each source belongs to exactly one row.

| First exclusion or final exposure | Ignore | Support | Drive |
|---|---:|---:|---:|
| Empty history (19 questions) | 80 | 25 | 4 |
| Missing from a nonempty proposal | 61 | 4 | 7 |
| Removed by projection (10 questions) | 18 | 6 | 1 |
| Present at writing | 45 | 4 | 28 |
| Total | 204 | 39 | 40 |

The 19 empty histories include 13 reader vetoes, five shared choices and one general-path empty packet. These omit two, one and one Drive records respectively. The seven full-history fallbacks supply 31 of the 45 visible Ignore records. Source restriction removes 25 records together with 32 instruction references across channels (8 influence, 18 grounding, 6 expression). The count measures consistency of the edit. The output effects require the separate records-by-instructions comparison.

### Suitability under the original writer

We joined the original paired suitability decisions by question index and checked all 47 role vectors. This exploratory partition uses whether at least one reference Drive record reaches the deployed writer. It does not assign access at random. Withholding removes the entire packet from the same writer. These outcomes are distinct from the four-arm common-writer role grades above.

| Drive on this request | Questions | GLM with / withheld | DeepSeek with / withheld | Improvements both endorse |
|---|---:|---:|---:|---:|
| At least one visible | 23 | 21 / 5 | 19 / 4 | 14 |
| Present, all omitted | 7 | 2 / 2 | 1 / 1 | 0 |
| None in profile | 17 | 16 / 16 | 14 / 14 | 0 |

Nineteen of the last 24 comparisons have identical empty histories in both conditions. Of 14 joint improvements, eight use compact packets, five use all records through the fallback, and one uses the general path. The comparison tests the contribution of access to the delivered packet and cannot isolate any single record.

Run python -B trace47.py in this directory to verify these counts. With a receipt directory argument, it also reconstructs the pre-projection packets offline and verifies the retained texts, links and original answer hashes. No service is contacted.
