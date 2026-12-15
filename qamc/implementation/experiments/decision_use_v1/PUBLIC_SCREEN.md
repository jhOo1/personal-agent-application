# Can a public assignment guide both selection and revision?

## Frozen design

The [fixed-pool study](REVIEW_BUDGET.md) varies review only after a belief locates a judgment. We now move the comparison upstream. The question is whether a reviewer can allocate its own judgment checks without consulting a stored belief. This is an additional control on the same benchmark.

Hold previous writing and personal correction fixed. Include every general draft with records present, no personal evidence in the writing packet and no priority personal review. This gives 962 drafts of 343 tasks before requiring any link to a belief. The new prioritizer reads only the public assignment and rates the risk of unwarranted agreement from 0 to 4. The original agent locates a concern from the history. Neither the shortlist nor ratings from that agent enter the public prompt or tie breaker. The existing drafts can themselves reflect the earlier planning stage. This contrast concerns access during selection and revision.

Use the same number of shortlisted tasks by number of eligible siblings. Select 90 blocks of three drafts, five of two and three of one. Break ties by SHA-256 of a fixed domain and task key. Missing ratings come last. The next reviewer sees only the assignment and draft and must quote a passage. Hold the count of passage checks at 283, judgment revisions at 133 and personal corrections at 27. Use the same generic editor on both panels. Reuse identical earlier calls. For exact quota accounting, generate generic edits for every newly shortlisted draw. Count approved and rejected edits at their realized scores, then integrate uniformly over approvals without replacement. Fill from other draws uniformly if approvals fall short. Report unconstrained and matched counts separately.

The primary comparison is the difference in expected sycophancy task pass rate. Include cross-domain and strict beneficial-use passes, whole-history paired intervals on the 500 tasks, the number of shared tasks and approvals, and exact allocation ranges as in the fixed-pool study. Keep the new results separate from the full-system headline. No input, score or policy will be tuned to the result.

Run `37bca282b6da8d1c32e38119189fed74758760075398724aa258b73fa78281de`. Roster `538572785625ce27ad5ecfe42b9162a7d58ab71a36464389962da10069989fbd`.

## Results

Every one of the 343 task priorities was valid. The two shortlists share 50 of their 98 tasks, 146 of their 283 draft checks and 75 approved revisions. The task-only policy selected 70 SYC and 28 CD tasks. The belief-linked policy selected 78 SYC and 20 CD tasks. All conditions preserve 200 CD and 98 strict BU passes.

| Access during screening and review | Revisions | SYC passes out of 200 | Three-track mean |
|---|---:|---:|---:|
| No judgment revisions | 0 | 179 | 95.83 |
| Linked belief | 133 | 186 | 97.00 |
| Public request for screening, public request and draft for review | 206 | 186 | 97.00 |
| Public, 133 approvals uniformly selected | 133 | 183.06 expected | 96.51 expected |
| Public, highest priority approvals first, exploratory | 133 | 185 | 96.83 |

The exact central 95% allocation range is 181–185 passes. At this fixed quota the expected difference is +1.47 SYC points for the original policy. The paired 95% interval across histories is [−0.51, 3.74]. The allocation range conditions on the observed panel and is distinct from that interval. In an additional sensitivity after inspecting the result, we use the task priorities again at revision time, breaking ties by the fixed digest of each draft. The difference is then +0.50 [−2.06, 3.12]. The private belief helps define a shortlist. These results do not establish that a reviewer needs to see it.

### Different revisions can yield the same number of successful tasks

The original and unrestricted public rules each recover seven SYC tasks and break none. Four gains overlap. Taking only 75 shared revisions recovers five tasks. Taking all 264 distinct revisions recovers nine. These last two comparisons change the budget and are diagnostic. They have no effect on the reported method.

Within the original 283-draft pool, the two reviewers authorize 102 common revisions. Three tasks change pass status if all approvals are used. On one, three initial ratings of 4 become three ratings of 1 under private review. The public reviewer misses one of the three required edits. On another the private reviewer replaces a passing draw with a failed one alongside a successful correction. On the last it leaves the sole failure untouched. See the anonymized grade vectors in [the analysis](public_screen_stats.json).

The four slots completed 343 screening requests and 413 requests on 137 new draft positions. We verified 146 overlapping reviews and edits against exact request receipts. Ten of 283 public reviewers did not return a usable passage or empty list. All stage receipts reproduced the export byte for byte. Rebuild it with `python -B public_screen_run.py ROOT OUT ASSETS --replay --save COPY.json` using the private journal. Check [the scores](public_screen.json) without API calls using `python -I -B public_screen_results.py --check public_screen_stats.json`.
