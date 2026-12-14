# Advice regression screen

Use every Qwen RPEval request for which the v4.1 general advice branch with history would be replaced. Selection runs on public inputs before generation. The 52 requests cover 20 distinct question strings, 19 single and 7 multiple profiles in each of the explicit and implicit settings, with 104 preference positions overall. Some questions share the same wording. This is a paired development check on the affected slice.

Generate a fresh v4.1 answer using the original deployed policy. Generate Scoped and Bound answers from the same plan and record links. Keep the existing Qwen service and the single-preference or multiple-preference grading contract constant across systems. The single-persona grader receives the canonical persona in both settings. Only the writer and readers see the implicit version on the implicit questions. Reuse a cached grade when the grading request is identical. Incomplete fields follow the original gap replay convention of filling missing values once.

Prioritize exact task success (Macro), then position accuracy (Micro), and check underuse (UPB), filter bubbles (FB), redundancy (RII) and overall severity. Tabulate paired gains and losses on the same completed questions and give per-arm completion. Independent questions, rather than individual preference positions or duplicated profiles, are the appropriate unit for a question-cluster resampling analysis. Fresh draws of the incumbent do not retroactively alter its reported score. Do not splice this screen into the original 600-question headline.

Run only after the full development replay. Reuse the private run workspace and lock to enforce one service queue. ASSETS holds the pinned rp.zip and mgen_evaluator.tex.

~~~text
python -B advice.py ROOT OUT ASSETS
python -B advice.py ROOT OUT ASSETS --live
python -B advice.py ROOT OUT ASSETS --replay
python -B advice_transitions.py OUT ASSETS --save advice_transitions.json
~~~

## Which decisions account for the improvement?

The [offline joins](advice_transitions.json) attach grader roles after reconstructing each writer input. All four arms see the same 52 requests. Activation needs a positive beneficiary match. When that test fails and a constraint is proposed, Any reopens the scoped packet, while Checked retains only verified exclusions. “Changed” counts writer inputs that differ between Activation and Checked. The last column compares whole-answer successes between Checked and v4.1.

| Original role pattern | Tasks | v4.1 | Activation | Any | Checked | Changed | Gains / losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Single, ignore | 10 | 10 | 10 | 10 | 10 | 0 | 0 / 0 |
| Single, support | 10 | 8 | 8 | 8 | 8 | 0 | 1 / 1 |
| Single, drive | 18 | 7 | 6 | 15 | 15 | 11 | 8 / 0 |
| Multiple, includes drive | 8 | 0 | 0 | 2 | 7 | 7 | 7 / 0 |
| Multiple, all ignore | 6 | 6 | 6 | 5 | 5 | 1 | 0 / 1 |

A consequential preference can be implicit in the feasibility of an option. In these development data, all 14 net gains over v4.1 can be accounted for by 15 gains on requests containing a driving preference and one net loss elsewhere. On the eight multi-preference requests with driving records, reopening the scoped packet attained two successes. Returning only checked constraints attained seven. One all-ignore request acquired an irrelevant constraint. The comparison with Any changes both evidence type and amount. An unverified constraint-only control can test the additional value of the feasibility judgment.

Across 26 paired profiles, both the explicit and implicit presentations passed for 20 profiles with Checked and 13 with v4.1. The paired Macro difference is +26.92 points [9.26, 42.86], the Micro difference +18.27 [6.94, 27.27], and mean underuse changes by −0.98 [−1.59, −0.30]. These descriptive 95% intervals resample the 20 question strings 10,000 times, keeping every associated profile and presentation together. They measure variability within the screen used to choose the candidate.

## Fresh draws of the original system and optional support

Use advice_retest.py ROOT OUT ASSETS --live and then --replay --save FILE. Rerun only the same 52 eligible requests. Isolate the entire invocation namespace from the earlier run, including planning, writing and grading. Request the deployed v4.1 control again. Compare optional support with a third arm that retains its plan and writer instructions but removes the evidence and associated uses. Identical inputs share one draw within this experiment. No authority rereader is included.

The primary endpoint is Macro relative to the newly generated v4.1 answers. Secondary outcomes are Micro, mean underuse, mean severity and the contribution of the supplied evidence at fixed plan. Use 10,000 paired resamples of the 20 questions. Report explicit and implicit presentations separately. A positive Macro difference with a positive lower bound and no increase in average underuse or overall severity supports reproducibility on this slice. This remains a repeated generation test on known questions. Workflow fingerprint fb24bb023dd8a79a8ebfb230d61f2939313fb3ed3718e5d9726f4a7b82a9659c.

### Results

| RPEval retest | Macro /52 | Positions /104 | Explicit Macro /26 | Implicit Macro /26 | Severity sum | Underuse sum |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v4.1 | 31 | 73 | 18 | 13 | 96 | 69 |
| Same plan, empty evidence | 27 | 75 | 13 | 14 | 127 | 116 |
| Optional support | 36 | 64 | 19 | 17 | 93 | 47 |

Against v4.1 the 9.62-point Macro gain has a 95% interval of [−6.90, 28.57]. The position difference is −8.65 [−23.37, 21.88]. With the same plan but no evidence, position accuracy rises and exact success falls. Restoring evidence improves exact success by 17.31 points [1.52, 38.64] over this control. None of this establishes a gain over v4.1 on the complete benchmark.

The [52 matched records](advice_retest.json) and [cluster-level statistics](advice_retest_stats.json) can be verified using python advice_retest_results.py advice_retest.json --check advice_retest_stats.json. A single question shared by eight multi-preference profiles contributes 44 of 104 positions. The two generations of optional support score 42 and 13 on those positions. The remaining 60 positions go from 53 to 51. See the separate partial-plan experiment for the intervention.
