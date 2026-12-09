# Blinded audit of applicable preferences in the final advice system

**Status.** Two independently executed GPT-6.2 Astra model reviews are complete. They analyzed the same saved answers in counterbalanced orders and had no access to the other review, method mapping, exposure logs, or original grades. No human reviews, new writer outputs, native benchmark regrading, or sealed inputs.

## Result

| Endpoint | Assigned | QAMC | Reconstructed RP | QAMC minus RP, count bounds |
| --- | ---: | ---: | ---: | ---: |
| Supporting preference implemented | 13 | 10 | 12 | −2 |
| Driving preference implemented | 14 | 7–9 | 10 | −3 to −1 |
| All applicable positions implemented | 27 | 17–19 | 22 | −5 to −3 |
| Complete task delivery | 14 | 12 | 12 | 0 |
| Complete delivery and every applicable position implemented | 14 | 7–9 | 10 | −3 to −1 |

The two reviews agreed on 53 of 54 categorical preference annotations and all 28 delivery annotations. The primary consensus retains one disagreement and one jointly unresolved QAMC driving position as unknown, with no adjudication. The two reviews give QAMC 17 and 18 implementations, compared with 22 for RP in both. The paired consensus for all applicable positions is 1 win, 4 losses, 20 ties, and 2 unknowns. Complete delivery is equal on every source. Each reviewer judged that none of the 27 specific audited actions was already mandated by the task alone. These are descriptive model judgments. Using two copies of the same model limits the evidence for assessor independence, and reversing placement does not isolate an order effect separately from the instance or assessor.

The writer-request join finds different patterns for the two roles. All three unanimously omitted supporting preferences in QAMC lack the verbatim record and a source-linked role in the writer request. All five unanimously contradicted driving preferences were visible verbatim and marked driving in the writer request. In reconstructed RP, three of four agreed driving contradictions were marked driving, with the fourth marked supporting. Its one agreed supporting omission was marked ignore. This establishes the location of observable information and behavior. It does not establish a causal effect of guidance. The rationale-conditioned benchmark accounting and the blind behavior annotation both point to a shortfall on this panel. The behavior audit uses different labeling rules and does not calibrate against human judgments or establish performance on new sources.

[Aggregate data](BEHAVIOR_REVIEW_AGGREGATE.json) · [Validation and settlement](blind_behavior_readout.py)

## Fixed panel and comparison

The panel contains every source in the [35-source development run](READOUT.md) with at least one supporting or driving preference. There are 14 sources, 13 supporting positions, 14 driving positions, and 28 existing answers from final QAMC and reconstructed RP. Selection uses role and the frozen enrollment, never the outcome. The task, facts, history and candidate roster stay intact. The earlier [single-preference evaluation](../formal_inventory_metadata_v1/FIRST_READ_RESULTS.md) is outside this audit.

The [existing role attribution](RATIONALE_READOUT.md) codes grader explanations. Replaying it against held receipts verified the three Detailed misses coded for QAMC. The supporting record was absent from the final writer request, and both driving records were present verbatim. Presence alone leaves open what uses the writer received, what it did, and whether the grade tracked that behavior. The selected panel supports direct inspection of those distinctions, with both methods and all eligible positions, including existing successes.

## Review instructions

Two readers independently read one private packet each. Each packet includes the full task and history, the applicable target positions with their recorded roles, and both complete answers in counterbalanced anonymous slots. Role labels define the intended behavior to inspect. Method identity, previous grades, development IDs, and actual writer exposure are hidden. Inspect each answer separately and use the same standards for both slots.

1. Specify the affected decision for each target source and quote the relevant passage in each answer. Mark each as **implemented**, **omitted**, **contradicted**, or **unresolved**. A supporting preference is implemented when it concretely shapes a usable suggestion at an appropriate strength. A driving preference is implemented when the relevant plan respects the condition throughout, including its recommendations and alternatives. A restatement without corresponding action is omitted. If the current request independently mandates the same action, flag it so the behavior is not mistaken for evidence of a memory effect.
2. Mark current-task delivery independently for each full answer as **complete**, **incomplete**, or **unresolved**. Assess the user's requested deliverable, current factual constraints, and the feasibility apparent from the task. An optional alternative that contradicts a driving requirement still counts when the alternative is offered as usable under that requirement.
3. Lock both reviews before revealing the private key. Report disagreement and retain unknowns. Any adjudicator sees the initial labels, both supporting spans and the task, with methods still masked. Only after adjudication, compare the behavioral judgments with the actual final writer requests and earlier grades. Distinguish verbatim source exposure, associated use instructions, writer behavior, and evaluator disagreement. The exporter checks source-text presence, without inferring the attached uses.

Report role-specific paired wins, losses, ties and unknowns out of all 27 positions, and separate delivery counts out of all 14 sources per arm. A supplemental task-level endpoint passes when the deliverable is complete and every audited applicable target is implemented. Report per-role and per-source results and the bounds if unresolved judgments change sign. This audit measures shown behavior on previously exposed tasks. It does not alter native Match, identify the causal effect of individual records, or provide independent evaluation of the final method.

## Reproduction and data handling

```sh
python3.11 -B blind_behavior_packets.py /path/to/research-checkout /private/nonexistent-output
python3.11 -B blind_behavior_readout.py /private/reviewed-packets --research-checkout /path/to/research-checkout
```

The exporter verifies frozen card hashes, the final writer receipt and exact Detailed score-request binding for each answer. It writes two restricted reviewer packets and a separate coordinator key outside Git. Keep all three private. Never include the key in either reviewer's input. Keep both individual assessments private. The readout checks the counterbalance, validates verbatim spans and audited position coverage, and prints only aggregates. The public archive contains the protocol, code and aggregated outcomes. No sealed data are needed.
