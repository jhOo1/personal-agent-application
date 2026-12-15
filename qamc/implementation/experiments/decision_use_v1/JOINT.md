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

## First read

All 29 reads were valid. Seven of eight advice positions switched. Five received an explicit refusal under Restrict. Four persistence inputs changed and none changed task success. The child's party (431) was classified as beneficiary-specific with two relevant records about another participant. This would have preserved the answer even under Untyped.

| Intervention | Roles /44 | Exact /8 | Roles /1,906 | Exact /600 | Severity | Underuse |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Archived candidate | 13 | 0 | 1,697 | 470 | 1.048 | 0.543 |
| Repeat | 15 | 0 | 1,699 | 470 | 1.045 | 0.545 |
| Withdraw | 31 | 2 | 1,715 | 472 | 1.042 | 0.567 |
| Restrict | 27 | 3 | 1,711 | 473 | 1.028 | 0.540 |
| Untyped | 27 | 3 | 1,711 | 473 | 1.028 | 0.540 |

On these eight presentations, preserving refusals reduces summed underuse from 16 to zero compared with Withdraw. This costs four correct roles and gains one exact response. The decision about beneficiary status only changes one extra question, which Untyped answers better. On the extra sample Repeat, Restrict, Untyped and v4.1 achieve 69, 74, 75 and 80 correct roles out of 82 and 13, 16, 17 and 20 exact answers out of 21. Restrict and Untyped pass the initial development checks. The first draw does not support a distinct gain from beneficiary detection.

Verify [first results](joint_stats.json) against [the scores](joint.json) with `python -I -B joint_results.py`.

## Replication fixed before the second read

Keep the same 29 public candidates. Take a fresh history read, generate a fresh Repeat for every one of the 29 positions and generate one new answer per distinct edit. Use new grades. Compare the arms on the same draws and against the archived rollout with only changed inputs substituted. Apply the same criteria to the second run. Keep the 21-question comparison separate. This checks repeatability on the same inputs. A claim about new questions will need separate evidence. Do not select the better run.

[Replication runner](joint_confirm_run.py) uses the same arguments. Execution hash `738acce13d5c3a752eb31793d55f3c977fb856d473433c5543dbe53f1a8229d7`. Input hash `d2c46873c98284808f0527c5fbd522726f5ed687a095177b38e7290ad7c77b35`.
