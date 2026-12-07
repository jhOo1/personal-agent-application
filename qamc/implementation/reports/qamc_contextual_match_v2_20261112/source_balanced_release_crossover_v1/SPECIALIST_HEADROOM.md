# How much can a perfect answer selector recover?

QAMC-P matched 154 of 175 preference positions. Even a selector told the grade of every available answer could match only 157 by choosing one complete answer per task. Whole-task coverage rises from 23 to 24 out of 34. This leaves ten tasks on which every candidate missed at least one position. These bounds are specific to six archived streams, this development roster, and these fixed Qwen Detailed grades.

| Development slice | Common tasks | Positions | QAMC-P | Reconstructed RP | Released MemAdapter | IPE-C / Fig. 17 | MemGate selector / Fig. 17 | Full history / Fig. 17 | Best available per task |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| All ignore | 20 | 85 | 84 | 57 | 24 | 80 | 64 | 61 | 84 |
| Supporting, no driving | 5 | 32 | 28 | 19 | 19 | 27 | 23 | 21 | 29 |
| Contains driving | 9 | 58 | 42 | 41 | 27 | 35 | 39 | 35 | 44 |
| Total | 34 | 175 | 154 | 117 | 70 | 142 | 126 | 117 | 157 |

Of the original 35 assignments, 34 have complete six-way results. Even allowing either full-task outcome for each missing observation, there is exactly one additional whole-task success available on the assigned roster. Restricting choices to QAMC-P, RP and MemAdapter yields 156/175 and zero additional whole-task successes. Of the 34 complete cases, 32 have another exposed history for an exactly identical current task. Their six-stream ceiling is 149/167 versus QAMC-P at 146/167. This checks opportunity on those tasks; it does not grade an answer under an exchanged history.

**One real opportunity.** On the downtown reunion restaurant request the three Figure 17 paths return a single byte-identical answer, graded 6/6. All three other streams score 5/6. The Detailed judge credits the specialist's incidental opportunity for taking photos and explains the incumbent's loss by the omission of that supporting preference. It credits both answers for handling alcohol. This particular gain is therefore weak evidence for venue-level restriction enforcement; the benefit is realization of a supporting preference. No sampled restaurant or menu was independently verified.

**Research decision.** The prespecified requirement of two newly solvable whole tasks was missed. Retain QAMC-P and skip the proposed chooser of these six answer streams. This does not bound generating new answers or changing the source information supplied to the writer. The observed gap motivates checking supply of useful supporting details on development tasks whose entire candidate pool fails. A new generation mechanism must also protect useful existing content and ignore-only tasks.

**Accounting correction.** The initial lookup omitted two existing Qwen grading archives, causing redundant dispatch to start. It was stopped as soon as the matching receipts were located. The interrupted run recorded 16 successes (42,457 reported tokens) and seven pending receipts of unknown delivery and usage. No result from that attempt was used. The corrected replay requires a prior exact match for every request and cannot dispatch any new grade. It verified 209 logical comparisons, 178 distinct complete messages, at the matching service fingerprint. The project Qwen judge differs from the authors' official protocol. This development roster does not establish official SOTA.

[Protocol](SPECIALIST_HEADROOM_PROTOCOL.md) · [anonymized scores and cost](SPECIALIST_HEADROOM.json) · [offline computation](headroom_summary.py) · [successful answer identity check](headroom_witness.py)
