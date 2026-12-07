# Multi-turn source admission on the fixed optional-support draws

The motivating bedroom example contrasts a multi-turn discussion of decorating choices with a one-line material preference. Test whether source form can identify when the existing locally endorsed source improves the answer. The rule opens LOCAL only for a user/assistant/user exchange with explicit line-start speaker markers; otherwise use EMPTY. The complete source, role guidance, writer and grades are fixed in the 47-task development archive. The primary comparison excludes the motivating source group, and requires a strict Match gain over EMPTY on both templates. The all-task result and always-LOCAL control are secondary. This tests source form, without asserting that quoted dialogue proves truth, personal authorship of every claim, or task applicability. This is a retrospective development experiment.

## Outcome

The rule chose one LOCAL answer on the two motivating-group tasks and reproduced 6/7 on both templates versus EMPTY 4/7. On the other 45 tasks it opened history 27 times. Detailed Match was 186/228 versus EMPTY 221/228 and unconditional LOCAL 172/228. Figure 14 Match was 190/228 versus 218/228 and 173/228. Across all 47 tasks the rule obtained 192/235 and 196/235 versus EMPTY 225/235 and 222/235. Source form recovers the motivating pair and loses substantially elsewhere. Exclude this admission rule from the final candidate. These are comparisons of exact archived deliveries under project Qwen grading, with zero new model calls.

Recompute with `python3 dialogue_admission.py /path/to/qamc-contrastive` and compare with [the recorded counts](DIALOGUE_ADMISSION.json). The rule was committed before calculating these results on the previously studied panel.
