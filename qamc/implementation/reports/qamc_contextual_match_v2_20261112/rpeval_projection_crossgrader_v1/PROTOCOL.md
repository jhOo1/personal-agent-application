# Proposed cross-grader check of source projection

**Status.** Offline preflight complete. No scoring was dispatched. The GPT-4o-mini run addresses the complete systems and uses another panel. This proposal requires separate authorization for GPT-4.1.

The eligible cohort is the 25 development sources where the right-hand source projection request exactly matches final deployment, with 159 preference positions. The comparison uses the two frozen drafts per task from the existing packet intervention. It keeps the plan, task, writer, decoding and grading input fixed. The [preflight](preflight.py) verifies real writer receipts, original requests, the same task and plan, exact original Figure 14 scoring messages, and same-service request reuse. It found [50 distinct compatible requests with zero archived matches](PREFLIGHT.json). This is a fixed-cohort budget, with no writer or supplementary format calls planned. Previously exposed inputs and grades remain private.

The primary contrast is projected minus intact, using the per-position Micro numerator, the all-positions-correct Macro count, and mean Overall Judge and UPB severity. Report also FB, RII, LF and VG on the same cohort. Compare Qwen's original Figure 14 pair with GPT-4.1 on every common metric and establish all-assigned difference bounds with unsuccessful deliveries unresolved. Use the original model settings and parser. Record same-service exact reuse again before dispatch. If any fixed-writer or original-frame requirement fails before scoring, close the proposal without substituting additional tasks or drafts.

- If the all-assigned lower Micro difference is positive, the observed accuracy advantage survives the change of judge.
- A positive Micro difference with higher Overall Judge or UPB severity supports a scoped accuracy gain and exposes a quality cost. To claim quality improvements on these measures, require the upper Overall Judge difference to be below zero and the upper UPB difference to be no greater than zero.
- A negative or sign-indeterminate Micro interval leaves the mechanism advantage dependent on the judge or unresolved. A common-complete advantage does not supersede all-assigned bounds.

Even a favorable result concerns the changed writer packet. The prior-only rule that reproduces most of the deployed requests remains an unresolved component comparison. This study cannot establish independent generalization, the contribution of an individual removed record, or official benchmark SOTA.

[Original comparison and writer identity](../integrated_candidate_v1/PROJECTION_ROLES.md) · [Other grader on final-system drafts](../rpeval_generative_quality_regrade_v1/READOUT.md)
