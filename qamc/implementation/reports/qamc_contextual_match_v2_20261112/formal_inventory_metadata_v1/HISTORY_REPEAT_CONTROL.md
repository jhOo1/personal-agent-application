# Is an action verdict more sensitive to changing the history than to repeating the review?

For each of 14 exposed supporting/ignore history families, the existing masked review assigned one identical task, answer and history to a second GPT-6.2-Astra call. We located a third review of the same task and identical answer under the family's other actual history. The instruction and model alias matched across all three. This is one matched triplet per group. Each valid verdict cited an exact excerpt from the answer. Thirteen triplets had three binary verdicts. One first verdict was unavailable, while its duplicate passed and the other history failed.

| Difference from the first verdict | Same verdict under other history | Different verdict under other history |
|---|---:|---:|
| Identical-input repeat agrees | 9 | 2 |
| Identical-input repeat disagrees | 1 | 1 |

Changing the actual history flipped 3/13 verdicts; repeating the identical input flipped 2/13. The paired excess is one family. Of the nine triplets stable under both operations, six passed throughout and three failed throughout. For the unresolved first verdict either binary completion gives exactly one flip in that triplet, on opposite arms, so the full-roster excess ranges from zero to two. No new API calls. This small comparison cannot establish history-specific sensitivity over repeat variation. Many original histories could legitimately accept the same answer, so verdict agreement alone cannot measure false acceptance. To measure that, a separate control needs an observable decision known to violate one of the histories while keeping the answer suitable for the task.

[Aggregate](HISTORY_REPEAT_CONTROL.json) · [Private-receipt reconstruction](history_repeat_control.py)
