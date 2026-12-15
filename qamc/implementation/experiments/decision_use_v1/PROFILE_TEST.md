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
