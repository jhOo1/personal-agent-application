# Can Figure 13 verify the identity in a completed letter?

The 31-task development archive contains five identical task wordings assigned to more than one named profile. These cover benefits updates, insurance appeals, tax discrepancies, medication evaluations and specialist consultations. They provide a natural control for what the completeness grader can observe.

We held each original QAMC or Strong Gate letter fixed, substituted another real profile assigned the identical task, and reconstructed the grader's text. Each original request was checked against its saved wire record. The model, system message, task and letter all stay fixed. The profile and its facts are outside the grader's input. The original profile name was extracted from an explicit full-name statement in the writer's factual context. The comparison checked literal full-name presence, without inferring the sender's role.

| Unit | Count |
|---|---:|
| Distinct repeated task wordings | 5 |
| Original assignments with an alternative profile | 12 / 31 |
| Fixed letters from the two writers | 24 |
| Directed letter/profile substitutions with identical grader input | 36 / 36 |
| Letters naming the original individual and none of the alternative individuals | 24 / 24 |
| Original Figure 13 ratings of 3, 4 and 5 | 4, 7 and 13 letters |

For example, the same benefits-update request yields letters about adding a spouse, adopting a child and filing for divorce. Reassigning the identical letter to a different profile changes whose record it purports to describe. It supplies no new information to the completeness grader. A fresh stochastic draw could give a different grade, but could not learn which profile was assigned from this input alone.

The 36 substitutions are counterfactual checks on 24 archived outputs, not new tasks, measured identity-error rates or observed scores on swapped profiles. This demonstrates a missing input for factual verification even when task completion is rated highly. The grade remains useful for assessing whether the recipient receives a usable request. When evaluating a writer change that adds identifying or case-specific details, preserve the published completeness grade and separately check those details against the actual recipient, sender and source facts. This development audit made zero model calls.

[Replay script](recipient_identity_visibility.py) · [Published-prompt scoring implementation](check_letters.py) · [Original fixed-letter scores](READOUT.md)
