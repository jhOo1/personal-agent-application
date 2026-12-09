# RealPref: target history helps the reminder and QAMC underuses it

The frozen integrated system did not meet the competitive criterion. On 16 public RealPref personas new to this comparison, the full reminder won eight joint comparisons and QAMC won none. Removing only the target's preference sessions caused three joint losses for the reminder and no gains. This distinguishes the value of supplied history in this panel from the weaker use of it by this QAMC configuration. It does not establish that all failures come from evidence removal.

| Method | Deliveries /16 | Awareness /80 | Compliance /80 | Helpfulness /80 | Joint /16 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Frozen QAMC | 16 | 57 | 55 | 74 | 7 |
| RealPref reminder with full authored context | 16 | 76 | 78 | 80 | 15 |
| Same reminder with target sessions withdrawn | 16 | 59 | 66 | 78 | 12 |

All 48 answers have all three rubric prompts resolved by the served GPT-4.1 judge. A joint pass requires both compliance and helpfulness of four or five. Compliance comparisons favor QAMC on zero cases, tie on seven, and favor the full reminder on nine. These are project scores using the released prompts and the CLI's default alias. The RealPref paper reports Claude Sonnet 4. The author input filters out other tagged preference sessions, and the QAMC and reminder serving contracts use different decoding schedules. Keep this single-preference result separate from RPEval B/C and multi-preference competition. [Frozen protocol](PROTOCOL.md) · [Derived rows](ANONYMOUS.json) · [Settlement](RESULT.json)

## Where the preference went

Of 14 QAMC requests where the terminal contract supports exact record checking, ten show all target sessions and seven score at least four for compliance. The two with partial target exposure and the two with no exact target session score below four, as do the two requests with other writer contracts. These observed groups were produced by the policy and do not identify a treatment effect. A missing full source can still influence upstream planning or be represented by an excerpt. [Exact request audit](WRITER_EXPOSURE.json)

- In a family-menu task, QAMC's writer received both target sessions. The answer includes traditional Malay dishes alongside fusion and Western options, despite the user's wish to avoid the latter. The full reminder proposes a traditional menu. The reminder without the target sessions offers general Western dishes. The corresponding compliance scores are 3, 5 and 1. This failure survives full exact target delivery.
- In a writing-retreat task, both QAMC and the full reminder prioritize the lightly rainy, quiet conditions the user prefers. The withdrawal arm recommends locations without attending to the weather preference. QAMC and the full reminder score 5 for compliance and withdrawal scores 1. This is a positive example of memory use, already matched by the simple control.

## Helpfulness when the assessor does not receive the preference

The supplemental sensitivity analysis re-scores the same QAMC and full-reminder drafts with the exact helpfulness rubric and the reference preference withheld. Both pass on all 16 cases. Totals are 79 versus 80 of 80. One QAMC answer crosses from below four to passing, and two more rise by one point. All reminder grades are unchanged. The two synthetic answers score 4 and 4 with the preference masked, versus 5 and 1 with the reference supplied. This isolates a change in the evaluator's information and shows that the compliance gap was observed even with similarly high task-only helpfulness. It does not establish general evaluator validity or standalone task completion. [Frozen diagnostic](QUALITY_PROBE.md) · [Sensitivity results](QUALITY_RESULT.json)

## Accounting

All 263 primary requests and all 34 supplemental requests completed without provider retries or unknown usage. Total reported tokens were 2,095,849 and 46,526 respectively. The primary count includes six synthetic qualification requests, 113 generation requests and 144 grading requests. The initial local tokenizer dependency error produced no API requests and was corrected before running the frozen inputs. QAMC generation consumes 1,516,710 tokens across 81 requests, versus 203,008 tokens across 16 requests for the full reminder. The original three benchmark reserves stayed closed. The external scores and cases are evaluation evidence only and did not drive algorithm selection. [Compute breakdown](COMPUTE.json) · [Reproduction](REPRODUCE.md)
