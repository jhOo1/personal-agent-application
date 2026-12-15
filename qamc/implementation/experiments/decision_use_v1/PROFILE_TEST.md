# When does checking an existing answer change the decision to write?

## Frozen expansion

The earlier prospective draw used all 361 distinct eligible questions. This replication tests **different records for the same questions**. It is not another 1,129 independent questions or an enlargement of the official RPEval test set. Before reading any new rankings, draw at most four unused, uniquely labelled records per question in salted hash order. Reject near duplicates at 0.72 in either direction against prior histories, the released panel and new selections. No balancing or enrichment using role, rank, or outcome. This yields 1,129 profiles of 317 questions. The other 44 have no eligible record. The draw hash is `fed8f3ffe76a47c3bd4548b7078e44d6303a4eb19aae932c7d161bd7e9833866`.

## Policies and decisions

Run the frozen Qwen role reader once for each profile. All policies coincide outside withheld Support > Dominate > Ignore (BCA). Estimate paired differences only. On **every** BCA profile, grade a common original answer and the following alternatives with the same single-record rubric and independent Qwen and DeepSeek runs. Use the original no-history draft on byte-identical writer requests for a question. Use the frozen GLM grade (no order, labels or candidate) with its existing quote checks. Gold roles are used only by graders.

* Original QAMC changes the draft only with a verified link.
* Rank uses the linked candidate when possible and the previously tested optional prompt on the same plan otherwise.
* Screen uses **that same candidate** only on positive need. A missing grade preserves the draft. Also cross screening with original link-only execution to test the decision without fallback.
* Give a one-call writer the raw record and either optional or decisive instructions, without a planner or link checker. Pair each with and without the same binary screen. This is a practical cheaper control. Do not pick a writer separately for each grading outcome.

Primary test is Screen minus Rank on whole-answer success. Also test Screen minus Original and both one-call controls. Report wins, losses, severity, underuse, and successful model calls and tokens after the shared draft, including GLM reviews. Use 10,000 bootstrap draws of complete question clusters, seed 20261215, retaining zero-change assignments. Report selection counts and effects among BCA separately from the population. A paired gain over both original and same-writer rank on both graders, with lower confidence bounds above zero vs rank and no material harm to severity or underuse (+0.02 on the full panel), is required for a headline accuracy claim. Keep the screen as a secondary efficiency finding only if both graders show no net correctness loss against the matched writer and screening saves calls and tokens including assessment. Otherwise leave it out of the main algorithm. In particular a gain from fallback is not a gain from screening. Do not retune on this panel.

## Execution

From this directory, given private inputs ROOT, OUT and ASSETS as in NEED_CONFIRM.md, run `python -B profile_draw.py ASSETS/rp.zip ASSETS/../profile-draw-1.json` and `python -B profile_rank.py ROOT OUT ASSETS --live`. Replace `--live` with `--replay` to verify local receipts. Use the shared resumable queue. Keep text, credentials and individual responses outside the checkout.

For a shared request we retain records with a group cue or binding constraint under the same filter as the earlier draw. The public panel identifiers are opaque. All paired outcomes on an assignment refer to the same initial answer. We evaluate both direct writers even on records for which the second reader could supply a link.

    python -B profile_pairs.py ROOT OUT ASSETS --live
    python -B profile_pairs.py ROOT OUT ASSETS --replay --save profile_pairs.json
    python -I -B profile_report.py --save profile_pair_stats.json

For offline verification with no credentials or benchmark texts, run only the following command.

    python -I -B profile_report.py --check profile_pair_stats.json

## Paired results

All 1,129 assignments have an order. Exactly 37 on 35 questions trigger review. We evaluated all 37 drafts with each available alternative, including the 11 that GLM would skip. GLM assigned levels 0, 1 and 2 to 11, 22 and 4 drafts respectively. The planner linked 23 records. The other 1,092 assignments contribute zero to every paired difference by design. No absolute score is assigned to them.

Counts below are changes in whole-answer success from the common draft. Only the indicated post-draft actions incur cost. Successful responses include review and format retries and exclude grading. The controls use the same Qwen writer deployment. Each screened policy reuses exactly the candidate of its unscreened counterpart when allowed to write.

| Policy | Rewrites | Qwen gain/loss | DeepSeek gain/loss | Successful responses | Tokens |
|---|---:|---:|---:|---:|---:|
| QAMC with verified use | 23 | 8/0 | 8/1 | 187 | 276,865 |
| Same with screen | 17 | 7/0 | 7/0 | 176 | 299,719 |
| Rank with optional fallback | 37 | 11/0 | 12/2 | 201 | 298,099 |
| Same with screen | 26 | 10/0 | 10/1 | 185 | 314,058 |
| Direct optional | 37 | 12/0 | 14/3 | 37 | 43,167 |
| Same with screen | 26 | 11/0 | 12/3 | 65 | 128,895 |
| Direct decisive | 37 | 14/1 | 14/2 | 37 | 44,709 |
| Same with screen | 26 | 13/1 | 12/2 | 65 | 130,222 |

**Primary contrast.** Against the same writer with fallback, screening changes one pass to a failure for Qwen and gains one but loses two for DeepSeek. Both estimates are −0.089 points across 1,129 profiles. The 95% question-cluster intervals are [−0.271, 0.000] and [−0.432, 0.180]. Overall severity changes by −0.00266 for both graders and underuse by +0.00531 and +0.00443, respectively. Equal weight per question gives −0.079 and −0.053 points. The screen saves 16 successful responses but increases token usage by 15,959. Neither predeclared adoption condition holds.

**What accounts for the difference?** Allowing optional use on the 14 unlinked profiles alone recovers three net answers for each grader relative to QAMC. The 95% intervals for the full-panel change include zero under both graders. Screening with fallback narrows the net margin over QAMC to two. On the 23 linked profiles, applying the screen alone also yields no net improvement. The direct decisive writer gains five more net passes than QAMC under each grader, at 37 successful calls versus 187. All writers here depend on the same first-stage ordering. These contrasts concern what to do after the order is known.

**Decision.** Drop the draft cutoff as a default. Retain role order as the trigger for inspection. The most promising simplification to test prospectively is a single direct writer after selection. The present controls leave the three frozen benchmark comparisons unchanged. The earlier 361-question draw and the added profiles share questions and are reported separately.
