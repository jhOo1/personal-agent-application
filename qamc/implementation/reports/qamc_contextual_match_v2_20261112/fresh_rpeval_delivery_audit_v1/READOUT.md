# Pairwise delivery judgments do not establish a QAMC advantage

We recovered both original answers from each of the 35 exposed fresh-inference groups. All 70 terminal answers match their Detailed and Figure 14 scoring messages. Neither system generated a new answer. Reviewers received anonymous answers in both display orders and no original labels or grades.

| View | Raw A / B / tie (70 replies) | Order-stable QAMC / RP / tie | Order disagreement | Missing valid pair | Net bounds across 35 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Task only, GPT-4.1 | 68 / 0 / 2 | 0 / 0 / 0 | 11 | 24 | −35 to +35 |
| Task only, Qwen3.8-flash | 31 / 30 / 9 | 13 / 10 / 2 | 7 | 3 | −7 to +13 |
| Task and history, GPT-4.1 | 70 / 0 / 0 | 0 / 0 / 0 | 14 | 21 | −35 to +35 |

A and B in the second column are screen positions. They are not preference types or method identifiers. Both GPT-4.1 views nearly always chose A. The response example illustrated A passing and winning, making it a plausible source of the bias. Neither the example's exact contribution nor a general model bias is identified. Among the 30 Qwen pairs with order-consistent complete-delivery decisions for both answers, each system passed 29. On the 26 tasks where QAMC gained Detailed Match, task-only Qwen consistently preferred QAMC on eight and RP on nine, tied on one, disagreed across orders on six, and lacked a valid pair on two. Better position scores and more usable answers therefore cannot be treated as interchangeable on these cases.

All 210 physical requests completed successfully (481,446 reported tokens, zero unknown usage or resends). The frozen response checks rejected 36 task-only GPT-4.1, four task-only Qwen and 28 history-visible GPT-4.1 reviews. The 36 invalid task-only GPT-4.1 outputs all had at least one non-exact answer citation. The checks retained failures in the original denominators. These are automated comparisons on known development sources. They establish neither human experience nor official benchmark rank.

The preregistered criterion failed. Retain the original benchmark grades and all audit failures. A different pre-registered measurement reviews one frozen answer at a time without a worked example or other answer to prefer. [Single-answer protocol](../fresh_rpeval_single_delivery_v1/PROTOCOL.md)

[Protocol](PROTOCOL.md) · [Anonymous counts](SUMMARY.json) · [Match cross-tab and raw position counts](MATCH_OVERLAP.json)

With the restricted development archive restored, run the following from the public checkout. No new inference is dispatched.

```bash
base=qamc/implementation/reports/qamc_contextual_match_v2_20261112
study="$base/fresh_rpeval_delivery_audit_v1"
research=../qamc-contrastive
bash "$study/run.sh" "$research" read | python3 -B "$study/summarize.py" /dev/stdin | cmp - "$study/SUMMARY.json"
PYTHONPATH="$research/src" ../qamc/.venv/bin/python -B "$study/match_delivery_overlap.py" "$research" | cmp - "$study/MATCH_OVERLAP.json"
```
