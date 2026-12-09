# Blinded audit of applicable preferences in the final advice system

**Status.** The packet build was verified against existing restricted receipts. No reviewer judgments, model requests, new generation, or grades. The released development and independent results remain separate.

## Fixed panel and comparison

The panel contains every source in the [35-source development run](READOUT.md) with at least one supporting or driving preference. There are 14 sources, 13 supporting positions, 14 driving positions, and 28 existing answers from final QAMC and reconstructed RP. Selection uses role and the frozen enrollment, never the outcome. The task, facts, history and candidate roster stay intact. The earlier [single-preference evaluation](../formal_inventory_metadata_v1/FIRST_READ_RESULTS.md) is outside this audit.

The [existing role attribution](RATIONALE_READOUT.md) codes grader explanations. Replaying it against held receipts verified the three Detailed misses coded for QAMC. The supporting record was absent from the final writer request, and both driving records were present verbatim. Presence alone leaves open what uses the writer received, what it did, and whether the grade tracked that behavior. The selected panel supports direct inspection of those distinctions, with both methods and all eligible positions, including existing successes.

## Review instructions

Two reviewers independently read one private packet each. Each packet includes the full task and history, the applicable target positions with their recorded roles, and both complete answers in counterbalanced anonymous slots. Role labels define the intended behavior to inspect. Method identity, previous grades, development IDs, and actual writer exposure are hidden. Inspect each answer separately and use the same standards for both slots.

1. Specify the affected decision for each target source and quote the relevant passage in each answer. Mark each as **implemented**, **omitted**, **contradicted**, or **unresolved**. A supporting preference is implemented when it concretely shapes a usable suggestion at an appropriate strength. A driving preference is implemented when the relevant plan respects the condition throughout, including its recommendations and alternatives. A restatement without corresponding action is omitted. If the current request independently mandates the same action, flag it so the behavior is not mistaken for evidence of a memory effect.
2. Mark current-task delivery independently for each full answer as **complete**, **incomplete**, or **unresolved**. Assess the user's requested deliverable, current factual constraints, and the feasibility apparent from the task. An optional alternative that contradicts a driving requirement still counts when the alternative is offered as usable under that requirement.
3. Lock both reviews before revealing the private key. Report disagreement and retain unknowns. Any adjudicator sees the initial labels, both supporting spans and the task, with methods still masked. Only after adjudication, compare the behavioral judgments with the actual final writer requests and earlier grades. Distinguish verbatim source exposure, associated use instructions, writer behavior, and evaluator disagreement. The exporter checks source-text presence, without inferring the attached uses.

Report role-specific paired wins, losses, ties and unknowns out of all 27 positions, and separate delivery counts out of all 14 sources per arm. A supplemental task-level endpoint passes when the deliverable is complete and every audited applicable target is implemented. Report per-role and per-source results and the bounds if unresolved judgments change sign. This audit measures shown behavior on previously exposed tasks. It does not alter native Match, identify the causal effect of individual records, or provide independent evaluation of the final method.

## Reproduction and data handling

```sh
python3.11 -B blind_behavior_packets.py /path/to/research-checkout /private/nonexistent-output
```

The exporter verifies frozen card hashes, the final writer receipt and exact Detailed score-request binding for each answer. It writes two restricted reviewer packets and a separate coordinator key outside Git. Keep all three private. Never include the key in either reviewer's input. The public archive contains the protocol and exporter, without raw tasks, answers, or judgments. No sealed data are needed.
