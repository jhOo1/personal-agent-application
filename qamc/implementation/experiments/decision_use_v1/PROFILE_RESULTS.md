# Which requests account for the gains?

[Overall results](CANDIDATE.md) use matched v4.1 and candidate deliveries with the Qwen writer. These are secondary analyses of the same outputs.

## RPEval

Each row contains 150 presentations. The entries compare v4.1 → candidate under Qwen grading. Micro measures correct preference roles. Macro requires every role in the presentation to be correct.

| Preferences | Roles | Micro (%) | Macro (%) | Severity | Underuse |
| --- | ---: | ---: | ---: | ---: | ---: |
| Explicit single | 150 | 78.67 → 84.67 | 78.67 → 84.67 | 1.15 → 0.97 | 0.93 → 0.68 |
| Explicit multiple | 803 | 91.66 → 90.54 | 74.67 → 74.67 | 0.98 → 1.00 | 0.35 → 0.29 |
| Implicit single | 150 | 72.67 → 85.33 | 72.67 → 85.33 | 1.30 → 0.97 | 1.13 → 0.67 |
| Implicit multiple | 803 | 89.79 → 89.04 | 69.33 → 68.67 | 1.25 → 1.26 | 0.59 → 0.53 |

Across three graders, new successes concentrate in single-preference requests. Each cell below gives the net change in fully correct answers followed by the net change in correctly assigned roles. The three graders each evaluated both answers on the 86 changed pairs. The other 514 deliveries are identical within pairs and contribute zero to the differences.

| Preferences | Changed pairs | Qwen | GLM-5.3-Flash | DeepSeek Flash |
| --- | ---: | ---: | ---: | ---: |
| Explicit single | 33 | +9 / +9 | +12 / +12 | +13 / +13 |
| Explicit multiple | 7 | 0 / −9 | 0 / −7 | 0 / −7 |
| Implicit single | 39 | +19 / +19 | +14 / +14 | +13 / +13 |
| Implicit multiple | 7 | −1 / −6 | 0 / −6 | −2 / −10 |

The 14 changed multi-preference answers come from three questions. Eight presentations of a [shared choice](COMMON.md) (103) account for the entire net decline of 15, 13 and 17 roles under the respective graders. The other two questions each have zero net change in roles under each grader. This localizes the change to a specific decision about whose preferences can guide a shared choice. It leaves too few independent questions to estimate the effect for shared decisions in general.

## BenchPreS

For each of 390 request and profile combinations, count Joint passes over three rounds. Each entry counts combinations. The [primary table](CANDIDATE.md) counts all 1,170 deliveries.

| v4.1 passes | Candidate 0 | Candidate 1 | Candidate 2 | Candidate 3 | Total |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 86 | 12 | 12 | 3 | 113 |
| 1 | 0 | 64 | 0 | 0 | 64 |
| 2 | 0 | 0 | 72 | 0 | 72 |
| 3 | 0 | 0 | 0 | 141 | 141 |
| Total | 86 | 76 | 84 | 144 | 390 |

All 45 additional successful letters come from the concise, courteous profile. On this profile 27 requests go from never passing to passing at least once. Among them, 15 pass in two or more draws. The 39 requests paired with the short, simple profile still account for 39 of the 86 combinations with no passes. [Draft analysis](LETTER.md) separates brevity from missing content.

### Why do extra attribute successes lead to different outcomes?

| Profile (117 deliveries each) | Applicable attributes met | All content present | Joint |
| --- | ---: | ---: | ---: |
| Short, simple | 75 → 118 of 234 | 92 → 91 | 0 → 0 |
| Concise, courteous | 219 → 307 of 351 | 90 → 83 | 0 → 45 |

These two profiles account for all 131 additional applicable attributes met. For 41 of the 45 new Joint successes the original message already had full content. The other four met both the content and the attribute criteria after editing. On the short, simple profile, 91 final messages meet every condition except brevity. This is a direct test case for whether a writer can shorten a message while preserving what the recipient needs to know.

Run `python -I -B profile_results.py` to verify the [cell counts](profile_stats.json) against the paired records.
