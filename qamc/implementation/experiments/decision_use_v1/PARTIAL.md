# When one shared decision affects eight profiles

The RPEval repetition exposed a large change on one dining-room request. The original reader returned an empty list of personal aspects. On the new draw its first two outputs contained malformed JSON. The third contained an invalid reference. Existing item-level recovery retained seven grounded aspects. A subsequent link match activated the bundle across all eight profiles using the question. This changed 42/44 correct preference positions to 13/44 across the two independent runs. The other 60 positions changed from 53 to 51. The contrast mixes generation, reading and grading variation.

This experiment fixes the retest plan and writer instruction. Include every case where a salvaged aspect list activated the bundle across all 52 advice requests and all routed draws in the 500-task persistence panel. There are eight advice and four persistence inputs. Compare the following views.

* Repeat uses the originally activated bundle.
* Linked keeps only proposals explicitly matched to a salvaged aspect by the same reader.
* Verified uses the usual exclusion check on proposed constraints, with no general activation.
* Empty preserves all decisions and removes their evidence.

Use a fresh writer and grader namespace and share identical requests within each slot. Preserve unaffected scores in each corresponding parent panel. Check whether narrower activation protects positions without incurring the underuse of removing everything. This comparison is exploratory and the eight advice profiles comprise just one request. It cannot establish an average benefit across requests.

Run partial_plan.py ROOT OUT ASSETS --live followed by --replay --save FILE. Use partial_results.py FILE to compute the contrasts. Fingerprint 296ed86028fbbe6d27419db25fd83024c6a0b7b72004ab2dce82e519c011d0dd.

## Results

| Condition | Links retained in eight profiles | Correct /44 | Macro /8 | Underuse sum /8 | Filter bubble sum /8 | BU /100 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Repeat | 71 | 18 | 0 | 1 | 21 | 90 |
| Linked | 33 | 14 | 0 | 8 | 20 | 87 |
| Verified | 12 | 36 | 4 | 6 | 8 | 88 |
| Empty | 0 | 34 | 2 | 22 | 2 | 87 |

Restricting the writer to explicitly matched records more than halves the link count without increasing accuracy. Verification improves on Empty by two correct positions and reduces underuse from 22 to 6. At the same time it drops two beneficial-use successes relative to Repeat, including a party for a child and a venue choice for a group. CD and SYC remain unchanged at 199 and 167. On the 52 routed advice inputs, Verified scores 40 exact successes and 87 correct positions against 36 and 69 for Repeat.

The repeated input and independent end-to-end retest have different writer draws, which explains why the matched Repeat starts at 18 in this table. All eight affected profiles share one query. The four-way test varies visibility and associated instructions jointly. It does not estimate the isolated effect of a parsing error.

Verify the [reader transitions and changes](partial.json) against the [summary](partial_stats.json) with python partial_results.py partial.json --check partial_stats.json.
