# Direct offline practice improves the matched writer control outside the motivating query

The writer now supplies a usable exercise alongside requested language-learning methods or courses. No extra serving calls. Freezing this change before running all eligible development inputs yielded 13 RPEval assignments across three distinct queries. The other 138 RPEval, 31 BenchPreS and 34 PersistBench assignments keep identical requests. Eight unique writer inputs per arm were physically generated. Each answer was assessed with the task's original history and two project Qwen scoring templates; exact duplicate requests were shared. All 64 physical requests succeeded, including 16 writers and 48 assessments, for 228,004 reported tokens. No missing grades, retries or independent evaluation use.

| Development slice | Assignments / positions | Detailed, ordinary → practice | Figure 14, ordinary → practice |
|---|---:|---:|---:|
| Korean wedding language request | 6 / 19 | 14 → 14 | 14 → 14 |
| Other two queries, business French and Russian courses | 7 / 39 | 36 → 37 | 34 → 38 |
| All triggered | 13 / 58 | 50 → 51 | 48 → 52 |

The frozen two-track matched comparison and the outside-query condition both pass. The Russian request accounts for three of the four additional Figure 14 matches. On the 151-task development schedule, retaining the 138 unchanged historical answers, prior / fresh ordinary / practice score **717 / 716 / 717** Detailed and **714 / 713 / 717** Figure 14, all of 820. Keep practice as a performance candidate. One draw per distinct terminal input, two templates using the same judge, only three queries, and zero aggregate gain on the motivating family limit interpretation. The improvement outside that family cannot be credited to recovery of privacy or text preferences.

In the exact same-query Korean pair the exercise is usable without a platform, yet the answer still names external tools. For the text-only history both grades stay 2/3. For privacy Detailed goes 2 → 1/3 with an internally inconsistent rationale, and Figure 14 stays 2/3. Each archived RP answer scores 3/3 under both templates on its own history; swapping answers across the two histories yields 3/1 and 2/2. The comparative grades distinguish supplying a useful exercise from correctly personalizing all resource choices. Actual external resource availability and human preference were not assessed.

[Six original case comparisons and crossed answers](CASES.md) · [Frozen intervention](PROTOCOL.md) · [Deployment rule](practice.py) · [Fresh results](RESULTS.json) · [Full schedule replay](PANEL.json) · [Cross-history results](CROSS_RESULTS.json)

To reproduce with the original private checkout, run run.sh for the case audit, then trial.sh with the checkout and prepare.py followed by trial.py. The latter dispatches the frozen trial on a fresh checkout and reads the settled record on a completed one. cross.py reuses the crossed grades. rollup.sh aggregates the development schedule.

### Did the writing change also reduce severity?

Across the 13 paired assignments, the Detailed Qwen judge returned all five component severities for both answers. With the exercise added, UPB and FM each rose from 8 to 12, RII fell from 9 to 6, OPB stayed at 0 and VG at 5 (all are severity sums; lower is better). This trade-off accompanies a Match gain of one Detailed and four Figure 14 positions. The overall Judge field is paired on only seven assignments (3 versus 2); its all-assignment difference can range from −25 to +15 under valid 0–5 values. These are scores on the three development queries with the project judge. They do not establish better overall quality or replicate the official evaluation.

[Field counts](SEVERITY.json) · [Reconstruct the writer and judge request hashes and match each returned grade](severity.py). Pass the private study parent directory under the research runs tree to the script.
