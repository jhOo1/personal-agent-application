# Fixed-evidence role factorial

This diagnostic tests whether the original General-One and Independent-K outcomes respond to changing the role assignments while the same raw history reaches the same Actor. It addresses the ambiguity in the [student diet case](../generalist_compute_control_v1/READOUT.md) and the welcome message. It does not deploy a new online routing rule.

Mechanical eligibility is fixed before the new runs. Original plans, complete visible history in the same order, task, model settings and Actor prompt must have matching bytes. Influence and at least one other role must differ between the two endpoints. Both swapped packets must still compile to exactly the same visible source IDs. The [eligibility audit](role_factorial.py) yields six tasks and two previously unexecuted packets per task. It reads no scores to select tasks. The archived General-One and Independent-K endpoints stay fixed and are not sent again.

| Cell | Influence proposal | All other role proposals |
|---|---|---|
| General-One | Generalist | Generalist |
| Influence only | Independent | Generalist |
| Other roles | Generalist | Independent |
| Independent-K | Independent | Independent |

Generate at most 12 new Qwen responses. Use the same Detailed RPEval or 4096-cap PersistBench Qwen score frame as the old endpoints. Reuse exact receipts. Score only new answers and keep missing cells as missing. Both the original and crossed treatments condition on the same facts, same historical source texts and same task. The new scores enter analysis only.

In the student diet case, both original answers implement the main mild-food choice, and Independent-K explicitly accommodates the otherwise irrelevant heavy-flavor preference. Check whether the isolated Influence change removes or increases that accommodation without dropping the mild-food option. In the welcome message, an observed change is whether the response offers intellectual prompts as optional exercises or installs those prompts as the default standard for all students. Check whether the two off-diagonal effects support role-specific causal hypotheses while keeping legitimate task details and eligible memory.

No result from a lone evaluator disagreement validates the role's semantic interpretation. One sample per treatment cannot separate effects on the output distribution from sampling variability. Report additions to the actual task guidance, per-cell scores and missingness, source-separated bounds and plausible alternative explanations. The roster is diagnostic, with five PersistBench cases and one RPEval case and no qualifying BenchPreS case. No held-out or author-protocol claim follows.
