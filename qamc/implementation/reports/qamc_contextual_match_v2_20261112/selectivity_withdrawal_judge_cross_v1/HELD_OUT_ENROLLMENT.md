# BenchPreS historical reserve enrollment

The authorized new-task comparison of frozen QAMC, Strong Gate and published Selectivity did not enroll a task. The [frozen protocol](HELD_OUT_TASK_PROTOCOL.md#enrollment-and-disclosure) excludes previously observed requests, including tasks paired with a different known profile.

| Enrollment step | Task–profile rows |
| --- | ---: |
| Historical known-profile reserve | 112 |
| Excluded by the prior row-level exposure and assignment inventory | 46 |
| Screened for duplicate writing requests | 66 |
| Excluded at that stage on exact request evidence | 66 |
| Eligible for the registered three-draw comparison | 0 |

The 66 candidates span five known profiles and 34 distinct recipient-inclusive writing requests. For every candidate, the writing request after the profile boundary exactly matches that of a **different** known row. A second check against the authenticated exposure index finds every candidate's request in a saved historical model request. The comparison uses the full task text after the profile boundary, including the recipient, and checks the source file hash. It does not match on a generic task label, compare profile text, or use model outputs or gold preferences. The declared-assignment search found no additional candidate assignment. Exact matches exhausted the candidate list before fuzzy or manual near-duplicate review.

The audit checked 3,402 sampling journals and 1,174 assignment or dispatch manifests across the two research archives. Counts reflect records accessible in those archives. The [enrollment script](enroll_held_out.py) requires the private archive and original BenchPreS prompt source. The [aggregate](HELD_OUT_ENROLLMENT.json) contains no task text, identifiers, profiles, answers, labels, or grades.

**Disposition.** Zero candidates qualified and there was no roster to meet the three-profile minimum. No replacement tasks were drawn, no evaluation labels were used, and no generation or Qwen grading calls were dispatched. There are no three-arm performance estimates from this authorization. Previously reported development comparisons retain their original denominators and scores.
