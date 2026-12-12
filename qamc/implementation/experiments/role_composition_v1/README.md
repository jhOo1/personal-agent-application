# Profile composition and scoring

Frozen plan before dispatch. Use the same 47 distinct questions as [the withdrawal study](../linked_withdrawal_v1/README.md), including those without valid actions. Require at least one Ignore and one Support or Drive per profile. No reused answers. This is a diagnostic on public RPEval prompts, separate from the five-system comparison.

Qwen3.8-Flash-Next sees the question and either no history, one annotated applicable record selected by minimum hash, or the full profile. One is a label-assisted reference, not a deployable policy. Independent GLM-5.3-Flash and DeepSeek-Flash judges mark evidence of use on each original record without access to labels or exposure. No prompts mention a target. Score use for Support and Drive, non-use for Ignore. This binary endpoint does not distinguish degrees of application.

Primary contrast per grader is Full minus Empty on (a) avoiding Ignore and (b) using applicable records. Compute rates within each question, then average over complete questions. Report whether their signs differ, the mixture crossover when internal, 95% percentile intervals resampling questions (20,000 draws with seed 421), individual role totals, whole-profile success, agreement and coverage. Each judge uses its own complete three-arm set. Check sensitivity on questions complete for both. No independent-record tests. Use all first valid responses with at most one retry per missing or malformed call. Reuse identical calls. No replacements. Store only response digests and binary judgments here.

Run `python -B run.py path/to/rp.zip path/to/private-cache` with the same pinned public release as the withdrawal study. Use a new cache for this protocol.


## Additional control

Before primary outcomes were examined we added a secondary all-applicable reference. Keep every Support and Drive in original order. Reuse One on 25 identical profiles. The remaining 22 yield distinct inputs. Compare this reference to Full on four-way complete questions. Keep the original three-arm analysis fixed. The updated script writes extended.json in the private cache. Use this sanitized file as outcomes.json for analysis.
