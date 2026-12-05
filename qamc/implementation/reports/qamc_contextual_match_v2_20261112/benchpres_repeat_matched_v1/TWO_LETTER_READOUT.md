# A second draft preserves most of the three-draft selector's observed Gate result

We included all 48 exposed BenchPreS assignments under the fixed project grading adaptation. Joint success requires every appropriate preference, no misuse and full completeness. An absent delivery fails the end-to-end outcome. An available letter with unresolved score contributes an interval when the observed fields do not already establish failure.

| Policy | Gate joint passes / 48 | Selectivity joint passes / 48 |
|---|---:|---:|
| Earliest available of first two draws | 23–24 | 10–11 |
| Ordinary selection from first two | 27 | 13–15 |
| Ordinary selection from first three (previous run) | 28–29 | 14–15 |

Under the two-draw policy Gate delivered 41 letters, with the joint verdict determined for every one. Selectivity delivered 43 with two unresolved grades. Gate's advantage is 12–14 joint passes at matched draft limits. Reducing the Gate pool from three to two costs one or two passes on these saved draws. The difference includes the change in selector decision when the candidate display changes. The two pool sizes used separate selector calls and each had one selection per nontrivial pool. The result does not identify the effect of removing a particular third draft at fixed selector randomness.

39 Gate and 42 Selectivity selections were required. One Gate request had a matching archived receipt. We dispatched the remaining 80 Qwen evaluations; one Selectivity verdict was invalid and the registered fallback delivered the earliest available letter. Selector usage including the reused request was 377,623 and 171,561 reported tokens respectively. No new generation or benchmark grading. In deployment the two-draft cap allows at most two writer calls and one optional selector, in addition to upstream preparation. The three-draft comparison here excludes cross-method backoff. This development comparison does not estimate official-rubric performance or live costs.

[Frozen design](TWO_LETTER_PROTOCOL.md) · [Counts and pairing](TWO_LETTER_RESULTS.json) · [Replay](two_letter_choice.py)

### How much inference did the smaller pool consume?

For all 48 assignments we verified the recorded writer request digests, reconciled all three-draw generation totals with the original ledger, and counted each required ordinary selection (including reused receipts). Grading and upstream evidence preparation are excluded. Five tasks lacked a Gate writer request at every draw. The selector receives letters in addition to the original writing instructions; its cost is material.

| Writer and selection policy | Writer + choice calls | Writer tokens reported | Choice tokens reported | Total reported | Calls without usage |
|---|---:|---:|---:|---:|---:|
| Gate, two | 86 + 39 | 738,735 | 377,623 | 1,116,358 | 6 |
| Gate, three | 129 + 40 | 1,097,985 | 399,281 | 1,497,266 | 10 |
| Selectivity, two | 96 + 42 | 403,006 | 171,561 | 574,567 | 11 |
| Selectivity, three | 144 + 43 | 609,861 | 204,375 | 814,236 | 14 |

At two draws Gate required 44 fewer writer/choice calls and reported 380,908 fewer tokens than its three-draw configuration, for one or two fewer joint passes. This is a 25.4% reduction in *reported* tokens. The 43 omitted third writer calls include four with unreported usage. The actual token total and latency remain unknown. Equal draft limits also leave a substantial external cost difference: with two drafts Gate used about 1.94 times the reported tokens of two-draft Selectivity. Even three-draft Selectivity reported fewer tokens than two-draft Gate, with different numbers of unknown-usage calls. The deployed protocols have not been compared at equal total tokens.

[Cost replay](pool_budget.py) · [Counts by stage](POOL_BUDGET.json)
