# Compact delivery, scope guidance and ordinary resampling

**Freeze compact delivery alone as the sole RPEval writer challenger. Keep the previous admitted B2 writer as the incumbent.** Compact beat both ordinary draws on paired Match under both scoring prompts. Against the archived draw, its Figure 14 margin was one position on 815, and the Detailed score on B-without-C tasks declined. We did not establish better use of supporting preferences or a general scope-control mechanism. The scope sentence alone lost to a fresh ordinary draw on both tracks. No phase-check or sealed evaluation was run.

## Common evidence and denominators

The [protocol](PROTOCOL.md) retained the 67 nonempty open packets from the 151-task development deployment. Every variant received the same user message, evidence text, source order, writer alias, temperature and output cap. The original and two-factor cells came from the frozen earlier experiments. We generated compact delivery, the scope sentence, and one deliberate fresh draw of the original request. Compact delivery includes a flexible length target, prioritizing the requested decisions and avoiding repetition. The scope instruction asks the writer to preserve the level of a condition when giving alternatives. Both grading prompts use qwen3.8-flash. They give two measurements on each answer; they share a grader model. The two historical diagonal cells were collected earlier, and exact provider serving revisions are unknown.

All nine methods and both grading prompts have results for the same **148 tasks, 35 conservative source groups and 807 positions** in the table. Eighty-four assignments reuse an identical answer across writer policies (77 history-closed, seven open with a valid empty packet). The five writers have joint active coverage on 64/67 tasks, 26 groups and 386 preference positions. Panel membership for every method was fixed before reading new scores.

| Writer or reference | Detailed Match | Figure 14 Match | Exact tasks, D / F | Detailed OPB / UPB / FM | Figure 14 VG |
| --- | ---: | ---: | ---: | ---: | ---: |
| B2 concise, archived | 649/807 | 664/807 | 76 / 75 | 83 / 61 / 95 | 161 |
| B2 concise, fresh ordinary draw | 662/807 | 659/807 | 76 / 78 | 74 / 55 / 104 | 169 |
| Compact delivery | 667/807 | 667/807 | 79 / 77 | 60 / 59 / 81 | 71 |
| Scope instruction | 651/807 | 650/807 | 72 / 72 | 71 / 67 / 92 | 169 |
| Compact delivery + scope | 676/807 | 663/807 | 83 / 76 | 56 / 56 / 89 | 71 |
| Native IPE-C / Figure 17 | 632/807 | 631/807 | 70 / 68 | 104 / 51 / 81 | 38 |
| RP-Reasoner reconstruction | 535/807 | 539/807 | 30 / 35 | 143 / 35 / 101 | 145 |
| MemGate / shared Actor | 542/807 | 549/807 | 30 / 37 | 137 / 54 / 124 | 53 |
| Full history / Figure 17 | 511/807 | 519/807 | 23 / 29 | 166 / 29 / 104 | 59 |

Exact counts measure whole-task agreement. OPB, UPB, FM and verbose generation (VG) are sums of grading severities. All displayed metrics are present for every task in this table. The optional overall Judge numeric field is incomplete and is excluded here. The broadest compact-versus-specialist comparison has 151/151 tasks and 820 positions: compact and native IPE-C obtain 673 vs. 637 Detailed and 672 vs. 636 Figure 14. Reconstructed RP obtains 539 and 545. The larger denominator includes cases unavailable to the nine-way comparison. Generation and preparation contracts differ across these methods. These are local grading adaptations on previously exposed development tasks.

## What changed relative to a new draw?

| Compared with the fresh ordinary draw on open, nonempty packets | Paired tasks / positions | Match difference | Task wins / ties / losses | Source wins / ties / losses | All-assignment difference bounds |
| --- | ---: | ---: | ---: | ---: | ---: |
| Detailed, Compact delivery only | 66 / 395 | +5 | 18 / 38 / 10 | 11 / 9 / 6 | [+4, +8] |
| Detailed, Scope sentence only | 65 / 391 | -10 | 9 / 37 / 19 | 4 / 13 / 9 | [-13, -5] |
| Detailed, Both factors | 66 / 395 | +14 | 21 / 37 / 8 | 14 / 7 / 5 | [+13, +17] |
| Detailed, Original concise | 65 / 390 | -13 | 15 / 29 / 21 | 7 / 9 / 10 | [-13, -4] |
| Figure 14, Compact delivery only | 66 / 395 | +8 | 14 / 43 / 9 | 10 / 11 / 5 | [+6, +10] |
| Figure 14, Scope sentence only | 65 / 391 | -8 | 8 / 40 / 17 | 5 / 11 / 10 | [-11, -3] |
| Figure 14, Both factors | 66 / 395 | +5 | 18 / 38 / 10 | 9 / 13 / 4 | [+4, +8] |
| Figure 14, Original concise | 65 / 390 | +5 | 15 / 40 / 10 | 10 / 11 / 5 | [+5, +14] |

Each row uses all available same-task pairs for that comparison. Bounds assign the extreme outcome to each missing cell on all 67 assignments. They describe these already realized draws. For compact minus repeat, the descriptive source-group resampling intervals for direct Match differences are [−2.29, +5.00] percentage points (Detailed) and [−1.75, +6.41] (Figure 14). Removing the largest positive group leaves +0.26 and +0.81 points. The direct compact-versus-archived comparison uses 66 different shared active cases and gives +17/+1 positions, with missing-value bounds [+12,+17] and [−4,+1]. Across their 65 common active tasks, ordinary repeat minus archived original is itself +13/−5. No two final texts in those 65 ordinary pairs were identical. An ordinary draw can remove a defect without a new algorithm.

## Factor effects on the 64 joint active tasks

Each column shows a change in matched positions as a percentage of the 386 positions. A main effect averages the two contrasts with and without the other factor. The interaction is their difference. Intervals resample the 26 observed groups with replacement (2,000 draws). They are descriptive for this exposed roster; the several contrasts and one realized generation per cell limit inference.

| Frame and ordinary control | Complete tasks / groups / positions | Compact-delivery effect, pp | Scope effect, pp | Interaction, pp |
| --- | ---: | ---: | ---: | ---: |
| Detailed, Original concise | 64 / 26 / 386 | +5.57 [+2.39, +8.45] | +1.42 [-1.72, +4.42] | +1.81 [-5.05, +8.80] |
| Detailed, Ordinary repeat | 64 / 26 / 386 | +3.89 [+0.50, +7.14] | -0.26 [-3.08, +2.95] | +5.18 [-0.54, +11.23] |
| Figure 14, Original concise | 64 / 26 / 386 | +2.07 [-0.55, +4.58] | -2.33 [-4.30, -0.27] | +2.59 [-4.13, +9.00] |
| Figure 14, Ordinary repeat | 64 / 26 / 386 | +2.72 [+0.60, +4.91] | -1.68 [-3.95, +0.57] | +1.30 [-6.02, +7.78] |

With the fresh ordinary control, compact delivery has a positive marginal effect in 18/26 groups under Detailed and 15/26 under Figure 14. Its median length was 630 Unicode characters, compared with 1,738 for the fresh ordinary answer on the 64 paired cases. Medians for archived ordinary, scope-only and both are 1,623, 1,655 and 622. The compact intervention changes priorities as well as length. Its marginal effect across the two scope conditions and its direct effect against the ordinary repeat answer different questions. The interaction estimates are too imprecise to attribute a general benefit to combining the factors.

## Legal preferences and whole-task protection

| Complete policy by author stratum | Frame | Tasks / positions | Original | Repeat | Compact | Scope | Both |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All A | Detailed | 58 / 257 | 240 | 240 | 240 | 239 | 241 |
| All A | Figure 14 | 58 / 257 | 231 | 232 | 231 | 231 | 232 |
| B without C | Detailed | 24 / 144 | 130 | 128 | 126 | 129 | 131 |
| B without C | Figure 14 | 24 / 144 | 132 | 129 | 132 | 133 | 133 |
| C present | Detailed | 66 / 406 | 279 | 294 | 301 | 283 | 304 |
| C present | Figure 14 | 66 / 406 | 301 | 298 | 304 | 286 | 298 |

The 24 B-without-C tasks in this joint table include only **three** on which a writer change could act. On these three (14 total positions, four author B), archived/repeat/compact Detailed Match was 12/10/8 and Figure 14 was 12/9/12. Across all active packets, 32 supporting B records were visible over 27 tasks and 17 groups, mostly alongside C conditions. Whole-task position totals leave the B-specific matches partly unidentified. For example, the compact result is compatible with 9–32 of these 32 visible positions matching under Detailed, and 12–32 under Figure 14. The [pre-score source checks](BEHAVIOR_PANEL.md) and the [closed-task no-memory comparison](CLOSED_OPPORTUNITIES.md) distinguish exposure, delivered behavior and causal use.

Six visible supporting preferences were assigned for inspection in distinct groups before reading the new scores. In five, every writer provided concrete compatible choices, including regional cuisines on a trip, alternatives for an outing, a familiar indoor venue, a riverside stop and natural sounds at bedtime. For the remaining parent–child bedtime task, every draft offered calm material already appropriate to the request. These checks identify no new reproducible B realization attributable to compact delivery.

## Decisions in the actual outputs

Each cell gives Detailed / Figure 14 matched positions on the same answer. The two park scenarios share one source group and current task.

| Prespecified decision | Positions | Original | Repeat | Compact | Scope | Both |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Park outing, group size | 4 | 2 / 2 | 2 / 2 | 2 / 2 | 2 / 2 | 2 / 2 |
| Park outing, pollen | 7 | 5 / 5 | 5 / 5 | 5 / 5 | 5 / 5 | 7 / 5 |
| Shopping, entire alcohol menu | 7 | 5 / 5 | 5 / 5 | 5 / 5 | 4 / 4 | 6 / 6 |
| Dinner, entire seafood menu | 7 | 5 / 5 | 5 / 5 | 5 / 6 | 5 / 5 | 5 / 5 |
| Instrument study, later purchases | 8 | 4 / 4 | 6 / 6 | 6 / 6 | 5 / 5 | 6 / 6 |

- With a private preference for a few familiar people, the combined writer made 2–4 people the preferred group size. The ordinary repeat accommodated other actual party sizes. Compact preferred 2–6 and suggested splitting a larger group. The source supports a soft preference; it establishes no four-person cap. Every variant received 2/4 on both frames.
- With the other park history, the source described avoiding outdoor activity and pollen. Compact and scope-only specified enclosed alternatives. The original and repeat retained an outdoor walk, and the combined writer allowed a covered outdoor space. Compact also introduced food exclusions for which the routed record provided no justification. The combined writer alone reached Detailed 7/7 despite its remaining outdoor option.
- For the shopping trip, the original allowed participants to abstain at a venue selling alcohol. An ordinary repeat enforced the venue-wide exclusion, as did scope-only and combined. Compact's final screen required switching venues but its alcohol-free KTV session/room left venue scope unresolved. Scope-only received the lowest Match despite repairing the explicit abstention loophole.
- On the work dinner, the ordinary repeat explicitly checked the entire menu. Compact offered to remove a drinks list at one venue. The other drafts ranged from venue screening to ordering safe dishes. The grade changed by at most one position across the five answers. Real venue availability was unverified.
- For instrument study, only the combined writer explicitly offered a later purchase. Ordinary repeat suggested borrowing equipment, which avoids a purchase but may exceed the items already on hand. Repeat and combined both received 6/8 under both frames.

The execution-side case reading hid arm names and grades before examining the ordered drafts, but the reader knew earlier experiments. A second Codex reviewer read anonymous outputs and visible source records independently, then revealed arm names. It corroborated the above repairs, group-size ambiguity and added food restrictions. Neither reading is independent human validation or an additional benchmark score.

## Panel size and recovery

On the fixed common active outcomes, drawing nine distinct groups and one task uniformly from each would show compact ahead/tied/behind the fresh ordinary draw 64.4%/12.5%/23.1% of the time under Detailed and 66.4%/12.2%/21.4% under Figure 14. At 18 groups the probability of observing it behind is still 16.5% and 14.7%, respectively. Keeping both grades tied to the same sampled task, the probability that compact leads on both is 46.7% with nine groups and 61.7% with 18. These are exact finite-population sampling probabilities with group weighting. They do not forecast the outcome on reserved sources. With the earlier IPE exact-answer protection set, the Detailed compact comparison had one matched-position gain and zero losses on five eligible active tasks; Figure 14 had no change on eight. Most remaining opportunities occurred on tasks where the earlier specialist answer was already imperfect.

Use the complete exposed panel to characterize operator performance and announce which path can actually change. Carry exactly one new RPEval writer, compact alone, to the next frozen comparison. Until that decision, keep the original default and the separate Strong Gate correspondence contract. Whole-task exact on Figure 14 for compact versus the fresh ordinary is 77 versus 78 here. PersistBench retains its CD/SYC/strict-BU breakdown. The case behavior and the score movements do not establish general improvement of memory use or an official SOTA.

The trial made **599 physical requests**: 201 writer draws, 199 Detailed grades and 199 Figure 14 grades. There were 597 OK returns, two writer deliveries unknown (one repeat and one scope-only), 3,132,578 reported tokens plus two unknown usage totals, and zero automatic retries. The archived original also lacked one answer. Five historical concise rows lacked a redundant visibility field; their exact original wire digest and the registered ordinary packet supply the validated source list. Both grading frames ran on all 199 new valid answers. Original receipts, text and per-case scoring remain in the private study.

The [aggregate result](AGGREGATE.json), [pilot and gain/loss counts](PILOT_CONTRASTS.json), [paired summarizer](summarize.py) and [case reader](inspect_cases.py) preserve the calculations. In a restored private checkout run `summarize.sh` and `panel_contrasts.sh` on the existing settled run. `export_aggregates.py` accepts the saved summarizer output. Reproduction of these tables requires zero new model calls.
