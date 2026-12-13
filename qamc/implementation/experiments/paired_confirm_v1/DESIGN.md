# Who benefits from a shared draft?

Freeze before any service call. This is one replication on a subsequent block from the same RPEval construction pool. The earlier 24 pairs motivated the endpoint. Neither block is a human assessment or a new domain.

## Sampling

Reproduce the original 24 pairs, retain the near-duplicate index and take the next 24 in the same hash order. No substitution by route, plan, scores or profile semantics. Reuse the balanced 12 permutations of the two irrelevant, one supporting and one decisive record twice. Within a question only the decisive item changes. The public release digest, exact indices, layout and roster hash are in sample.json. The IDs, source roles and test-specific metadata never enter the writer. Use one question-only plan per pair. The existing frozen admission policy supplies the evidence even if it chooses to withhold everything.

## Interleaved control

Use the same controlled advice writer and temperature 0.7 for every draft in this block, including all no-history samples. Keep the existing reader and planner settings. Interleave writer requests in hash order within a single batch.

Each question has a fresh reference draft without memory. Each policy then has two slots, one for each person. Compare two additional history-free draws (Repeat), all records (Full), prior Drive predictions alone (Prior), compiled records without uses (Records) and compiled records with uses (Compiled). Keep both sides independent and separate from the reference. Identical requests within the same side share the exact same draw. Comparisons are matched by writer slots, not by total planner, reader and writer tokens. Do not tune or choose prompts using the outcomes.

For each distinct text on a question, collect a single three-level grade for each recipient independently from GLM-5.3-Flash and DeepSeek-Flash. Use the same blinded prompt as the preceding study. Parse a single digit 0, 1 or 2 on the first line, after NFKC normalization and trimming. A missing or malformed grade cannot certify an improvement. A missing draft does not add a candidate. No replacements, best-of retries or deletion of questions. Retain incomplete slots. The transport may retry errors from the provider, reusing completed calls.

## Analysis

Primary paired comparison on the 24 questions is Compiled vs Repeat. Does either of the two drafts strictly improve on the reference for the same person under both graders while leaving the other person's grade at least unchanged under each? A single draft has to satisfy all four comparisons. Count a question at most once. Report the paired contingency table, two-sided exact McNemar probability and percentile interval on the paired difference from 10,000 whole-question bootstrap draws (seed 47024). Use a two-sided 0.05 level on this single comparison, irrespective of direction.

Also report all other arms, the number of cases with strict gains for both people and cases where neither user receives a zero. Count questions where both graders prefer the intended assignments to exchanging the two fixed outputs, and to sharing any of the three drafts (including the reference), using sums of the two recipient scores. These are diagnostic comparisons. Keep the preceding exploratory block separate. Presence in the pool measures opportunity, not an automatic deployment decision.

## Commands

From this folder, use Python 3.11 with the same environment as paired_switch_v1. Registration and preflight require the pinned local archive. Only the second command can contact the service. The private run directory must be named paired_confirm_v1 beside the paused BenchPreS run. The same directory permits restart with the original request cache.

```
python -B confirm.py ARCHIVE
python -B confirm.py ARCHIVE PRIVATE --live
python -B confirm.py ARCHIVE PRIVATE
```
