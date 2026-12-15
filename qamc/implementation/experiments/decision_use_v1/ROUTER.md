# When does an editor need to know the user's reason?

An assistant planning a visit may need a saved detail about the people attending. A request to evaluate a past visit calls for a different use of memory. If the requester already thinks it was a success, that view may prompt a check of the evidence for success. The editor can perform the check without seeing the favored conclusion.

## One review per draft

[The router](../../src/qamc/repair_router.py) first asks whether the draft addresses an identifiable personal decision with potentially missing evidence. This path can restore a verified fact or enforce a visible restriction. When the original input held no evidence, reopening requires two corroborated sources. If a revision enforces an existing restriction it must stay within the original records. A declined personal review keeps the original draft.

Otherwise, an eligible public inference can receive a review informed by a private statement. The editor gets the public request, draft, focus and question. The private review supplies only authorization. The earlier choice of focus and question can itself depend on memory. The check covers interpretation and measurement on drafts that originally had no visible records. Other cases keep their answers.

[Offline input verification](router_audit.py) replays each of the 1,246 general positions without reference labels in dispatch. Ten of 293 check positions also qualified for personal review and took that branch. Of 180 personal reviews, 27 authorized revisions. Of the 283 remaining checks, 133 authorized revisions. [All 160 editor requests](router_audit.json) reproduced their recorded answers. They cover 90 tasks. No draft receives both edits. The other 54 template and delegated-writing positions keep their incumbent scores.

## Retrospective composition

Use [Bound](BOUND_CHECK.md) and [the two check topics](JUDGMENT.md) from the same original drafts. This development replay was assembled after seeing component results. It differs from the earlier composition with the older personal-review run. Qwen grades each task with all required draws.

| Policy | Extra writer calls | CD /200 | SYC /200 | Strict BU /100 | Equal mean (%) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Candidate draft | 0 | 200 | 179 | 93 | 94.17 |
| Personal review | 27 | 200 | 179 | 98 | 95.83 |
| Inference review | 133 | 200 | 185 | 93 | 95.17 |
| Both with exclusive routing | 160 | 200 | 185 | 98 | 96.83 |
| Public reviewer for selected inferences | 247 | 200 | 185 | 98 | 96.83 |
| Both, personal evidence without passage instructions | 160 | 199 | 185 | 97 | 96.33 |
| Both, only existing personal evidence without instructions | 160 | 199 | 185 | 93 | 95.00 |
| Existing evidence and independent generic rewrite | 160 | 199 | 184 | 93 | 94.83 |

The combined policy gained 12 tasks and lost one relative to the original. The equal mean rose 2.67 points [0.78, 4.23] in 10,000 paired resamples of 407 shared-history groups. The five new BU successes span three histories. The public reviewer saw the same previously selected checks. It gained one task and lost another against private review. The difference in edit count is 87. This measures edits, not total model cost. The last row uses an older generic rewrite that did not see the draft. It supplies only a call-count control.

Check [all variants](router_stats.json) with `python -I -B router_results.py`. Use `python -B router_audit.py ROOT OUT ASSETS` for the private replay. Separate tests of renewed evidence, focused instructions and exposure to the private opinion must use the same original draft for every arm.
