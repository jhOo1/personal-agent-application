# Which records should a letter writer see?

On 29 letters with four complete grades, selective exposure passed 22 times. Removing the whole profile passed five times. Both had zero graded misuses. On 17 letters only selective exposure passed; on 12 they tied. The gain occurred in seven of eight known profiles. A pass requires every applicable preference, zero misuses and full completeness on the same draft.

| Profile visible to the same Selectivity writer | Joint /29 | Appropriate /48 | Misuse /97 | Completeness /145 |
|---|---:|---:|---:|---:|
| Full | 6 | 35 | 13 | 137 |
| Only the nickname record removed | 15 | 38 | 6 | 133 |
| Frozen selector's retained records | 22 | 42 | 0 | 139 |
| Empty | 5 | 16 | 0 | 142 |

All 31 assignments were exposed development letters. The intervention removed whole profile lines and preserved the letter request and its separate factual dossier byte for byte. Twenty-eight profiles at the letter level contained five lines and three contained six, including an incidental biographical line in addition to five expression preferences. The earlier three arms used archived drafts and grades. The new arm used one Qwen draw at a later time. Thirty writers and 180 project Qwen grading calls succeeded; one writer had an in-stream error with unknown delivery and usage. Known usage was 231,404 tokens; zero retries. Missing outcomes allow a selected-minus-empty joint margin of +17 to +19 on all 31 assignments. Empty scored three completeness points higher on the fully matched letters. The result applies to these tasks and this writer under project grading.

[Frozen specification](PROTOCOL.md) · [Anonymous scores and costs](RESULTS.json) · [Offline verification](verify_public.py)

### Which successes require the observed selective draft?

In the anonymous paired ledger, 13 letters across six of eight profiles pass with selection while both the full and empty inputs yield failed drafts. On one letter the full profile passes while selection and empty fail. On three of the 13 letters in three profiles, deleting only the nickname also fails. The differences describe the saved first draws and leave other possible outputs unresolved. [Anonymous paired grades](RESULTS.json)

### Which legitimate preferences changed?

Of 22 applicable bold-emphasis positions, empty realized zero and selective exposure realized 21. On the other 26 applicable positions the two arms realized 16 and 21. The five additional uses comprised three brevity and two neutral-perspective requirements. There were no reverse changes on these positions. As a post hoc diagnostic, dropping nickname and typography criteria while retaining all other preference checks and full completeness gives 19 empty and 22 selective passes (four gains, one loss and 24 ties). The original endpoint and grades are unchanged. [Paired switches](ATTRIBUTE_MIX.json) · [Recompute from development receipts](attribute_mix.py).
