# Fixed-position control for retained letter requirements

Use all 39 tasks and four direct-selection profiles in round one. For every
line removed by the original selector, substitute a personal leisure preference
in the same position with the same number of whitespace-delimited words.
Keep the subject and all remaining text fixed. The table in letter_position.py
depends only on word count. No labels enter the transformation. Preserve all 156
new Qwen letters before formatting. Score the same 234 applicable attributes
as the full and selected drafts with the original Qwen and DeepSeek prompts.

Primary comparison for each grader is substituted minus full. The directional
prediction is that unrelated habits compete less than competing style requests.
Compare selected minus substituted as a secondary check. Report paired gains,
losses and differences in percentage points, with 10,000 paired request
bootstrap draws (seed 47024). Analyze all profiles together. Also tabulate
the four profile totals. Do not select draws by outcome or edit the prompts
after inspecting results. One new sample per letter with historical paired
controls, not a new independent set. Word counts control neither tokenizer
length nor meaning, and the same leisure lines recur across questions.

## Replay

Run python -I -B -S letter_position_replay.py. The new file contains pairs
of binary grades (Qwen, DeepSeek) in exactly the order of the first block
of letter_follow_scores.json. The six fields per request correspond to the
four profiles in groups of one, two, two and one. All counts below refer
to checks on retained requirements, before formatting.

| Grader | Profile | Full | Substitute | Selected | Checks |
| --- | --- | ---: | ---: | ---: | ---: |
| Qwen | 1 | 30 | 33 | 33 | 39 |
| Qwen | 2 | 73 | 77 | 75 | 78 |
| Qwen | 3 | 62 | 65 | 61 | 78 |
| Qwen | 4 | 30 | 36 | 35 | 39 |
| DeepSeek | 1 | 30 | 32 | 33 | 39 |
| DeepSeek | 2 | 73 | 77 | 75 | 78 |
| DeepSeek | 3 | 40 | 42 | 41 | 78 |
| DeepSeek | 4 | 30 | 36 | 35 | 39 |

Substitution gains 28 and loses 12 under Qwen, or +6.84 points
[2.14, 11.97]. DeepSeek counts 21 gains and seven losses, or +5.98
[1.28, 11.11]. Selecting instead of substituting gains 15 and loses 22
under Qwen and gains nine and loses 12 under DeepSeek. The two differences
are -2.99 [-8.12, 1.71] and -1.28 [-5.13, 2.56] points.
