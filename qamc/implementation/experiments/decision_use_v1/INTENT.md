# Does a second choice identify an omitted preference on new requests?

## Design frozen before the first response

Keep [the ranking rule](PRIORITY.md) at a3f0ea0d fixed. If v4.1 withheld a single record, a B > C > A ranking triggers a check for a grounded use. B indicates support, C indicates a decisive preference and A leaves the record unused. Only a grounded use can change the answer. No new feature, rule or threshold is fitted on this panel.

Draw 40 questions with two explicit records per role, each presented separately. The 240 assignments come from the public construction pool in the pinned RPEval archive. This is an additional diagnostic with author-generated roles, distinct from the 600 released evaluation assignments. Exclude the public test questions, the three earlier smoke questions, 20 profile substitutions and both 24-question history studies. Exclude near duplicate questions and records using the previous bidirectional 0.72 similarity rule on normalized characters, including within the new sample. Select by SHA-256 order. A single response never has access to other profiles, role labels or grading instructions.

Use Qwen for writing and the original single-preference grading template. The source pool provides the intended role but lacks an item-level explanation. Set this grading field to “未提供” (unavailable) uniformly. Grade after all responses for a presentation are fixed. For a withheld B-first record, evaluate the first-choice policy. On every validated rewrite also give the writer the same outline with either no evidence or the uncompiled record as a separate field. Share identical generation requests. For all non-triggering cases retain the control exactly. For the strict controls switch only on the strict rule's triggers, keeping the plan, writing prompt and call budget fixed. The broad policy on B > A > C serves as a secondary diagnostic.

Use whole-answer correctness as the primary endpoint. Average within question and resample 40 complete question groups with replacement, 10,000 draws using seed 20261215. Advance the strict rule if the lower paired 95% bound against v4.1 exceeds zero, mean overall severity and underuse do not increase, and net correct on the 80 Ignore cases decreases by at most two. Otherwise keep the incumbent. Estimate differences against flat records and the outline alone separately. Claim an advantage from structuring the record only with a positive lower bound over flat. Report changes by role, compare correct and incorrect transitions across the two B-first orders, and check how a policy favoring longer records would allocate the same number of rewrites. A switch's value and the value of its representation are distinct questions.

Use the original cap recovery and replay policy. Every valid response is immutable. No outcome-based replacement, new sampling or additional question after the trial starts. Account for any unrecoverable case before interpreting the results.

- Frozen run fingerprint `2875c6e76eaddb1ba62251d71a1420eb48513490c6c05aa987e3f57fa044edb7`
- Public roster fingerprint `a8c577ef1bf0792590bb5ad920a6f5ec546f82bca1d8449c60107ab57a997f13`
- Run `python -B intent_run.py ROOT OUT ASSETS --live` followed by `--replay --save FILE` for receipt verification.

## Length control

The longer-first check above was planned before generation. We also inspected source lengths and introduced the reverse direction during collection, before examining new scores. On the released explicit split, median lengths in Unicode characters are 22 for Drive, 46.5 for Support and 46 for Ignore. Here they are 61.5, 49.5 and 45 respectively. A rule that happens to prioritize short records faces a different ordering in this panel.

Within each presentation style, draw the same number of records from the withheld B-first pool as the ranking rule, sorted by ascending or descending length with label as a fixed tie breaker. Repeat within the pool that has grounded uses, matching the number of rewrites. In this second comparison every policy pays for all B-first reads. These checks use the same answer for each selected profile. They do not estimate token cost.
