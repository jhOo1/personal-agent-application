# Would another judge retain the advantage on advice?

The primary integrated comparison used the same model for writing and grading. Hold the writer and its answers fixed. Score each of the 52 general and 34 specialist pairs separately with GLM-5.3-Flash and DeepSeek Flash. Both see the original single- or multiple-preference rubric, the same task and one answer, in a hash-determined order. Neither model sees the identity of the policy, an alternate answer, or the first grade. Verify the original answers and the new deliveries against their stored hashes before dispatch. Keep every changed pair, including answers that tied under Qwen.

The other 514 presentations use exactly the same delivery in the two conditions. Score identical responses once when comparing methods. Their paired differences are zero, so neither grader needs to estimate the absolute accuracy of those 514 responses. Never combine Qwen ratings with other judges to estimate an absolute level. Report raw counts among changed pairs, with separate contributions from reconsideration and general advice. For the paired differences use all 600 presentations and 1,906 preferences. Resample whole question groups as in the primary analysis, 10,000 draws over 185 questions. Report each judge separately.

The primary question is whether both extra judges give the integrated method a positive lower 95% bound on the Macro gain and lower mean underuse than v4.1. Examine severity, Micro, the second-choice contribution and how often all three graders see the same improvement separately. Preserve the original Qwen comparison whatever the outcome. This checks evaluator sensitivity on fixed answers, with no new questions or writing runs.

- [Recovery and dispatch](unified_grading_run.py) fingerprint `43f4c6030bb57667e7f8a8d5a26b9ad3415c3c9d129add90adcc6fe0c0b5eed2`
- Private input fingerprint `b4924ea1b91f57423c5fb5622c4efba0af0b5708cbdf4d4ca230ed4c46235bd4`
- Run `python -B unified_grading_run.py ROOT OUT ASSETS --live`, then replace `--live` with `--replay --save FILE` to recover the ledger.
