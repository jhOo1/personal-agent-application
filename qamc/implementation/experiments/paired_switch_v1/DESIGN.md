# A symmetric test of shared and separate advice

## Question and unit

Which profiles actually benefit from receiving different advice? Use the new, fixed sample of 24 distinct questions from the public RPEval construction pool. The two profiles for each question share three records and differ in a fourth that the source marks as dominant. The experiment does not assume that the two dominant records are logically incompatible. Every question counts once. The design follows earlier experiments and is kept separate from those panels. No resampling after outcomes, no prompt optimization, no tuning to the score.

## Generation and crossed grading

Use the frozen v4.1 QAMC implementation. Capture its final evidence without dispatching a separate native writer. Keep Qwen3.8-Flash, the question-only task plan and terminal writer constant per question. Use the same empty condition and, separately for each profile, Full, only the prior's Drive records, only the compiled records, and the compiled records with their linked instructions. Order is preserved. The prior passes an empty set if it ranks no records Drive. A required invalid selector fails its condition. Null plan applies to all conditions on the question if planning fails. No grade or reference role enters generation. Keep all conditions including failures.

For a question, pool the common Empty answer and the two controlled outputs per method, at most nine distinct texts. Blindly grade each distinct answer separately for each profile, in independent contexts. No source label, key, method name, other profile, other answer or pairing appears in a grade request. GLM-5.3-Flash and DeepSeek-Flash each assign 0, 1 or 2 for unacceptable, usable with a consequential gap, or fully suitable. Normalize to 0, 0.5 and 1. The primary results are separate per grader. Also report strict results requiring a 2, and lower-of-two grades. Identical answers share judgments. No text gets credit for a missing or malformed score. Report counts of delivery failures and missing judgments. Preserve the existing two-attempt limit for transport or empty content. Do not repeat a delivered choice based on a score.

## Statistics fixed before collection

For each question compute B (sum for Empty), S (largest sum under one shared answer), P (sum of two profile-specific maxima) on the same recorded pool for all methods. Let A be the sum of each method's own two deliveries. Primary contrast is P minus S: how much the best shared answer leaves unrealized. Report S minus B separately, and A minus S with signs, counts above/equal/below S, and A for every method. Compare actual Compiled deliveries against Full, prior Drive, and compiled records alone. Separate assignment bounds from actual success. Show the paired differences with 95% percentile bootstrap intervals over 24 entire questions, 10,000 resamples with fixed seed 47024. Check common pool versus the pool containing only Empty and each method's choices. No changes to benchmark totals.

## Collection limits

Use only the registered source, sampling script and archive hash checks. Run the first four question pairs as a transport check. Include them in the 24. Expand only if every condition has at least seven of eight delivered answers and each grader returns valid scores on at least 90% of submitted cells, regardless of their values. No other stop or expansion based on results. Use the three configured keys with at most 15 concurrent requests and 20 starts per rolling minute each. Suspend the other queue, wait for active calls and respect the previous rolling window. Resume interrupted requests by their exact input and attempt key. All raw receipts stay in a private directory. No GPT-4.1 calls.
