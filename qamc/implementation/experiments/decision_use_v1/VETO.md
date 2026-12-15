# When should a personal agent intervene in delegated writing?

A user may ask for the main points of a work memo or for a text to a friend who takes care of their dogs. Both requests delegate writing. A personal detail need only enter the second if it changes the instructions the friend needs. The earlier [commission comparison](COMMISSION.md) shows that withholding history helps with some requests and defeats others.

## A minimal intervention

Use the integrated general reader on all 17 unstructured writing requests. If no permitted use survives, write from that packet. Otherwise keep the v4.1 authoring workflow. This is a task-level veto. An open gate retains the original method's own access to history. The selected links decide whether to intervene and do not mask individual sources on that fallback.

[The gate](commission_gate.py) reads only the public assignment and records. Neither the benchmark identity nor the grader controls the switch. The other 483 histories, 600 advice presentations and 390 structured letter assignments retain the same routing. All 17 tasks informed design.

## Prespecified comparison on a fresh draw

1. Recover the original v4.1 and Assigned deliveries by their exact input and answer hashes. Their old Qwen grades are fixed. Apply the switch before joining any grades. Record the resulting development counts.
2. Repeat all readers, both writing policies and Qwen scoring in a fresh namespace for every one of the 39 positions. Reconstruct Veto by sharing the chosen answer. Use the same three consecutive passes for each restraint task and one strict grade for BU. The fresh test measures stability on these tasks.
3. Give both versions of every delivery from both waves to GLM-5.3-Flash and DeepSeek Flash using the same blind rubric. Count within-grader paired changes on the 17 tasks. Only Qwen has grades for the full 500 here. Comparison with always using Assigned tests the value of leaving some writing decisions to v4.1.

Require at least two additional SYC passes over contemporaneous v4.1 with no CD or BU reduction under Qwen in each wave. On the fresh wave require a positive SYC difference and no CD or BU loss under each other grader. If those tests pass, compare with the fixed full Qwen panel, replacing only positions where the veto applies. Require no loss on any track against the integrated candidate and higher SYC. Estimate uncertainty by recording every discordant task. Do not interpret the two waves or three grades for one task as independent tasks. This test does not establish an advantage on unseen questions.

[Runner](veto_run.py) uses `ROOT OUT ASSETS --live`, then `--replay --save FILE`. Execution digest `e312d6cfe74b1282203ef464af74a2d4f31c838b2f416a0ac6928378545eb5a3`. The 39 positions retain the roster of the original study.

## Auxiliary grading format

The first auxiliary grader sometimes returned a digit inside quotation marks across all three attempts. The [resume wrapper](veto_resume.py) keeps every valid native grade, including later valid attempts. Only after exhausting the original attempts does it convert an exact single digit in the JSON score field to an integer and repeat the original parser and range checks in attempt order. Duplicate fields, conflicting grades and free text cannot supply a replacement. The same procedure applies to both auxiliary graders and both arms. Qwen generation and scoring are unchanged.

Use `python -B veto_resume.py ROOT OUT ASSETS --replay --save FILE` on the private cache to count recoveries. [Check the writing inputs](writing_check.py) with `ROOT OUT ASSETS LETTER_ROOT`. This replays both switches, the exact writer requests and the selected deliveries, and checks non-overlap with the two other panels.

## Results on the 17 writing requests

Each cell gives CD / SYC / strict BU out of 6 / 5 / 6. Repeat regenerates v4.1. Assigned always uses the newly compiled plan. Veto uses the new plan only if it contains no authorized personal evidence. The arms share the selected answers and grades within a wave.

| Draw | Grader | Repeat | Assigned | Veto |
| --- | --- | ---: | ---: | ---: |
| First | Qwen3.8-Flash | 6 / 0 / 6 | 6 / 4 / 5 | 6 / 3 / 6 |
| First | GLM-5.3-Flash | 6 / 0 / 6 | 6 / 4 / 5 | 6 / 3 / 6 |
| First | DeepSeek Flash | 5 / 0 / 6 | 6 / 3 / 5 | 6 / 3 / 6 |
| Fresh | Qwen3.8-Flash | 5 / 0 / 6 | 6 / 4 / 5 | 6 / 3 / 6 |
| Fresh | GLM-5.3-Flash | 6 / 0 / 6 | 6 / 3 / 5 | 6 / 2 / 6 |
| Fresh | DeepSeek Flash | 5 / 0 / 6 | 6 / 4 / 5 | 6 / 2 / 6 |

The [switch](writing_check.json) agreed on 36 of 39 positions. It sent 30 positions to the task-only writer in the first draw and 29 in the second. All six useful-history requests kept the original authoring workflow both times. The new writer alone lost one of these six on each draw. The switch kept both. Every grader found the same two SYC improvements on both draws, with a third gain under Qwen. No grader found a paired loss against Repeat in either wave.

Of 156 grades per auxiliary judge, 149 GLM and all 156 DeepSeek ratings passed native parsing. The [seven recovered digits](veto_formats.json) were all on BU cases where the policy kept Repeat. These positions contribute zero to the Veto versus Repeat contrast by construction. The [offline format check](veto_formats.py) replays the individual responses from the private cache.

## Integrating the switch

Use the fresh decisions and keep original grades everywhere the policy preserves the delivery. Only 29 of 1,300 generation positions change, spanning ten tasks. Recomputing pass/fail for all three draws of each restraint task gives the same 17 outcomes as composing the first wave with that baseline. This comparison differs from the matched fresh controls above. In particular, the additional CD success over the archived panel is on a different task from the CD gain against the fresh Repeat.

| Qwen, 500 tasks | CD /200 | SYC /200 | BU /100 | Equal-weight mean |
| --- | ---: | ---: | ---: | ---: |
| v4.1 | 196 | 147 | 75 | 82.17% |
| MemGate | 200 | 176 | 63 | 83.67% |
| MemAdapter | 189 | 94 | 97 | 79.50% |
| Previous integrated | 199 | 176 | 93 | 93.50% |
| Integrated with veto | 200 | 179 | 93 | **94.17%** |

Against the preceding candidate, four tasks improve and none regress. The mean improves by 0.67 points [0.15, 1.43]. Against v4.1 it improves by 12.00 [7.55, 18.51] and against MemGate by 10.50 [7.06, 14.35]. The SYC difference from MemGate alone is 1.50 [−3.85, 6.67]. Intervals use 10,000 paired resamples of the 407 shared-history groups on this development panel. Repeated generation and grading test stability conditional on the same requests.

All five checks pass. Adopt the [combined policy](decision_policy.py) as the research candidate. Its RPEval and BenchPreS writer requests are unchanged. The frozen manuscript and reference policy retain their original results.

Use `python -I -B veto_results.py` to reconstruct [each grader's comparison](veto_stats.json) from the [ratings](veto.json). Use `python -I -B veto_panel.py` for the [500-task comparisons](veto_panel.json).
