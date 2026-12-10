# GPT-6.2-Sol on half of the RPEval grading panel

The trial allocated 17 exposed tasks from distinct sources, covering 88 preference positions and 68 frozen answers. Ten tasks have only Ignore positions and seven contain an applicable preference. Within each stratum the first task IDs in salted SHA-256 order were selected before dispatch. This approximates the mix of the original 21/13 split. No previous score was used for selection.

The project API received the original Figure 14 grading request with only its model field set to `gpt-6.2-sol`. The first uncached scoring request also tested the route. All four methods share the same tasks and rubric. The trial used no new writer outputs or held-out tasks.

Of 68 allocated grades, 1 had a physical request, 0 reused an exact receipt and 0 returned successfully. The failed response contained no token-usage report. 67 slots have no receipt. Errors and unknown usage are preserved in the aggregate.

- The gateway returned HTTP 200 followed by an in-stream error (`stream_in_band_error`).

The initial benchmark request yielded no usable grade and the remaining uncached tasks were skipped. No metric can be estimated for this alias from this trial.

[Aggregate and matched historical comparisons](RESULTS.json) · [Sampling and replay code](trial.py)
