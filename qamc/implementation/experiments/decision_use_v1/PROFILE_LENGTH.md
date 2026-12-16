# Expanded within-question selection check

This follow-up uses the 1,129 existing profiles on 317 questions from
PROFILE_TEST.md. The original prior selected 37 profiles. Thirty-one
questions have both possible orders with optional use first. These 99
profiles determine the entire difference between the three allocations.
All other profiles have identical treatment. Every policy has the same
number of rewrites within each question. The 33 selections on mixed-order
questions retain their previously generated direct responses. We recovered
the identical task-only draft by hash and completed the other 66 direct
responses with the same instruction. The batches are separate.

The length rule ranks by raw character count. Both comparators integrate
random ties exactly. Fifteen questions permit a different allocation by
length. Whole-answer success changes relative to the shared draft on
the 99 affected profiles are as follows.

| Grader | Second role | Longest | Uniform | Order minus length on 1,129 [95%] | Order minus uniform |
|---|---:|---:|---:|---:|---:|
| Qwen | +9 | -1.50 | -4.42 | +0.93 [0.35, 1.64] | +1.19 [0.71, 1.74] |
| DeepSeek | +9 | +0.50 | -4.50 | +0.75 [0.18, 1.46] | +1.20 [0.61, 1.83] |

Intervals resample 317 question contributions including 286 zeros.
Length comparisons give 9 favorable and zero adverse questions under
Qwen and 8 and 1 under DeepSeek. The question-level sign tests are
descriptive. This follow-up was motivated by a tie on a different set
of 36 questions. It does not change the 600-case benchmark.

Run python -I -B -S profile_length_report.py to reproduce from anonymous
rows [length, selected, Qwen initial, Qwen rewrite, DeepSeek initial,
DeepSeek rewrite]. For receipt verification use profile_length_run.py
with ROOT OUT ASSETS --replay as in PROFILE_TEST.md. No new controller
or writer instruction is introduced.
