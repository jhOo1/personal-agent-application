# Do both recipients prefer their own draft to every other available text?

This follow-up completes an ordinal comparison on the two existing blocks. All 48 questions, both users, their Compiled drafts, Empty and the 360 scheduled judgments from paired_preference_v1 stay fixed. No new drafts, histories, user labels or model choices. This sensitivity check uses the same two automatic graders and existing tasks.

## Rule fixed before collecting any new judgments

The two intended texts must exist and differ. For each person and each other distinct text in the three-draft set, both graders must prefer the intended text in both orders. If Empty is identical to one of the two, the comparisons between the two different texts already suffice. Counting the same text twice cannot establish a strict gain. With this rule each possible shared text leaves at least one person strictly better off with separate delivery and neither worse off. If the third text differs, we require both people to prefer their own to that text, even though one indifferent person could suffice for a Pareto improvement. This is a sufficient test, independent of how one adds grades.

Each block keeps its original denominator of 24. Report strict passes, the most favorable completion of missing or insufficient votes, and the overlap with wins under the original additive scores. An observed tie or preference for a competing text in either order rules out strict success. Missing drafts, identical intended texts and missing judgments cannot establish a win. The upper bound fills only absent or insufficient votes. Report order effects and counts of collected scores separately.

## Conditioning and reuse

An existing contrary vote already prevents a pass even if every further judgment is favorable. Check all questions that still could pass after the first comparison, 13 in the first block and 12 in the second, including two determined only up to missing votes. Of these, one in block 1 already compares the only two distinct drafts. Compare the own draft against Empty on the remaining 24 questions for two recipients, two graders and two presentation orders (192 scheduled positions). This determines the exact pass count and missing-vote upper bound without any votes from questions already ruled out.

Use the previous system prompt, user fields, first-line parser, independent exchanges, model identities and transport settings. No flag identifies the intended answer or reveals prior evaluations. Put the intended draft at A in order 0 and B in order 1. Counterbalance positions and interleave by hash. Freeze the anonymous input digest and verify no old pending or completed comparison has the same wire identity. Only transport failures or empty returns may be retried under the existing client policy. Keep every available vote, including reversals, with no resampling. Archive raw receipts outside the repository.
