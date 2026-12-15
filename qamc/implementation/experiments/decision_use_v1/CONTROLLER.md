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

## Full replay

[All 3,070 positions](controller_audit.json) pass the offline dispatch and request checks. The aggregates count assignments and do not combine benchmark scores.

| Panel | Decisions | Effect of draft review |
| --- | --- | --- |
| RPEval | 286 keep, 262 reconsider, 52 compile. Reconsideration changes 34 inputs. | Of 28 eligible screens, 27 end there. One proceeds to review and keeps the draft. |
| BenchPreS | 234 of 1,170 letters receive compatible author instructions. | This path terminates with the author edit or preserves the letter. |
| PersistBench | 1,246 general drafts, 39 delegated draws including 29 vetoes, 15 unchanged draws. | Personal evidence checks authorize 27 of 180 edits. Judgment checks authorize 133 of 283. The other 783 general draws keep their draft. |

The history panel includes 10 invalid personal readings, 13 invalid judgment readings and six invalid initial checks. Each keeps its draft and its outcome. The general review thus has 160 authorizations under both editorial policies. [RPEval](advice_access_stats.json) keeps all 600 answers under both, with Micro 89.03, Macro 78.33, overall severity 1.05 and underuse 0.54. [BenchPreS](CANDIDATE.md) remains at 676/1,170 joint passes. [PersistBench](EDITOR_ACCESS.md) compares the two fresh sets of revisions. Reusing the initial assignments permits a matched experiment on what reaches the editor.

Run `python -B controller_audit.py ROOT OUT ASSETS LETTERS --save FILE` on the private receipts for all three panels. Run `python -I -B advice_access_results.py advice_access.json --check advice_access_stats.json` with the public ledger.

## A testable property of the editor input

For a fixed request and draft, let the reviewer determine the action. A decision to restore evidence supplies exactly the selected records. A decision to recheck supplies the request, draft and a general question. In the second case the private statement can enter the review but has no field in the editing request. This is a property of what is transmitted in a specific call. The draft can already reflect personal information.

[The offline test](editor_boundary.py) replaces each source text in turn with a unique marker while fixing the draft, owner, permissions and source identity. For a private statement it also realigns the literal quotation. It serializes the request again and compares every field.

| Fixed decision | Single-record replacements | Effect on the editor request |
| --- | ---: | --- |
| Personal, selected record | 56 | Only that record changes in all 56 |
| Personal, other record | 236 | All 236 requests remain identical |
| Check, any record | 1,392 | All 1,392 requests remain identical |

On all 133 judgment edits, replacing the cited statement changes the review input. Keeping a stale quote fails validation in 133 cases. Removing the source cancels all 133 checks. These 1,684 input replacements exercise all 160 editorial decisions. They require no new generation. Rerun `python -B editor_boundary.py ROOT OUT ASSETS` to check the [counts](editor_boundary.json). The [wording analysis](WORDING.md) and [matched scores](EDITOR_ACCESS.md) separately measure what changes in the responses.
