# Which use can be withdrawn?

The same preference may support more than one decision. The agent can remove it from one of them while retaining it in the other. A global yes or no for that record cannot express this change. Separately, a review can authorize an edit that receives no personal record. The draft can still contain personal information.

## Execution

`authorized_action.answer` uses the existing plan and review readers. After each decision the adapter checks the request, draft, source identifiers and quotes. It materializes additional writer inputs from a task, an optional draft and accepted uses. A missing action preserves the incumbent. A general recheck uses only the task, draft and fixed instruction. For a letter, removing a source regenerates its style instructions. The adapter retains the prior system prompt for a decision plan. The check concerns the explicit fields controlled here, not inferred attributes or the privacy of the resulting text.

`restrict(S)` narrows the evidence to source set S. `withdraw(i,d)` removes the uses of record i at decision d. For a source used at d and e, keeping e while withdrawing d is impossible by changing S alone. A decision-specific use therefore carries information beyond binary selection.

## Replay on the three main panels

Run `python -B authorization_replay.py ROOT OUT ASSETS LETTERS` against the private receipts, as for controller_audit.py. The run is offline. The existing 3,070 draws yielded 1,755 additional writer inputs, including both initial writes and subsequent edits where applicable. All reconstructed requests match. These are call counts, not independent examples.

| Call | Requests | With explicit uses | Uses | Source removals that change the input | Unaffected removals |
| --- | ---: | ---: | ---: | ---: | ---: |
| General plan | 1,298 | 239 | 1,689 | 973 | 12,347 |
| Task-only delegated writing | 29 | 0 | 0 | 0 | 289 |
| Advice reconsideration | 34 | 34 | 124 | 34 | 0 |
| Letter editing | 234 | 234 | 585 | 585 | 702 |
| Restore facts | 27 | 27 | 56 | 56 | 236 |
| Recheck judgment | 133 | 0 | 0 | 0 | 1,392 |

Of the 273 decision plans carrying evidence, 211 use one source at multiple decisions, including 78 with different use instructions. We separately withdraw each of the 1,279 source-decision pairs involving such a shared record. In every case the set of exposed source identities is unchanged and only the targeted evidence entries disappear. These tests hold the inspection decision fixed. They measure representational control, not the accuracy effect of withdrawing evidence or the effect of showing indices to the model. See ASSIGN.md for that separate paired control and CONTROLLER.md for the editor substitutions.

Run `python -B -m unittest test_authorized_action` for small examples of each request type and the restrictions.
