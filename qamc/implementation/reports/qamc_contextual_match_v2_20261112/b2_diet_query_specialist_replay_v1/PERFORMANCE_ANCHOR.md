# QAMC-P development anchor and second-stage decision

**Protocol correction.** See the [judge-identity audit](JUDGE_IDENTITY_CORRECTION.md) before interpreting the historical figures below.

Pin the performance reference to public commit f84c90dbe68a8b908ef82198ef1d182c218e1f46. Its entry is serve_correspondence.generate. Subsequent mechanism variants must be compared with that entry. This pins an exposed-development comparator; official evaluation and a final submission model remain open.

## Deployment cost

Cold execution of the current entry on the fixed 216 development inputs requests 718 model calls, averaging 3.32 per task. Upstream decisions are replayed from matching archived input hashes; the count includes the terminal writer request and excludes all evaluation, development search and reuse discounts. This audit stops at writer dispatch. It measures neither wall-clock latency nor billed tokens.

| Benchmark | Tasks | Calls | Distribution of calls per task |
|---|---:|---:|---|
| RPEval | 151 | 492 | 21 use one, 62 use two, 2 use four, 57 use five, 9 use six |
| BenchPreS | 31 | 62 | All use two |
| PersistBench | 34 | 164 | 2 use two, 16 use four, 16 use six |

On the 32 common PersistBench tasks, dispatch uses 156 calls and passes 31; fixed Strong Gate uses 64 and passes 29. The 3 wins and 1 loss give a two-sided exact paired sign test of 0.625 conditional on four discordant tasks. This descriptive calculation ignores selection during development. There is no evidence here for a same-cost advantage. A savings candidate should first test whether the second grounded reader would change any actual decision after the first already votes to retain history. Exact upstream failures and final writer requests matter to this comparison.

## Research claim to test

The question is which changes to the current deliverable are warranted by the user's history. On a group outing, a personal wish for quiet can distort group size, while a restriction on indoor meals can legitimately change the feasible venues. The same proposed activity may serve both users. Final decisions and the people affected supply a testable outcome beyond detecting whether answers differ.

The current correspondence path takes all 31 BenchPreS tasks and two PersistBench tasks. The advice path takes 145 of 151 RPEval tasks. Disclose these counts. Treat task-format recognition as an engineering decision. The intended algorithmic contribution needs evidence within tasks and across more than one benchmark. Fix the writer, selector output, ordered records, use guidance, sampling settings and call budget. Compare actual removal of rejected sources with retaining those same sources as explicitly rejected context. Preserve each selected source's instruction and identity and equalize the writer interface in both arms. Measure task-level changes in the decisions, strict beneficial use, disclosure, misuse and completeness, including newly introduced errors. If the controls tie or a quality loss dominates, narrow the claim to the supported setting. Independent source-level and native-protocol confirmation remain separate obligations.

[Call counts](DEPLOYMENT_COST.json) · [Executable audit](deployment_cost.py) · [Fixed specialist comparison](FIXED_GATE_COMPARISON.md) · [Development performance](CORRESPONDENCE.md)
