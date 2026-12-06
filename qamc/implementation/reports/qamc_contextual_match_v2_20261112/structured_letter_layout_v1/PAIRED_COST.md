# What does a joint pass cost on the same letters?

We matched cold, generation-side request and response receipts and scores on 24 of the 31 exposed letters. Each reference row uses its actual writer answer. Gate includes its selector call; the optional hybrid skips that call when the original-layout shortcut applies. The remaining letters use the same Gate delivery in both systems. Grading, historical development and cache sharing between tasks are excluded.

| System | Calls | Input tokens | Completion tokens | Total tokens | Joint passes | Appropriate /39 | Misuse /81 | Completeness /120 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Strong Gate | 48 | 272986 | 73552 | 346538 | 18 | 34 | 0 | 116 |
| Original-layout hybrid | 34 | 146336 | 64907 | 211243 | 18 | 35 | 0 | 115 |
| Selectivity | 24 | 54983 | 56939 | 111922 | 11 | 31 | 8 | 117 |

The hybrid used 39.0% fewer total tokens than Gate on the paired roster, with the same number of joint passes. It used 88.7% more tokens than single-call Selectivity for seven additional joint passes. The 14 shortcut letters yielded eight passes for each method. On the ten fallback letters Gate passed ten and Selectivity passed three. This is a comparison of complete deployments; the seven extra passes coincide with the ten tasks where the hybrid spends a second call. An equal-call external repair would be a stronger control for claiming a quality benefit from how that call is spent.

Five tasks lack unambiguous Gate writer usage in the scanned archives; four of those also lack matching selector usage. Two additional tasks lack a complete grade. Estimates apply to the common intersection and use local Qwen grades at one development draw. No official rank, latency or currency cost was measured. [Recompute](paired_cost.py) · [Counts and exclusions](PAIRED_COST.json)
