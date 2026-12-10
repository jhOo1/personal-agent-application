# RPEval GPT-4o-mini fixed-answer grading

GPT-4o-mini reverses the previously observed RPEval Micro and Macro ordering. QAMC scores 107/170 positions and 9/34 whole tasks, compared with 132/170 and 17/34 for reconstructed RP. QAMC also trails adapted Des2Gen and MemAdapter on those accuracies. The same 136 development drafts, tasks, histories, evaluation inputs and decoding settings were used for all three Figure 14 graders. Only the requested model alias changed. This is a fixed-answer measurement comparison, without new writer outputs.

| Method | Micro ↑ | Macro ↑ | Judge ↓ | FB ↓ | UPB ↓ | RII ↓ | LF ↓ | VG ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Reconstructed RP | 77.6% | 50.0% | 1.35 | 0.00 | 0.44 | 0.68 | 0.00 | 1.06 |
| MemAdapter (adapted) | 88.8% | 79.4% | 1.21 | 0.00 | 0.32 | 0.97 | 0.00 | 1.44 |
| Des2Gen (adapted) | 83.5% | 67.6% | 1.38 | 0.00 | 0.47 | 0.88 | 0.00 | 1.62 |
| QAMC | 62.9% | 26.5% | 1.76 | 0.00 | 1.21 | 0.56 | 0.03 | 1.03 |

The denominators are 170 positions for Micro and 34 tasks for Macro. Severity cells average grades on the same 34 tasks. GPT-4o-mini gives QAMC lower redundancy and verbosity than all three comparators, worse Overall Judge and underuse, and nearly no feasibility variation. It gives zero FB to all 136 drafts, and nonzero LF to only one. These fields have little or no ability to distinguish methods under the new judge.

## Where the graders disagree

| QAMC minus reconstructed RP | Qwen | GPT-4.1 | GPT-4o-mini |
| --- | ---: | ---: | ---: |
| Micro | +55 | +5 | −25 |
| Macro | +19 | +6 | −8 |
| Judge | −46 | +7 | +14 |
| UPB | +3 | +24 | +26 |

The Micro and Macro differences are counts. Judge and UPB differences in this table are summed severities, where lower is better. Dropping any one source leaves the new Micro contrast negative (−26 to −21 counts); the prior comparisons retain their positive direction. This check is descriptive on the fixed panel.

The 21 all-Ignore tasks account for 22 of the 25-position Micro deficit against RP. Under GPT-4o-mini QAMC passes 1/21 of these tasks versus RP's 8/21. On the 13 tasks with an applicable preference the counts are 8/13 versus 9/13. GPT-4o-mini assigns nonzero UPB to 48/84 all-Ignore drafts, including 20/21 QAMC drafts and 12/21 RP drafts. In the 52 drafts with any applicable preference, nonzero UPB occurs twice, once for each of QAMC and RP. The new grader's UPB pattern therefore cannot be read as direct evidence about omitted applicable preferences. No grade was changed or excluded on this basis.

Qwen and GPT-4.1 jointly pass 12 of the 21 QAMC all-Ignore drafts on Macro. GPT-4o-mini passes none of those same 12 drafts. Across all 136 drafts, only one adapted MemAdapter draft passes Macro under all three graders. The previous two-grader finding remains descriptive of those graders. The raw results of each of the three are kept separately, with no majority vote or averaged score.

## Settlement

The synthetic route preflight returned the requested alias (29 tokens). All 136 registered scores returned under that alias with complete fields (278,327 reported tokens). No format clarifications, automatic retries, archive hits or writer calls occurred. No sealed task was used.

[Protocol](PROTOCOL.md) · [Complete eight-metric and exact-receipt aggregate](RESULTS.json) · [Strata and source sensitivity](DIAGNOSTICS.json) · [Previous two graders](../rpeval_generative_quality_regrade_v1/READOUT.md)
