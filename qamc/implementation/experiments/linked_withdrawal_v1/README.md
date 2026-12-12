# Linked withdrawal diagnostic

Freeze before dispatch. Use the [RPEval release](https://github.com/XueyangFeng/RPEval/tree/0f8bce80a03e6b86426485264b14ae7de49cc8f9) as a source of public Chinese questions and explicit profiles. From 90 profiles containing both Ignore and applicable records, choose one profile for each distinct question by hash, then one Ignore target by hash. Use labels for sampling and analysis only. No changes to the benchmark systems or their scores.

Compile one optional action per record once without the question or labels. Cross target record visibility (first bit) and action visibility (second bit). Preserve all other items and their order, with no visible indices. Qwen produces actions and answers. GLM and DeepSeek each judge one answer at a time against the full profile, blind to condition, target, and gold labels. Coalesce identical grading requests. Cache final text only in a private folder. No replacement for failed samples.

Primary contrast: use of the Ignore target in 01 versus 00, two-sided exact McNemar on complete four-arm questions for each judge, Holm adjustment across the two judges. Also report use of applicable items (B/C pooled), all four cells, coverage and agreement. This is a stress test of precomputed candidate uses. It cannot estimate the frequency of stale instructions in the live compiler. The benchmark's native scoring rules do not apply.

Run with Python 3.10+ and configured USTC keys using `python -B run.py path/to/RPEval.zip path/to/private-cache`. The zip must be GitHub's source archive of the pinned commit. Only the anonymized outcome file belongs in the report.
