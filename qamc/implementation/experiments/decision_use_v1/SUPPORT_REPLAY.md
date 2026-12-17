# Sensitivity of the advice projection

Exploratory follow-up to the frozen 600 presentations and 72 constructed requests.
Hold the Qwen controller, readers, and proposed writer input fixed. Only consider
nonempty strict reductions of the proposed set. Keep the default visible set.
A proposed but removed record can be restored under either rule below.

* one_decisive requires both first roles to favor use and at least one to be decisive.
* both_use requires both first roles to favor use.

Restore the projected source and its original guidance together. Reuse identical
inputs and scores. Generate distinct changed inputs once with Qwen, then grade
by Qwen and GLM. Count whole-request gains and losses on the complete paired
panels. Resample by request. Unchanged inputs contribute zero to the difference.
These are follow-up policies informed by the observed failure pattern. The main
comparisons use the original policy.

The digest in support_replay.py fixes both sets of slots and their baseline
scores before dispatch. Run with a private archive root and no flag for the
input check, --live for missing calls, or --replay for verified export.
