# Would another judge retain the advantage on advice?

The primary integrated comparison used the same model for writing and grading. Hold the writer and its answers fixed. Score each of the 52 general and 34 specialist pairs separately with GLM-5.3-Flash and DeepSeek Flash. Both see the original single- or multiple-preference rubric, the same task and one answer, in a hash-determined order. Neither model sees the identity of the policy, an alternate answer, or the first grade. Verify the original answers and the new deliveries against their stored hashes before dispatch. Keep every changed pair, including answers that tied under Qwen.

The other 514 presentations use exactly the same delivery in the two conditions. Score identical responses once when comparing methods. Their paired differences are zero, so neither grader needs to estimate the absolute accuracy of those 514 responses. Never combine Qwen ratings with other judges to estimate an absolute level. Report raw counts among changed pairs, with separate contributions from reconsideration and general advice. For the paired differences use all 600 presentations and 1,906 preferences. Resample whole question groups as in the primary analysis, 10,000 draws over 185 questions. Report each judge separately.

The primary question is whether both extra judges give the integrated method a positive lower 95% bound on the Macro gain and lower mean underuse than v4.1. Examine severity, Micro, the second-choice contribution and how often all three graders see the same improvement separately. Preserve the original Qwen comparison whatever the outcome. This checks evaluator sensitivity on fixed answers, with no new questions or writing runs.

- [Recovery and dispatch](unified_grading_run.py) fingerprint `43f4c6030bb57667e7f8a8d5a26b9ad3415c3c9d129add90adcc6fe0c0b5eed2`
- Private input fingerprint `b4924ea1b91f57423c5fb5622c4efba0af0b5708cbdf4d4ca230ed4c46235bd4`
- Run `python -B unified_grading_run.py ROOT OUT ASSETS --live`, then replace `--live` with `--replay --save FILE` to recover the ledger.

## Paired results

Both judges graded all 172 deliveries. The 86 pairs cover 50 different questions and 138 preference positions. The difference columns use the full panel, including the 514 unchanged pairs. Macro and Micro are in percentage points. Severity and underuse are on the original 0–5 scale.

| Grader | Correct in 86 pairs, old → new | Gains / losses | Δ Macro [95% CI] | Δ Micro [95% CI] | Δ severity | Δ underuse |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen3.8-Flash | 39 → 66 | 34 / 7 | +4.50 [2.22, 7.07] | +0.68 [−1.24, 2.21] | −0.122 | −0.207 |
| GLM-5.3-Flash | 41 → 67 | 32 / 6 | +4.33 [2.18, 6.75] | +0.68 [−1.03, 2.09] | −0.103 | −0.190 |
| DeepSeek Flash | 37 → 61 | 33 / 9 | +4.00 [1.77, 6.46] | +0.47 [−1.70, 2.06] | −0.133 | −0.213 |

Both additional judges clear the criterion. All three give positive lower bounds for improvements on whole answers and negative upper bounds for underuse. Each interval for preference-position accuracy includes zero. Of 172 exact-answer judgments, GLM and DeepSeek each agree with Qwen on 161. The three judges agree on 26 improvements and five regressions. Their ratings concern the same texts, so these are three perspectives on one generation panel.

### Which corrections do all three judges see?

We joined the public reference roles after grading. The 34 specialist rewrites comprise 26 decisive, six supporting and two irrelevant records. In all 34 cases the original reader had ranked Support first and Drive second. **All 19 unanimously improved specialist answers concern a preference labeled Drive.** They span 17 questions, with nine explicit and ten implicit records. No specialist regression is unanimous. The rule detects some preferences whose importance the first choice understates.

| Source of net change | Qwen | GLM | DeepSeek | Unanimous gains / losses |
| --- | ---: | ---: | ---: | ---: |
| General, 52 pairs | +5 | +5 | +3 | 7 / 5 |
| Specialist, 34 pairs | +22 | +21 | +21 | 19 / 0 |

Across the specialist cases the net gains on Drive alone are 21, 20 and 20. On Ignore they are −1, 0 and −2. Use the [different question pool](INTENT.md) for the independent check of how the second choice allocates extra reads.

Rebuild the [paired intervals](unified_grading_stats.json) from [fixed-answer grades](unified_grading.json) with `python -I -B unified_grading_results.py unified_grading.json --check unified_grading_stats.json`. The single-preference decoder accepts finite severity grades between 0 and 5, including the observed half point. The count fields remain integers. Check the [role breakdown](unified_roles.json) with `python -I -B unified_roles.py --check unified_roles.json`. Add `--archive PATH_TO_RP_ZIP` to repeat the reference-role join.
