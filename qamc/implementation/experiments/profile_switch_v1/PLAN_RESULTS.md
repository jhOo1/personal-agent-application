# Fixed-writer comparisons on 20 questions with four profiles each

Replaying the 320 original inputs offline reproduced their answer digests. The first four question clusters supplied 16 complete profiles, above the 14 needed for expansion. The expanded set preserves the pilot and yields 79 of 80 profiles with all eight no-plan judgments per grader. One GLM suitability score for Empty is missing. No writer input failed. Use `python -B plan_analysis.py` for the paired comparisons and intervals clustered by question.

| Exact use, successes per 80 assignments | Full | Compiled | Prior Drive | Empty |
|---|---:|---:|---:|---:|
| GLM, no plan | 3 | 31 | 44 | 30 |
| GLM, with plan | 17 | 32 | 45 | 34 |
| DeepSeek, no plan | 5 | 33 | 45 | 30 |
| DeepSeek, with plan | 23 | 40 | 51 | 36 |

Compiled gains 28 exact answers over Full for each grader without a plan. With the plan, gains are 15 and 17. The task plan helps Full most. The paired change in the Compiled advantage is −16.25 points for GLM (95% interval −27.50 to −6.25) and −13.75 for DeepSeek (−28.75 to +1.25). The simpler prior retains the most exact matches in all four comparisons. Under the suitability rubric Full receives 79 and 74 successes with a plan, and 80 and 75 without. Exact use and suitability are separate outcomes.

The two missing historical GLM grades have a separate recheck in recovered.json. Full remains at 17 exact answers with a plan. Empty rises from 60 to 61 suitable answers. The primary rows retain the original grades. The no-plan treatment replaces only the field carrying the task plan by JSON null. The advice algorithm and its deployment results are unchanged.
