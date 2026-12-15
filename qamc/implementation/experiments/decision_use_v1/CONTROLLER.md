# Who needs to see a preference?

A personal agent can use a record to decide that a draft deserves a second look. The person rewriting the draft may need different information. A writer settling a personal constraint needs the relevant fact. A writer checking a claim can reason from the task and draft alone.

[The controller](assignment_controller.py) takes a request, personal records and the response state from the frozen policy. `plan` selects the writer input. `review` can authorize one additional edit of a general draft. `answer` composes both for new draws. Nothing in the choice reads reference roles, grader output or benchmark names. The caller uses distinct keys for receipts. All specialist and correspondence actions finish after the first decision. The general path checks personal grounding first and evaluates a potential judgment issue only when the first check does not apply.

| Operation | Information available | Contrast |
| --- | --- | --- |
| Reconsider an omitted preference | The prior reader order and the record's proposed use | Keep the initial decision |
| Compile advice | Evidence and linked permitted uses, with task and referent checks | Frozen writer input |
| Edit correspondence | Draft and compatible directions for the author | Shorten alone |
| Check a delegated request | The request plan if no record has an authorized use | Preserve the original composition |
| Revisit a draft | Restore verified evidence for a personal decision, or check a judgment without forwarding the private claim | Keep the draft, vary evidence visibility, vary specificity |

The existing [matched design](EDITOR_ACCESS.md) compares two endpoint policies. `simple` uses flat restored evidence and general checks. `specific` adds passage directions and a focused question. `base` omits this draft review. The controlled comparisons keep the original draft. Full-policy gains over the draft include a further call where permission was granted.

## Advice test fixed before review

Apply the same rules to all 600 advice presentations. [The runner](advice_access_run.py) checks all changed inputs and identifies 28 of the 52 general drafts that still need a decision. Reuse every unchanged answer and grade. Grade only new texts, never select a revision by grade. Report both modes across the original 600 presentations, clustering matched comparisons by the original question. Verify stability against the earlier candidate as well as the frozen policy.

Run `python -B advice_access_run.py ROOT OUT ASSETS` for the screen, then `--live` and `--replay --save FILE`. Locked policy `6fbf348ac70729d924f5d42a74a93b53cb91ddddda7da2eeb3fa4df70c4196ad`. Panel `84e8f51eeaa7ac3b8972d3be68ca09a0bc804e26c0d79859b29fb00556256ff9`.
