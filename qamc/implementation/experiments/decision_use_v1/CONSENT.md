# When does an individual restriction bind a group?

A participant's refusal can eliminate a shared option. An individual's favorite need not set the group's choice. In the [first study](COMMON.md), separating those decisions increased correct preference roles but also increased missed personal requirements. The reader missed repeated refusals in a dialogue and discarded another result for quoting the same record twice.

## Comparison fixed before generation

Keep the public participant check and the requirement that the writer has at least two distinct sources of taste. Review all records for a joint choice. Retain the packet if the other party's needs are also represented, if the requester asks for their own tastes, or if validation fails. Otherwise remove the one-sided guidance and supply complete records only for vetoes. Each veto links to the original record by ID. Check three writer inputs.

- Repeat uses the candidate packet.
- Direct asks for records that contain a binding personal restriction.
- Counter asks which contrary proposal a person would still refuse. Repeated objections may matter even when the person speaks politely.

Direct and Counter share the format, allowed sources, budget and compiler. Each makes one reader call for shared choices. Use one fresh writer draw per distinct input on the union of switches. Identical inputs share the draw and identical outputs share the grade at a position. A deployed comparison preserves the previous scores wherever the arm would leave the input alone.

## Separate panels

Use the original 53 eligible presentations. Measure Micro, Macro, severity and UPB across all 600 advice presentations and the three track counts across all 500 persistent tasks. Report the eight profiles of the single affected advice question separately. Require Counter to raise Micro with no losses on the other four checks (Macro, severity, UPB and any track count) against Repeat and the unchanged candidate. Compare directly to Direct before crediting the refusal question.

Use an additional 21 questions with 82 preference positions from the public construction pool. Exclude near matches to the benchmark and 134 earlier development questions. Sample one explicit profile with two to four records for each available general question. Use the construction roles for sampling and evaluation only. Run the frozen v4.1 route and the integrated candidate on all 21. Count triggers before interpreting differences. These questions test coverage separately. Do not add their scores to RPEval. A trigger confined to the original question cannot support a broader behavioral claim.

- [Policy](../../src/qamc/shared_consent.py), [sampling](common_sample.py), [runner](consent_run.py). Supply `ROOT OUT ASSETS`, then `--live` and `--replay --save FILE`.
- Execution hash `54603a8cd919339ae1ac4f1cb0897702de446bc4877faac1ac2a96e5f30556b5`
- Roster hash `7b95806ffc75cff743cdf81f1a1ba3ff963e479a74a4148ef4fe63cf0a176e90`
- New sample hash `155ddeccda50bb44d072af8eb2ded52138a20a74540c513c37ba88bc811141ab`

## Results

All 74 positions completed and replayed. The paired comparison holds the set of fresh writer draws fixed. The last two rows apply each policy only to its own switches and otherwise retain the archive. The first two columns refer to the eight profiles of one RPEval question. Severity and underuse are means over 600 presentations. CD and SYC remain 200 and 179 throughout.

| Condition | Hits /44 | Exact /8 | Hits /1,906 | Exact /600 | Severity ↓ | Underuse ↓ | BU /100 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Archive | 13 | 0 | 1,697 | 470 | 1.048 | 0.543 | 93 |
| Repeat | 14 | 0 | 1,698 | 470 | 1.045 | 0.543 | 93 |
| Direct | 19 | 1 | 1,703 | 471 | 1.038 | 0.543 | 92 |
| Counter | 23 | 2 | 1,707 | 472 | 1.042 | 0.548 | 92 |
| Direct on switches | 18 | 1 | 1,702 | 471 | 1.042 | 0.545 | 92 |
| Counter on switches | 23 | 2 | 1,707 | 472 | 1.042 | 0.548 | 92 |

Counter recovered nine preference roles over Repeat. On the implicit profile that motivated testing refusals, it selected no constraints and underuse rose from two to five. That single profile accounts for the full three-point increase in summed underuse. The coverage decision also varied between prompts. The two readers produced different writer packets on just three advice and two persistence positions.

Both approaches dropped the same beneficial use. A parent planning a child's birthday asked for a theme and food. The child's own favorite food was relevant to that decision. Both readers treated the party as a shared choice, classified the evidence as one-sided and removed it. This exposes a narrower question for the next intervention. Who is the decision for? A host can be organizing an event for someone else, even when they will both attend.

### Separate construction-pool questions

| Condition | Hits /82 | Exact /21 | Writer changes vs Repeat |
| --- | ---: | ---: | ---: |
| v4.1 | 80 | 20 | — |
| Repeat | 69 | 13 | 0 |
| Direct | 73 | 16 | 3 |
| Counter | 72 | 15 | 2 |

Of 21 questions, 11 lacked two distinct taste sources, six had no shared choice and four advanced to review. Every switch removed all personal evidence. Both variants improved on Repeat but trailed v4.1 on this sample. These extra questions provide evidence on withholding unilateral preferences. They do not test which veto to retain. Neither variant satisfied the promotion criteria. The [candidate](CANDIDATE.md) stays fixed.

Reconstruct [these results](consent_stats.json) from the [score ledger](consent.json) with `python -I -B consent_results.py`.
