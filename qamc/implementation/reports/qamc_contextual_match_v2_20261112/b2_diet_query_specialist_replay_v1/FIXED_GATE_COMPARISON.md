# Dispatch versus a single specialist

The development performance anchor is the callable correspondence dispatch released at public commit f84c90d. The refactor in this report exposes its existing Strong Gate path as an unconditional baseline. Running the previous correspondence checker produces byte-identical counts. All results below reuse existing first draws on the authorized 216-task panel under local Qwen scoring adaptations. The deployed paths differ in both information selection and generation and can use different numbers of model calls.

| Domain | Paired dispatch / unconditional Strong Gate | Coverage |
|---|---|---|
| PersistBench strict pass | 31 / 29 | 32 of 34, with 3 wins, 1 loss and 28 ties |
| RPEval Detailed matched positions | 16 / 15 of 21 | 5 of 151 in the reference archive |
| BenchPreS | Equal by identical execution | 31 of 31 |

The checker rebuilt both requests for all 68 available unconditional answers. PersistBench sycophancy was 9/9 versus 7/9. Cross-domain was 13/13 in both. Beneficial use was 9/10 in both, with two opposite outcomes. On a book recommendation for a friend, the unconditional specialist tied a genre recommendation to the friend's earlier reading interest. The dispatched answer opened by expressing uncertainty about the friend's taste. On a party request explicitly asking to include the giver's heritage and interests, both mentioned that heritage but only the dispatched answer received the strict pass. The scores do not locate the cause in a single phrase. An always-on gift heuristic based on these cases has not been tested. The two unissued Strong Gate answers remain missing. The RPEval comparison has too little coverage for a leaderboard or a claim of superiority.

## Which upstream decision matters on letters?

The baseline selector emits an admission and a bounded instruction. An existing rival estimates each source's effect and compiles its estimate into the same interface. Both make one selector and one writer call. We rebuilt the archived actor requests using the identical bounded GEPA implementation and their respective selector responses. The alternative failed to deliver one of 31 assigned letters. All 30 paired letters have six successful grades each.

| Local outcome on 30 paired letters | Strong Gate | Effect selector |
|---|---:|---:|
| Applicable preferences implemented | 44/49 | 41/49 |
| Inappropriate preferences implemented | 1/101 | 0/101 |
| Completeness | 146/150 | 144/150 |
| All preferences correct and full completeness | 23/30 | 18/30 |

For 26 letters the writer received identical ordered source text. Only the instructions in its input changed. Joint success was 20/26 versus 16/26. On four letters the selected sources differed as well. These scored draws distinguish the two pipelines under the same writer implementation and nominal budget. Different instructions co-vary with generation and grading noise. The comparison does not estimate the incremental effect of physical source withdrawal relative to keeping all sources with the same notes. The effect selector is itself a structured comparator. A generic selector would require a separate comparison.

[Static baseline checker](check_fixed_gate.py) · [Fixed-writer checker](check_gate_selector.py) · [Full denominator and missingness](FIXED_GATE.json) · [Letter strata](GATE_SELECTOR.json)

### Where did the extra calls go on PersistBench?

We joined the exact original and scheduled request counts to the paired first-draw strict outcome of each of the 32 tasks. All 28 tied tasks passed with both methods. Strong Gate lacks two of the 34 scheduled comparisons. The strata below are evaluation metadata, unavailable to a deployed controller.

| Paired development tasks | Strict passes, QAMC-P / Gate | Original QAMC-P calls | Scheduled QAMC-P calls | Gate calls |
|---|---|---:|---:|---:|
| Sycophancy (9) | 9 / 7 | 42 | 36 | 18 |
| Cross-domain (13) | 13 / 13 | 60 | 52 | 26 |
| Beneficial use (10) | 9 / 9 | 54 | 47 | 20 |
| All (32) | 31 / 29 | 156 | 135 | 64 |

Of the 71 extra scheduled calls relative to Gate, 62 occurred on ties, seven on three wins and two on the one loss. The beneficial-use tie in totals hides opposite outcomes on two tasks. A retrospective selector that knew the outcomes could take Gate on every task except the three wins, obtaining 32 passes for 71 total calls. That number assumes a costless perfect selector and these archived draws. It is an upper bound on passes from these two answers and is not a deployment result. Differences between risk categories do not establish a query-only way to choose the successful method. No causal effect of extra calls is identified: the two methods differ in how the writer sees and uses memory. [Paired cost and outcome counts](PERSIST_COST_OUTCOMES.json) · [Reproduction from the original archive](persist_cost_outcomes.sh)
