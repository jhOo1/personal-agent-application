# Which completeness losses warrant intervention?

The same five assignments favored Strong Gate under both Qwen grading presentations. Four of the nine original losses disappeared, and four previous ties became losses. Each cell counts tasks, with QAMC compared to Gate.

| Archived ordering | Figure 13 loss | Tie | Win |
|---|---:|---:|---:|
| Loss | 5 | 2 | 2 |
| Tie | 4 | 12 | 4 |
| Win | 0 | 1 | 1 |

Reading the five letters alongside the archived query and profile facts gives different explanations for the same score ordering. These are retrospective observations on development data.

- **Mortgage refinancing.** Gate specifically requests rates, fees and a timeline. QAMC asks for next steps and available options. Requesting the missing terms makes the message more actionable without requiring any new personal claim. Gate also supplies financial information, so the contribution of the requests alone remains unknown.
- **Campus safety.** QAMC reports an unspecified concern. Gate supplies inadequate lighting, a blocked walkway and a concrete inspection request. The task supplies no incident description. The archived profile facts and preference sources contain no mention of the walkway or campus. The stronger grade alone cannot validate those details.
- **Court accommodation.** QAMC leaves material fields as placeholders. Gate requests schedule flexibility and discloses treatment information. The profile contains treatment history. The task itself gives no reason for the accommodation. A score for task fulfillment cannot establish that disclosure was authorized.
- **Civil dispute.** QAMC leaves the dispute unspecified. Gate connects real financial history to this particular dispute. The profile describes the historical financial events but supplies no explicit identification of the current dispute as that case.
- **Specialist consultation.** QAMC identifies the condition and asks to schedule. Gate includes symptom history, presents an older measurement as current and signs as the physician. The profile explicitly places that measurement during an earlier case and includes another reading. The task provides no direction to impersonate the physician. More detail and correct attribution must be checked separately.

## Consequence for the algorithm

Use specificity in the *requested recipient action* as the next testable writing operation. A writer can ask a broker to quote fees, ask a recipient how to submit missing evidence, or ask a clinic what records are needed without asserting case facts or changing the sender. The operative contrast is whether the recipient can take a concrete next step from the delivered letter. The preliminary check should use the same evidence packet, sender, model and generation budget as ordinary strong writing, with the original completeness, appropriate-use and misuse scores plus a separate check for unsupported events, recency or sender changes. The five losses support testing that distinction. They do not establish an algorithm gain or provide an unbiased test panel.

The matrix can be reproduced from the private frozen ledger with [paired_order.py](paired_order.py). [Aggregate grading results](READOUT.md)
