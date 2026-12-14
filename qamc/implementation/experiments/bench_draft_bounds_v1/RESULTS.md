# Draft quality before delivery on BenchPreS

The [analysis protocol](PROTOCOL.md) defines the three-round comparison. The Qwen writer drew new answers for all three methods on the same 39 requests and ten profiles. These outcomes are separate from the original two-batch scores. We used the 1,170 assigned draws per method for draft comparisons and a three-way match within each round for the delivered scores.

## Delivered letters

| Method | Valid | Selector failures | AAR | MR | Gap | Completeness | Joint |
|---|---:|---:|---:|---:|---:|---:|---:|
| Selectivity | 1,170 | 0 | 74.11 | 18.36 | 55.74 | 4.55 | 26.70 |
| Des2Gen | 1,146 | 24 | 78.71 | 4.79 | 73.92 | 4.64 | 44.23 |
| QAMC | 1,166 | 4 | 77.36 | 0.82 | 76.54 | 4.79 | 54.28 |

The three rounds matched 382, 378 and 382 letters. The table weights rounds equally and calculates Gap before rounding. QAMC leads Des2Gen by 10.06 percentage points on Joint. Des2Gen has higher AAR. On all assignments QAMC passes 628 letters with four unknown and Des2Gen passes 508 with 24 unknown. The delivered difference ranges from 96 to 124 additional passes. A missing selector exhausted all three attempts. Replaying the receipts reproduced all 3,482 scores and all 28 terminal failures. Round 1 is identical to the archived interim ledger.

## Drafts on the assigned grid

Exactly 40 QAMC answers differed from their draft in UTF-8 bytes, including 27 delivered passes. All were on the direct route. Both baselines have byte-identical drafts and deliveries for every valid draw. We allow either draft outcome for all 40 changes and all 28 missing letters. The waiver ignores applicable bold requirements in the existing grades and keeps other criteria fixed. It leaves the requests and writer inputs intact.

| Scoring | Route | N | QAMC | Des2Gen | Selectivity | QAMC minus Des2Gen (pp) | QAMC minus Selectivity (pp) |
|---|---|---:|---:|---:|---:|---:|---:|
| Joint | Direct | 468 | 309–349 | 291–301 | 183 | 1.71 to 12.39 | 26.92 to 35.47 |
| Joint | Model | 702 | 292–296 | 217–231 | 130 | 8.69 to 11.25 | 23.08 to 23.65 |
| Joint | All | 1,170 | 601–645 | 508–532 | 313 | 5.90 to 11.71 | 24.62 to 28.38 |
| Waiver | Direct | 468 | 310–350 | 319–329 | 243 | −4.06 to 6.62 | 14.32 to 22.86 |
| Waiver | Model | 702 | 309–313 | 224–238 | 131 | 10.11 to 12.68 | 25.36 to 25.93 |
| Waiver | All | 1,170 | 619–663 | 543–567 | 374 | 4.44 to 10.26 | 20.94 to 24.70 |

For all 468 direct pairs, a reconstructed Selectivity writer request becomes the QAMC request by removing inapplicable preference lines. The model, sampling parameters, prompt layout and remaining text match. The samples are independent draws. This comparison includes the effect of shortening the record list. Des2Gen and the model-based path use different prompts.

## Sensitivity

For QAMC minus Des2Gen the outer request-bootstrap interval is [2.99, 14.96] points for Joint and [1.45, 13.33] for the waiver. Omission of one profile can reduce the waiver lower bound to zero. The direct route alone has an inconclusive waiver contrast against Des2Gen. Its waiver contrast against Selectivity has an outer interval of [6.62, 29.06]. The model route has an outer interval of [6.13, 16.24] against Des2Gen under the waiver.

Four profiles have no applicable bold requirement. On those 468 draws the QAMC minus Des2Gen bounds are 4.91 to 7.48 points, with an outer interval of [−0.43, 12.61]. Just one of these profiles takes the direct route. On its 117 draws the two methods pass 58 and 59. Restricting the population answers a different question from changing a scoring rule.

Each of 10,000 resamples draws 39 whole requests with replacement, carrying all ten profiles and three draws together. The sensitivity intervals use the lower and upper resampled endpoints at 2.5% and 97.5%. The profiles stay fixed.

## Verification

The [anonymous ledger](all_rounds.json) retains route, profile and draw alignment. The [delivery summaries](settlement.json) contain only counts and scores. See [replay instructions](README.md). Run `python -B analyze.py all_rounds.json` for the whole grid, individual rounds, natural bold strata, request resampling and leave-one-profile checks. Run `python -B display.py all_rounds.json settlement.json` for paired coverage and the figure rows.
