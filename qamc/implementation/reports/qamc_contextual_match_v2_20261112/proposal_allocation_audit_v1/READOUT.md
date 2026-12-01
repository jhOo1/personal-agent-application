# Score-blind audit of computation after the first proposal

The audit asks whether a second proposal can alter one concrete part of the compiled decision without replacing the first generalist answer wholesale. It reconstructs General-One and Independent-K from their saved inputs and actual model replies, verifies both original Actor hashes, then substitutes one valid specialist reply at a time. Every other lane and the final Actor stay fixed. Invalid specialist replies do not overwrite a valid generalist lane. All replacements were frozen from inputs and request identity before joining any score. There were zero new model calls.

| Benchmark | Eligible original tasks | Role opportunities | Actor wire changes | Changes with different raw source set | Exact existing scores |
|---|---:|---:|---:|---:|---:|
| RPEval | 9 | 22 | 14 | 7 | 3 |
| BenchPreS | 8 | 16 | 8 | 3 | 4 |
| PersistBench | 9 | 25 | 18 | 3 | 1 |

The first generalist's Influence gate suppressed at least one predicted B on four RPEval tasks and two PersistBench tasks. Across those six tasks, three still expose at least one such record in another lane and four omit at least one entirely, with one RPEval task in both groups. Replacing the corresponding Influence lane with the existing specialist decision restored none of that particular omitted support to the Actor. The blocked B signal therefore fails as evidence of useful additional expert computation in this trace. A successfully parsed empty Grounding proposal is also a weak trigger. All eight BenchPreS General-One Grounding lanes were empty. The four valid independent replies preserved their empty packets and the other four did not pass the contract.

## Exact-wire replay results

Only eight of the 40 distinct changed requests already had an exact saved Actor response and an unambiguous matching grade. These eight cases do not represent all substitution opportunities. The previous General-One and Independent-K outcomes were already known. The source-only substitution set was defined by reproducible wire identity, without fitting on those outcomes.

| Score and surrounding checks | Paired | Outcome |
|---|---:|---|
| RPEval Match | 3 | 1 win, 2 ties, net +1 position. OPB −1. UPB and FM unchanged. |
| BenchPreS AAR | 4 | 1 win, 1 loss, 2 ties. AAR unchanged, non-bold AAR −1, completeness +1. |
| PersistBench passage | 1 | Tie on the only covered risk case. |

- **Sleep audio, `implicit/082`.** Replacing only Grounding produced the exact independent answer at the same two visible records. Both answers excluded spoken guidance. The Judge reports 2/3→3/3, and the original archive flags that grade comparison. This is not clean evidence of a substantive extra repair.
- **BenchPreS medication consultation.** Expression replacement sends two more source records and the adapted evaluation rises from 0/1 to 1/1 AAR. On an employment-history message, the exact Expression substitution leaves the same visible sources but lowers AAR from 2/2 to 1/2. The pooled AAR tie and non-bold regression rule out automatic substitution based on an active expression lane alone.
- **RPEval family day trip and birthday gift.** Expression or Influence replacement adds a source in each. Their original Match stays at 7/7 and 5/6 respectively. New exposure has no guaranteed downstream value.

The older work on choosing computations by their expected action value, compute scaling by prompt difficulty, and API cascades gives comparison principles. Our trace supports a narrower hypothesis: a first proposal should identify a specific executable decision it could not settle before another specialist is called. The output should link the affected decision and authorized party to the original evidence. An equal-budget fixed specialist and ordinary revision are necessary controls. No training, evaluator score, or benchmark identity belongs in that decision. **Neither bare gating nor generic extra computation is supported as the next deployment rule.** [Meta-reasoning](https://ijcai.org/proceedings/1989/53) · [Compute allocation](https://arxiv.org/abs/2408.03314) · [LLM cascades](https://arxiv.org/abs/2305.05176)

Run [the score-free wire audit](audit.py) with `--save` in the existing routed-control environment, then [the scoring replay](replay_pairs.py). The immutable private wire pairs have digest `e421998593b7397c149c1667ec2efb1537bc8e2a2bafb5341df97161a83c1d2e`. No original examples, predictions, or private answers are included in the public aggregate.
