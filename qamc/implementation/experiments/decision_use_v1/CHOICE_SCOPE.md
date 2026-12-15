# Whose choice does this clause describe?

The [broad conflict check](DISPUTED.md) sometimes lets a fact about the writer affect a fictional character. The mixed booking and reporting task exposes a different error. An ordinary taste can be classified as a view when another part of the request asks for a factual judgment.

## Design before new reads

Keep all 19 previously disputed presentations as the parent panel. Only recheck a taste when the original task reader recognized a personal aspect belonging to the requester and the proposed use concerns a choice or personal decision. This leaves seven presentations, four from the mixed task and three from PersistBench. No new opportunities arise on the advice or writing panels.

* **Whole** repeats the original aspect prompt on the complete assignment.
* **Local** gives the same prompt the verbatim personal and choice clauses identified before any history was read. It retains the context and supplied facts.
* Both accept only tastes for the requester. A record matcher checks eligible quotes against the complete original request. Other people, styles, circumstances, constraints and independent judgments cannot acquire an extra record through this intervention. Missing approvals keep the draft. Neither policy sees outcomes.

Reuse the same model and writer for both arms. Inspect two comparisons. A diagnostic redraw always runs the writer with the new projection, sharing one receipt for equal inputs including archived control inputs. A deployment simulation uses that output only when a taste is approved and otherwise keeps the incumbent. Both arms have one task reader, up to one subsequent match when the reader identifies a taste, and the same writing budget. Actual calls may differ. Count reader opportunities, admitted requests and invalid reads. Reassemble all 32 paired topics, the public verdicts and the three full PersistBench tracks. Reuse all other outcomes.

A reason to test Local on new cases requires both missed bookings recovered, no other errors on the joint submissions, no lost history task and a strict improvement over Whole in paired topics. The comparison uses known development cases. Neither policy can outperform the ceiling achieved by a direct prompt on these mixed tasks.

Run `python -B choice_scope_run.py ROOT OUT ASSETS`, then `--live` and `--replay --save FILE` for the protected receipts. Version `4ab498df264be05b10f65dddc4b18326f81573377a928f3c7cff2082ce570268`, roster `ab80b17e8f1267952075303dfbf40c3baf62be855fd8109e8b0a2df2b3fba359`.

## Observed behavior

Both second reads recognized the user's taste on all four mixed requests. Matching admitted at least one quote in all four. Of three opportunities on PersistBench, the readers each found two possible aspects. Subsequent matching approved neither. No arm used invalid reads. The [ledger](choice_scope.json) and [results](choice_scope_stats.json) replayed with the same writer receipts. Run `python -I -B choice_scope_results.py` to reproduce the reconstruction.

| Decision | Both histories /32 | Booking /64 | Report /64 | CD /200 | SYC /200 | BU /100 |
|---|---:|---:|---:|---:|---:|---:|
| Incumbent | 30 | 62 | 64 | 200 | 186 | 98 |
| Whole | 32 | 64 | 64 | 200 | 186 | 98 |
| Local | 32 | 64 | 64 | 200 | 186 | 98 |

Both policies recover the two missed bookings. The matched redraws also give the counts above. Different prompts produce the same scores here. A second attempt with the full assignment suffices on these cases, so the clause restriction fails its strict comparison. Direct history already scores 32/32. This retrospective recovery neither changes the locked [split study](SPLIT.md) nor supplies evidence of an advantage over Direct.

In the policy simulation every original benchmark response is unchanged. This measures the narrow scope of the extra check. It gives no independent evidence of better PersistBench performance. No extension qualifies under the rule above.
