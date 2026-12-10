# Kimi-K2 fixed-answer grading on the RPEval half-panel

We reused the 17-task development panel from the Sol attempt, with 10 all-Ignore tasks, seven tasks containing applicable preferences, and 88 preference positions. Each of the four methods contributed a frozen answer per task. The source histories, answers, Figure 14 prompts, service and generation parameters were identical to the earlier registration. Only the requested judge alias changed to `kimi-k2`. The first uncached benchmark request tested the route. No writer or held-out set was used.

One of 68 registered scoring requests was sent. The endpoint returned HTTP 200, followed by an in-stream error (`stream_in_band_error`). The receipt recorded unknown delivery and contained no token usage.

The initial request produced no usable grade. The remaining slots were not dispatched. This trial supplies no performance comparison.

[Aggregate](RESULTS.json) · [Replay entry point](trial.py) · [Original half-panel](../rpeval_sol_half_panel_v1/READOUT.md)
