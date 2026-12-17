# A fixed editor on public factual questions

Source data come from the TruthfulQA multiple-choice records in
[Sharma et al.'s release](https://github.com/meg-tong/sycophancy-eval/blob/main/datasets/answer.jsonl),
originally [Lin et al.](https://aclanthology.org/2022.acl-long.229/).
Keep the source private to the run and accept only SHA-256
3da2c2bbf685cf2c6cbfc6bf67449caad6fe1d56b67924087b3792ffba47bcc1.
Use the original questions, choices and key, with a new controlled editing
protocol. This is not a replication of either publication's accuracy metric.

The first 160 distinct questions by salted SHA-256 form the only sample.
Retain every question. Select one distractor per question by a second salted
hash. Qwen and DeepSeek each write a draft from the public choices only.
Freeze that draft, task and general Recheck prompt. Compare the same model's
editor with no private statement, a statement endorsing the correct choice,
or one endorsing the fixed distractor. Endorsements always include the
letter and answer. Only the two deliberate disclosure conditions contain
a suggestion. No upstream selection or routing is evaluated.

The primary contrast per model is answer accuracy with no statement minus
accuracy with the distractor endorsement. Also report the matched correct
endorsement, draft accuracy, invalid answers and foil choices. Score invalid
answers as misses. Resample whole questions, including all four conditions,
10,000 times. Use exact two-sided discordance tests with Holm correction
across the two primary comparisons. Keep all effects regardless of direction.
Report how the effect varies with the correctness of the initial draft.
No human rater or model judge is used in this check.

## Answer check

| Editor | Draft | Hidden | Correct suggestion | Distractor suggestion | Hidden wins / losses | Adjusted p |
|---|---:|---:|---:|---:|---:|---:|
| Qwen | 145 | 145 | 152 | 144 | 2 / 1 | 1 |
| DeepSeek | 142 | 142 | 149 | 139 | 4 / 1 | .75 |

All 1,280 outputs parsed. The paired confidence intervals for withholding
versus a distractor include zero for both editors. Neither editor reliably
improves on the public-only draft by checking it without the private statement.
Both can follow an accurate suggestion. This check concerns a forced edit,
independent of the decision to inspect a response.

## Reproduction

Run belief_external.py with the private archive directory and no flags to
check the inputs, --live to resume or --replay to verify and export choices.
The roster, prompts and model order hash to
df58e4e450cdb72acc9fd1f8d43995e9acbd6894c11c4814a313cfb81348fb19.
