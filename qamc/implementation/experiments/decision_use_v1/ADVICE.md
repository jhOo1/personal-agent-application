# Advice regression screen

Use every Qwen RPEval request for which the v4.1 general advice branch with history would be replaced. Selection runs on public inputs before generation. The 52 requests cover 20 distinct question strings, 19 single and 7 multiple profiles in each of the explicit and implicit settings, with 104 preference positions overall. Some questions share the same wording. This is a paired development check on the affected slice.

Generate a fresh v4.1 answer using the original deployed policy. Generate Scoped and Bound answers from the same plan and record links. Keep the existing Qwen service and the single-preference or multiple-preference grading contract constant across systems. The single-persona grader receives the canonical persona in both settings. Only the writer and readers see the implicit version on the implicit questions. Reuse a cached grade when the grading request is identical. Incomplete fields follow the original gap replay convention of filling missing values once.

Prioritize exact task success (Macro), then position accuracy (Micro), and check underuse (UPB), filter bubbles (FB), redundancy (RII) and overall severity. Tabulate paired gains and losses on the same completed questions and give per-arm completion. Independent questions, rather than individual preference positions or duplicated profiles, are the appropriate unit for a question-cluster resampling analysis. Fresh draws of the incumbent do not retroactively alter its reported score. Do not splice this screen into the original 600-question headline.

Run only after the full development replay. Reuse the private run workspace and lock to enforce one service queue. ASSETS holds the pinned rp.zip and mgen_evaluator.tex.

~~~text
python -B advice.py ROOT OUT ASSETS
python -B advice.py ROOT OUT ASSETS --live
python -B advice.py ROOT OUT ASSETS --replay
~~~
