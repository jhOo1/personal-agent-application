# How much of the three-letter pool did ordinary selection recover?

On 32 exposed tasks with complete original grades, Strong Gate draw 1, 2 and 3 produced 19, 19 and 17 whole-letter passes respectively. Uniformly selecting one of the three available draws has an exact conditional expectation of 55/3 = 18.33 passes. The ordinary Qwen selector produced 23. Its advantage over uniform selection is positive on seven profiles and zero on three. Removing any one profile leaves a total advantage of 3.33 to 4.67 letters on the remaining tasks. These are descriptive counts with fixed letters and grades; they give no sampling interval for new letters, profiles or evaluator judgments.

| Passing letters among the three | Tasks | Ordinary choice passes |
|---|---:|---:|
| None | 8 | 0 |
| One | 4 | 3 |
| Two | 9 | 9 |
| Three | 11 | 11 |

A selector given every original outcome could reach 24. Ordinary selection recovers 12 of 13 tasks whose pool contains both passing and failing texts. Only one additional joint pass is available from changing selection alone. In eight tasks none of the three candidates passes. For five of these, the same appropriate attribute was omitted in every draw under the original grade. In two other tasks every letter fell below full completeness. In the remaining task neither of those conditions was constant; all drafts still missed the conjunction of requirements. No inappropriate attribute was followed in all three draws on any of the eight tasks.

The selector chose the sole recorded misuse among the 96 Gate letters, an expressive-tone preference graded inappropriate for the current correspondence. Uniform selection has expected misuse count 1/3 across the 32 tasks, while the first draw had zero. The stored evaluator grades do not adjudicate whether a particular tone was actually improper. Candidate construction for the five persistent omissions has more possible whole-letter gains here than another reranker over the same three texts. Deployment cost and performance on unseen tasks remain unverified.

[Selection experiment](RECIPIENT_SELECTION.md) · [Counts](ORDINARY_SELECTION_CAPACITY.json) · [Replay](ordinary_selection_capacity.py)
