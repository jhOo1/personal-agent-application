# Can separate ratings conceal a consistent preference?

This follow-up concerns the resolution of recorded ties. The two previous blocks, their registered outcomes, prompts and generated drafts stay fixed. No selection on the new judgments. Copy neither questions nor drafts into Git.

## Material and scheduling

- Verify both 24-question blocks against all archived generation receipts and 624 + 812 grade slots. The first block is paired_switch_v1, the second paired_confirm_v1. Use the Compiled answer for each recipient. There are two identical pairs in the first block and one missing draft in the second. These remain separate accounting categories. Do not use a replacement draft. Include a complete pair even if an old rating was missing.
- For all 45 distinct pairs, show the request and only the current recipient's history to GLM-5.3-Flash and DeepSeek-Flash, in independent exchanges at temperature zero. Present the two answers as A and B, then in the opposite order in an independent request. No original author, condition, ratings, decisive record, intended recipient or other history is supplied. No revision or regeneration. The schedule binds all 360 requests before dispatch.
- Accept an isolated A, B, T (no material difference) or U (insufficient evidence) on the first nonblank NFKC-normalized line. No second opinion on an unfavorable grade. Reuse complete receipts across interruptions. An empty or failed request can receive one retry under the existing transport policy. No replacements for unresolved comparisons.

## Analysis fixed before requesting judgments

1. For a recipient and grader, map both orders to own, other, or tie by draft identity. A result is stable only if the mapped labels agree. Treat missing and U as unresolved, and any other difference as order-sensitive. The two orders are checks on one comparison.
2. Primary diagnostic by block. Use the ten questions where both graders scored intended above swapped, but a zero individual gain blocked a strict advantage over sharing for at least one grader. Use the original disjoint tie categories in recipient_margins.py. Follow each specific formerly tied recipient and grader. Tabulate stable own, other, tie, order-sensitive and unresolved. Provide counts by question as well. These cells can share a question and cannot be treated as independent participants.
3. Over all questions in each block, a recipient's result is conclusive only when the two graders agree stably. Report questions with two own wins, any conclusive other win, at least one conclusive tie with both resolved and no other win, and the rest. Keep exact duplicates and missing pairs separate. Show the same counts on the diagnostic and the original strict split subset. Track order sensitivity separately from disagreement between graders.
4. These are descriptive comparisons of the two fixed answers under a new elicitation protocol. They do not determine preference over a third answer, total utility, or human judgment. Keep the registered replication result unchanged.

## Reproduce

Run python -B prefer.py ARCHIVE PRIVATE to verify the schedule offline. PRIVATE is outside the checkout and contains both private receipt trees. --live is the only collection path and requires the shared queue to be idle. --replay must reproduce all recorded labels offline. The output for release contains only block and question offsets, eligibility and ordered labels.
