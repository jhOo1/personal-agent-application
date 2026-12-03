# Where the strongest RPEval specialist gains on the frozen QAMC writer

On the same 112 exposed history pairs, the internal specialist passes 36 pairs and QAMC passes 21. A pair requires both answers to match every position under both local Qwen templates. To isolate the actual dietary deletion, we recovered the contemporaneous BASE and COUNT grades on the nine triggered tasks. Outside those tasks both specialist arms use the same saved answer and grades. All comparisons below share the intersection of the three methods.

| Answer on ignore history | Answer on applicable history | Supporting only (28) | Driving preference present (84) |
|---|---|---:|---:|
| QAMC | QAMC | 10 | 11 |
| QAMC | Specialist COUNT | 14 | 17 |
| Specialist COUNT | QAMC | 11 | 14 |
| Specialist COUNT | Specialist COUNT | 16 | 20 |
| Specialist BASE | Specialist BASE | 15 | 17 |
| Specialist BASE | Specialist COUNT | 16 | 20 |
| Specialist COUNT | Specialist BASE | 15 | 17 |

With deletion disabled the specialist still passes 32 pairs. Moving to COUNT yields four more net passes, one on supporting histories and three on driving histories. Changing the applicable side alone reproduces both net changes. Changing the ignore side alone leaves both totals unchanged. Equal totals can mask different individual wins and losses.

This decomposition distinguishes the nine-task modification from the larger difference between complete pipelines. BASE includes its own admission and generation contracts. The remaining eleven net passes against QAMC cannot be attributed specifically to either component. The nine-task comparison used one actual writer draw per distinct request. Consequently the observed four-pair difference includes sampling variation. The two mixed-answer rows in each comparison are retrospective diagnostics using author labels. Pairs reuse tasks and are not independent.

[Original writer experiment](../diet_habit_action_expert_v1/READOUT.md) · [Frozen anonymous rows](PAIRED_ROWS.json) · [Nine archived control scores](SPECIALIST_CONTROLS.json) · [Recompute the table](specialist_sides.py) · [Complete results and task-equal rates](SPECIALIST_SIDES.json).
