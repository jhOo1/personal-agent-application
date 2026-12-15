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
