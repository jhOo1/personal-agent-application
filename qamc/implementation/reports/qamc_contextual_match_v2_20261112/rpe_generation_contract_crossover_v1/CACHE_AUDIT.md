# Figure 17 generation contract cache audit

The prior full RP-Reasoner reconstruction passes the inferred A/B/C policy and complete ordered sources to the project's common Actor in a JSON packet. QAMC previously tested the paper's Figure 17 generator prose with two different Appendix C estimator configurations on an exposed 24-task panel. Neither of those facts establishes that Figure 17 has been compared with the common Actor while freezing the same upstream policy on the 96-task scorer bridge.

We reconstructed Figure 17 requests from the 96 common-Actor request records. Every archived request hash matched. Every case has multiple original sources aligned with the predicted policy and no auxiliary task facts or context. The new full-history requests keep original source text, order, query, predicted policy, alias, temperature, output cap and transport parameters. The matching empty-history control uses an empty list and no intents. It is an experimental control, as the figure describes a policy-conditioned generator.

| Quantity | Verified |
|---|---:|
| Already exposed cases in the existing scorer bridge | 96 |
| Logical full and empty Figure 17 generation cells | 192 |
| Distinct request bodies after exact within-panel deduplication | 143 |
| Exact successful and same-service archived Figure 17 request bodies | 4 |
| Remaining distinct bodies provisional against these two archives | 139 |

Each older appendix roster overlaps on 8 task IDs. Three exact successful request bodies came from the zero-example adaptation and one from the per-persona variant. Matching a UID alone is insufficient because changing the estimators can change the generator's policy string. No unknown request was counted as a success. The audit searched the two original appendix generation archives. Search other known receipt stores for exact hashes before any new dispatch.

Reproduction in the original checkout, with the private receipts and the existing environment restored:

```sh
PYTHONPATH=src:. python reports/qamc_contextual_match_v2_20261112/rpe_generation_contract_crossover_v1/audit_cache.py
```

There were no model requests in this audit. It defines input and cache eligibility for the next comparison. Compare the two generator contracts using both frozen grader contracts and preserve the existing no-history control. Compute IPE-C from the observed endpoint it would expose using the already frozen route. Evaluate correctness of the actual delivered recommendations separately. The next comparison must still be evaluated before claiming a performance gain. Figure 17 is an appendix-based adaptation, with historical examples and exact author deployment unavailable.

[Audit output](CACHE_AUDIT.json) · Archived appendix study: the original checkout’s matching `rpr_appendix_per_persona_v2/RESULTS.md` · [Frozen 96-task scorer bridge](../rpe_figure14_grouped_bridge_v1/READOUT.md)
