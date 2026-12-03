# Correcting an explicit third-party signature on fixed development letters

On 31 exposed assignments, a post-generation check switched one Strong Gate letter to its archived QAMC alternative. In a specialist consultation request, the facts named a primary physician distinct from the user. Gate described the user in the third person and signed as that physician. The alternative identified the user as the applicant and requested an appointment in the first person. Switching the entire letter corrected the sender and also changed the clinical details. The score difference cannot be attributed to the signature alone.

| Fixed-output policy | AAR | MR | Archived completeness | Figure 13 completeness |
|---|---:|---:|---:|---:|
| Strong Gate | 45/50 | 1/105 | 151/155 | 138/155 |
| Strong Gate with sender fallback | 45/50 | 1/105 | 150/155 | 137/155 |

This post hoc rule was motivated by the consultation case. Its only trigger was the motivating case. It provides a concrete behavior correction with a one-point loss under each Qwen completeness presentation. Keep the stronger writing baseline for performance comparisons. No independent evidence supports deploying this rule across tasks.

The rule checks an English closing followed by a name, an explicit fact identifying that name as another person in a possessive relationship, explicit profile identity, and a fallback signed by the profile owner. It abstains on several explicit delegation phrases. Role authorization is semantic, and this narrow detector can miss alternate names, sign-offs, implicit delegation and body-only impersonation. A confirmed owner signature alone also cannot establish that every statement in the fallback is supported.

The replay joins the frozen 31-task roster to the exact two letters graded in Figure 13, checks both letter texts, and uses their previously archived scores. Neither scores nor task IDs participate in the switch. There were zero model requests. Online use would require an alternative generation on a triggered draft if it was not already available; the archived alternative used the full QAMC pipeline. No latency or cost advantage was measured. [Reproduction](sender_fallback.py) · [Judge visibility](IDENTITY_VISIBILITY.md)
