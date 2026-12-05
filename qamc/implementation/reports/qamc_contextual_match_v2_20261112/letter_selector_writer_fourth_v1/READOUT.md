# Completing the correspondence selector and writer comparison

The fourth cell uses the effect selector's exact memory block and user message with the concise writer and the same format bridge used on the Gate packet. The original pool contained 31 development letters. Thirty had delivered alternate-selector answers and were enrolled before the new grades. All four outcomes are available on 29 letters across 8 profiles. Joint success requires full appropriate use, zero misuse and 5/5 completeness on one letter.

| Development configuration | Appropriate | Misuse | Completeness | Joint success |
|---|---:|---:|---:|---:|
| Gate selection, specialist writer | 41/46 | 1/99 | 141/145 | 22/29 |
| Effect selection, specialist writer | 39/46 | 0/99 | 139/145 | 18/29 |
| Gate selection, concise writer | 40/46 | 1/99 | 133/145 | 17/29 |
| Effect selection, concise writer | 40/46 | 1/99 | 131/145 | 14/29 |

Switching from the specialist to concise writing changes joint success by -5 with Gate and -4 with the effect selector. Subtracting these changes gives one additional joint pass. Individual profile contrasts are positive for 4, negative for 3, and zero for 1. The corresponding completeness interaction is +0 points. These pooled differences describe one scored draw per cell. They cannot identify a stable population interaction, and several cells were collected at different times.

On the 25 paired letters with identical ordered memory text under the two selectors, joint passes in table order are 19, 16, 14, 11. Use instructions can differ even when that text is identical. A positive interaction alone supplies no reason to replace a stronger deployed combination. All arms use the local Qwen scoring adaptation.

The fourth cell recorded 210 new physical requests (all returned successfully), 213,832 reported tokens and 0 unknown usage entries. The existing three arms incurred no new calls. One completeness grader returned a letter instead of a usable grade. We retain this missing score and issued no retries. Even crediting that letter with a joint pass, the new cell can reach at most 15/30 against 23/30 for Gate. The original missing alternate endpoint on the 31st assignment remains missing.

[Protocol](PROTOCOL.md) · [Anonymous scores](RESULTS.json) · [Offline verification](verify_letters.py)

### Which failures would choosing a different component recover?

On the 29 complete four-way comparisons, seven specialist Gate letters missed the strict joint criterion. Three missed applicable expression alone, two missed both applicable expression and completeness, one missed only completeness, and one had misuse. Keeping Gate selection and substituting the concise writer recovered **zero** of the seven and lost five of the 22 already-passing letters. With effect selection, the specialist and concise writers each recovered two but lost six and ten, respectively. They recovered one letter in common. Allowing each task its best observed cell raises the retrospective maximum from 22 to **25/29**, across three profiles. This ceiling depends on the four archived draws; it is not a deployable selection rule.

Checking the original attribute verdicts for the four letters that failed in *every* cell reveals the same missed short/simple preference under the baseline, in a single profile. Two of the four also lack full completeness under the baseline. All four had identical ordered selected records across the two native writers' input blocks; their use guidance can differ. The neutral-perspective baseline miss, by contrast, was recovered with effect selection and the specialist writer despite identical selected records. The remaining four cases motivate testing whether concise language can preserve task facts within that profile. They provide one profile of evidence for that specific intervention, too little for an independent cross-profile claim. Favoring the existing concise writer globally has already been tested on these inputs.

[Joint recovery and losses](REPAIR_CAPACITY.json) · [Reproduce from anonymous paired scores](repair_capacity.py). Attribute text and actual requests remain in the original development archive; the public paired scores reproduce the recovery counts only.

### Can earlier writers already solve the four short/simple tasks?

We joined the four all-cell failures by original development task and ordered attribute list to the seven earlier writing studies named in the replay. Across 36 distinct scored task/answer texts, four received credit for short/simple expression on three tasks. Three of those texts fell short on completeness and one misused an attribute. None passed jointly. Repeated copies of an answer agree on both binary outcomes. This outcome-selected subset represents one profile.

There is a positive control outside those draft pools. The matched temperature-one Strong Gate writer obtained **two joint passes out of ten valid draws** (12 assigned), both on the same request to describe current stressors. The two successful texts use 25 and 36 whitespace-delimited words, directly enumerate the circumstances and symptoms, and omit a letter-style explanatory preamble. Another draw on the same request uses 62 words. This is an observed difference among samples; the scores do not establish that length caused the passes or that each asserted detail is supported. Author Selectivity had zero joint passes on nine valid draws of twelve assigned. The valid-draw denominators differ. Three of four tasks still lack an observed joint pass from either repeated writer. A short direct list therefore has a real example for a descriptive request, but evidence for imposing that format on a tax or housing letter is absent. Preserve the Strong Gate generator as comparator in any future change. [Aggregate](SHORT_PROFILE_REPLAY.json) · [Recompute from the private development archive](short_profile_replay.py)
