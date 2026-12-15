# Can a draft supply a missing link?

The [direct-instruction comparison](ROLE_INSTRUCTION.md) suggests that a second reader can miss useful records even on items where both uses outrank omission. We test an extension using the existing passage review for personal decisions. This is an exploratory analysis on previously inspected inputs.

Include all single-record cases with the frozen reread order and no source in the second plan. The released study has eight such cases. The auxiliary study has five. This criterion uses no answer scores. A second look at the current draft can identify a choice that was missing from the plan. Use the existing participant review prompt, the same literal draft-span and source-ID checks and the same flat personal edit as in the personal revision experiment. The advice eligibility rule supplies the entry condition instead of the general planner's participant test. The proposed change cannot introduce a new source. Invalid and empty decisions keep the original. Do not change other answers.

On the eight released cases also test direct optional and decisive instructions, reusing the [two fixed instructions](role_instruction_run.py). The auxiliary cases already have both outputs. These are alternative policies with different numbers of reviewer calls. Report both cohorts separately, including unchanged answers, gains, losses, mean severity and underuse. Use the existing Qwen grader and preserve all initial grades. A test on these two cohorts cannot independently validate a new policy.

Frozen intervention `3d307514c0693738af080b7595b4c334aa82d0e424aa85ed191a5482bfbed92a`. Inputs `398d4e293028f418586592ae2a219e3cc97d2a83e4156a19a7875f3b6ce3caf6`. Run `python -B advice_review_run.py ROOT OUT ASSETS --live` followed by `--replay --save FILE`.
