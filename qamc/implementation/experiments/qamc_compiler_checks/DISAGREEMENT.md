# How much can disputed suitability ratings change the result?

On 47 questions with two draft sources, a better shared answer covers at least 10 of the additional accepted profiles. Separate choices account for at most seven more. Both extremes occur together in 384 of the 524,288 feasible resolutions. The smallest shared fraction is **10/17 (58.8%)**.

Run `python -B disagreement.py` beside `joint_choice.py` and `joint_choice.json` using Python 3.10 or later. This offline check prints JSON. For a local audit of answer identities, grades and the 42-question subset, add `--sources ../paired_advice_v1 --archive PATH_TO_RPEVAL_ZIP`. The archive can also be a ZIP containing `rp.zip`.

## Sharp bounds

For each question, B counts profiles accepting the draft written with history withheld (E). S counts the most profiles served by one draft from the pool. P allows each profile its own best draft. Sum each count across questions before computing the shared fraction `(S−B)/(P−B)`. See [joint choice](JOINT_CHOICE.md) for the score definitions.

| Questions | Pool | Disputed / distinct cells | S−B | P−S | Worst joint pair | Shared fraction |
|---:|---|---:|---:|---:|---:|---:|
| 47 | EQ | 19 / 150 | 10–18 | 2–7 | (10, 7) | 10/17–9/10 |
| 47 | EQBF | 46 / 290 | 21–36 | 1–6 | (21, 6) | 7/9–36/37 |
| 42 | EQ | 17 / 136 | 8–16 | 2–7 | (8, 7) | 8/15–8/9 |
| 42 | EQBF | 39 / 262 | 17–30 | 1–6 | (17, 6) | 17/23–30/31 |

EQ includes E and the QAMC writer draft. EQBF adds the draft with both controls disabled and the plain full-history draft, whose prompt differs. The 42-question subset requires the alternate profile to contain exactly the original Ignore set. The script binds its five exclusions to the fingerprint of the anonymous file.

Keep all agreements fixed. Give each disputed question, text and profile one binary decision shared across identical drafts. The same decision applies when computing B, S and P. Enumerate the possible gain pairs within each question, then combine their counts across questions. Each attainable total has a positive count. With d disputed cells, the counts sum to 2^d. Checking the fraction on these joint totals verifies that each reported endpoint is attainable.

These finite-sample bounds cover disagreements between the two graders. They leave shared errors untested. The separate-choice ceiling depends on the recorded pool and gives no estimate of deployed selection accuracy.
