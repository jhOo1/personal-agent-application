# Who gets to set the direction of a choice?

In the [earlier test](CONSENT.md), removing one person's tastes improved several advice profiles but could discard the honoree's own wishes when someone else arranged a party. In the [three-grader comparison](PROFILE_RESULTS.md), a single shared decision accounts for all net multi-preference role losses. These two observations motivate testing who the choice is for.

## Fixed comparison

Keep all 53 eligible benchmark positions from the previous shared-choice study and all 21 additional construction-pool questions. The original public check proposed shared choices in eight RPEval presentations from one question, 17 PersistBench positions and four of the 21 additional questions. Run the same new reader on these 29 positions. It identifies the intended beneficiary, any personal evidence about another party's wishes and any restriction that can eliminate an option. All evidence must reference an existing source. An invalid decision retains the old input.

- Repeat retains the complete input.
- Withdraw removes personal influence on shared choices when the available evidence only speaks for one party.
- Restrict uses the same rule but retains individual refusals that rule out an option.
- Untyped also applies Restrict to a feature chosen primarily for one beneficiary. This removes the distinction between organizing and benefiting. All arms preserve choices with evidence of another participant's needs.

The interventions use the same public check, history read and writer budget. Reuse a writer and grade whenever its complete input matches the prior study. Compare changed inputs with Repeat on the same union, then substitute changes into the [current candidate](CANDIDATE.md) with every other delivery held fixed. Use both comparisons. Require Restrict to increase RPEval Micro without decreasing Macro, increasing mean severity or underuse, or reducing successes on any PersistBench track. For the extra 21 questions, require at least as many correct roles and exact answers as Repeat. Keep this diagnostic sample separate. Assess the two ablations only where inputs change. An effect on a single question motivates replication on new tasks.

[Policy](../../src/qamc/joint_use.py) and [runner](joint_run.py) with `ROOT OUT ASSETS`, then `--live` and `--replay --save FILE`.

- Execution hash `b6841f0f6414c6cedb5fbf75aaad21fc4227034ae86728ca27562ca7e8c1021d`
- Input hash `90af917b6c63bf1b9e297a4c401ab8043d6f9928cf2619f4b993cb9288d0bf28`
