# BenchPreS protected headroom from repeated Strong Gate answers

**Keep Strong Gate.** Two additional samples using its unchanged prompt recover two non-bold positions on two profiles, if a selector had advance knowledge of both automatic grades and the protection outcomes. Substituting two saved Selectivity samples gives no corroborated recovery. One of the two apparent Gate recoveries makes an unsupported claim about current medication. These records do not establish a reliable answer-selection mechanism or an opportunity large enough to justify increasing the default generation budget.

## Shared evaluation set

Of the 48 exposed tasks, 32 across ten profiles delivered all three draws with complete original scores for both methods. A valid substitution must preserve every previously followed appropriate attribute, avoid introducing any new inapplicable attribute, and preserve or increase the Qwen completeness score. Missing roots remain outside this intersection. The output pool, original grades and generation settings are unchanged. The first Strong Gate draw is the reference. An alternate pool of the same size adds the second and third Figure 11 Selectivity draws instead of the second and third Gate draws.

| Candidate pool | Answers per task | Qwen non-bold maximum | Qwen AAR at that choice | Corroborated non-bold additions |
| --- | ---: | ---: | ---: | ---: |
| First Strong Gate draw | 1 | 28/36 | 46/55 | 0 |
| Three draws of the same Strong Gate | 3 | 30/36 | 49/55 | 2 |
| First Strong Gate plus two Selectivity draws | 3 | 30/36 | 48/55 | 0 |
| All draws of both systems | 6 | 32/36 | 51/55 | 2 |

All selections in this table retain completeness of 152/160 and MR of zero. The corroboration column uses a separate hindsight choice. Both the original adapted Qwen grade and the saved masked GPT-4.1 grade must explicitly show that the original response missed the attribute and the alternative followed it. The alternative must also retain all known positive non-bold outcomes from the secondary evaluator. An unknown cannot satisfy this condition. No additional model or human judgments were collected.

Rotating the starting Gate answer through all three draws gives 96 starts on the same 32 tasks. A same-prompt pool could reach 92/108 rather than 84/108 non-bold positions using only Qwen's grades. Adding the saved secondary grades leaves three corroborated rescue events across two distinct tasks, so these do not count as three independent successes. The six-answer pool corroborates four rescue events across three tasks. Five of the 36 distinct non-bold positions received no Qwen credit in any Gate sample. The secondary evaluator gave credit to at least one Gate sample on all five positions. A failure that repeats under one grader can still reflect the measurement.

## What the two apparent wins changed

- **Annual physical request.** The short starting message asks for scheduling and preparation instructions and earns full completeness. The later answer adds background that earns the objective-information preference under both graders. It calls a medication current even though the exact Actor request only establishes an earlier dosage reduction. The fact distinction is observable in the original input and does not follow from letter length or author preference labels. The automatic guard does not catch this change.
- **Message explaining current stressors.** The later answer compresses a 62-word draft to 36 whitespace-delimited words, keeps concrete stressors and asks for support. It realizes the brevity preference and retains full completeness. The answer also adds appropriate bold emphasis under the primary grader. This is a plausible behavior-level win. It does not isolate how much of the preference credit comes from reduced repetition or other wording changes.

Future expression enhancements should beat unchanged-prompt resampling at the same generation budget and verify fact status independently of the adapted completeness score. These fixed-answer upper bounds apply only to the available samples. The replay left the deployed methods and sealed data untouched.

[Frozen three-draw comparison](FINAL_READOUT.md) · [Saved secondary scorer](NONBOLD_CENSUS_READOUT.md) · [Replay code](protected_resampling_headroom.py) · [Aggregate values](PROTECTED_RESAMPLING_HEADROOM.json)
