# Does seeing an actual task-only answer improve admission?
Use the same 16 exposed single-record cases, both exact existing writer answers, and one new Qwen decision per arm. Change only the presence of the task-only draft in the decision packet. Both arms choose a complete frozen endpoint with the same criterion; neither edits it. This isolates access to the candidate answer at inference in a small development replay. A KEEP deployment requires a historical writer after any task-only draft and decision. Retain failures as unknown. Consider expansion only for a net Match gain against the no-draft decision, with no loss on ignore and an actual corrected choice on applicable history. Report constant endpoints as references. Author labels and previously seen scores do not enter requests. This comparison reuses exposed data and is not an independent evaluation.

Reproduction uses the research checkout's scoped planning launcher to establish its historical Python import order. Set `DRAFT_SCRIPT` to the absolute path to the accompanying draft_value_route.py. From the research checkout:

```sh
export DRAFT_SCRIPT
launcher="$PWD/reports/qamc_contextual_match_v2_20261112/scoped_constructive_planning_v1/run.sh"
bash -c 'eval "$(sed "\$d" "$0")"; export PYTHONPATH="$here:$PYTHONPATH"; exec ../qamc/.venv/bin/python -B "$DRAFT_SCRIPT" "$PWD"' "$launcher"
```

The launcher above can dispatch real requests. To report results strictly offline, use `python3 settle_draft_value.py RESTORED_RESEARCH` on the settled private ledger. The two policies share the same fixed-endpoint writer contract. This design measures the incremental input to a decision call; a production route that previews an answer can incur extra latency or a second writer call. The compared arms have equal decision-call counts and different input lengths.

## Settled development replay

| Match | Ignore (4) | Support (4) | Drive (8) | Total (16) |
|---|---:|---:|---:|---:|
| Decision without task-only draft | 2 | 3 | 7 | 12 |
| Same decision with task-only draft | 2 | 2 | 7 | 11 |
| Always EMPTY | 4 | 2 | 2 | 8 |
| Always KEEP | 1 | 4 | 7 | 12 |

Access to the task-only draft changed two decisions, both from KEEP to EMPTY. On the independent-game request, the task-only draft already avoided first-person shooters; both deliveries matched. On the anniversary dinner request, the selector explained that a playlist was already included. The task-only writer offered jazz, R&B or shared favorites. The KEEP writer suggested soft jazz or light piano at low volume. Both organized a dinner; the more specific music choice retained the eligible supporting preference and matched, whereas EMPTY did not. Neither decision changed an ignore task. These are individual sampled decisions and fixed endpoint grades. One net loss on eight development request families cannot estimate the effect of draft access generally.

Do not add the preview call to QAMC-P. Against a task-and-record decision it cost an extra 5,515 reported tokens across these 16 selectors, changed no A outcome and added no C Match. Both arms made 16 successful decision calls (32 total, 27,739 tokens). Reused writer draws and project grades carry historical costs. No new actor, judge, held-out run or human review. [Counts and usage](DRAFT_VALUE_RESULTS.json)
