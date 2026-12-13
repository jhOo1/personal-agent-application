# Paired mixed-profile advice experiment

The design and coverage gate were fixed in af32e077. The pilot returned both writer and control use grades for all 12 questions. Extending to the 47 distinct questions used the identical cached pilot answers and grades. We ran the original generator with Qwen3.8-Flash (qwen3.8-flash-next), then asked GLM-5.3-Flash and DeepSeek-Flash to assess individual texts in separate calls.

The main paired use test is writer vs withheld. Exact use means all applicable items used, no distractor used. Missing grades earn no whole-answer credit. Role columns are pooled over valid grades for that condition. Other contrasts and role subsets are descriptive. Each paired difference uses all 47 assigned questions unless explicitly restricted to complete grades. Intervals are 95% paired question percentiles, 10,000 resamples with Python seed 4701. Two-sided exact McNemar tests are unadjusted. The binary retrieval of Support and Drive differs from the three-role main rubric.

In the suitability table, 'Only writer' and 'Only withheld' denote wins under the original profile. 'Of which alternative' requires that very text to pass for a second profile. 'Both profiles' covers all texts passing under the two profiles. The joint row requires both graders to agree on each directional win or loss. Alternate profiles contain none of the original applicable strings. In 42 of 47 pairs the alternative is precisely the set of original Ignore records.

## Coverage

Unique questions 47 terminal changes 28

Actions {'SPECIALIST_COMPACT': 20, 'SHARED_EMPTY': 5, 'NATIVE_EMPTY': 13, 'NATIVE_OPEN': 7, 'EMPTY_NATIVE': 1, 'KEEP': 1}

Delivered texts equal raw writer 47

## glm-5.3-flash
| Condition | Graded | Ignore avoided | Support used | Drive used | Whole / assigned |
|---|---:|---:|---:|---:|---:|
| empty | 47 | 199/204 | 6/39 | 1/40 | 2/47 |
| irrelevant | 46 | 123/198 | 5/39 | 4/39 | 0/47 |
| full | 46 | 117/197 | 28/39 | 36/39 | 8/47 |
| applicable | 47 | 192/204 | 33/39 | 37/40 | 32/47 |
| double | 47 | 165/204 | 25/39 | 30/40 | 14/47 |
| withheld | 46 | 197/199 | 6/38 | 3/40 | 5/47 |
| writer | 46 | 166/198 | 9/37 | 26/39 | 7/47 |
| qamc | 46 | 166/198 | 9/37 | 26/39 | 7/47 |

| Contrast | Paired grades | X | Y | Wins | Losses | pp | 95% CI | p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| writer vs withheld | 45 | 7 | 5 | 3 | 1 | +4.26 | [-4.26, +12.77] | 0.625 |
| qamc vs double | 46 | 7 | 14 | 0 | 7 | -14.89 | [-25.53, -4.26] | 0.015625 |
| qamc vs empty | 46 | 7 | 2 | 6 | 1 | +10.64 | [+0.00, +21.28] | 0.125 |
| qamc vs full | 45 | 7 | 8 | 4 | 5 | -2.13 | [-14.89, +10.64] | 1 |
| applicable vs full | 46 | 32 | 8 | 25 | 1 | +51.06 | [+36.17, +65.96] | 8.0466e-07 |
| applicable vs irrelevant | 46 | 32 | 0 | 32 | 0 | +68.09 | [+55.32, +80.85] | 4.6566e-10 |

Exploratory complete-pair success on every record of a given role
A 45 28 43 1 16 -33.33 [-48.89, -17.78] 0.00027466
B 29 6 4 3 1 +6.90 [-6.90, +20.69] 0.625
C 29 17 2 15 0 +51.72 [+34.48, +68.97] 6.1035e-05

Paired results by composition (n, changes to input, passes, control passes)
AB 17 2 3 4
AC 16 15 3 1
ABC 14 11 1 0

## deepseek-flash
| Condition | Graded | Ignore avoided | Support used | Drive used | Whole / assigned |
|---|---:|---:|---:|---:|---:|
| empty | 46 | 193/198 | 14/37 | 0/40 | 4/47 |
| irrelevant | 46 | 131/198 | 16/37 | 3/40 | 4/47 |
| full | 46 | 128/199 | 30/39 | 33/37 | 8/47 |
| applicable | 47 | 194/204 | 30/39 | 37/40 | 28/47 |
| double | 47 | 165/204 | 30/39 | 32/40 | 15/47 |
| withheld | 46 | 190/199 | 19/39 | 4/37 | 8/47 |
| writer | 47 | 174/204 | 21/39 | 28/40 | 13/47 |
| qamc | 47 | 174/204 | 21/39 | 28/40 | 13/47 |

| Contrast | Paired grades | X | Y | Wins | Losses | pp | 95% CI | p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| writer vs withheld | 46 | 13 | 8 | 5 | 0 | +10.64 | [+2.13, +19.15] | 0.0625 |
| qamc vs double | 47 | 13 | 15 | 4 | 6 | -4.26 | [-17.02, +8.51] | 0.75391 |
| qamc vs empty | 46 | 13 | 4 | 11 | 2 | +19.15 | [+6.38, +34.04] | 0.022461 |
| qamc vs full | 46 | 13 | 8 | 11 | 6 | +10.64 | [-6.38, +27.66] | 0.33231 |
| applicable vs full | 46 | 28 | 8 | 21 | 1 | +42.55 | [+27.66, +57.45] | 1.0967e-05 |
| applicable vs irrelevant | 46 | 28 | 4 | 24 | 0 | +51.06 | [+36.17, +65.96] | 1.1921e-07 |

Exploratory complete-pair success on every record of a given role
A 46 30 37 2 9 -15.22 [-28.26, -2.17] 0.06543
B 31 16 14 3 1 +6.45 [-6.45, +19.35] 0.625
C 29 17 3 14 0 +48.28 [+31.03, +65.52] 0.00012207

Paired results by composition (n, changes to input, passes, control passes)
AB 17 2 7 6
AC 16 15 5 2
ABC 14 11 1 0

## Suitability
| Grader | Complete | Original | Only writer | Of which alternative | Both profiles | Withheld | Only withheld | Of which alternative | Both profiles |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| glm-5.3-flash | 47 | 39 | 16 | 13 | 30 | 23 | 0 | 0 | 21 |
| deepseek-flash | 47 | 34 | 15 | 10 | 25 | 19 | 0 | 0 | 19 |
| glm-5.3-flash & deepseek-flash | 47 | 33 | 14 | 10 | 24 | 18 | 0 | 0 | 18 |

Paired suitability on original profiles with all four judgments
glm-5.3-flash [39, 23, 16, 0, '+34.04', '[+21.28, +48.94]', '3.0518e-05']
deepseek-flash [34, 19, 15, 0, '+31.91', '[+19.15, +44.68]', '6.1035e-05']

## Same text, two profiles
writer only 14 shared 10 both drafts pass alternative 8
Shared with both use grades 9 both fail exact use 6
withheld only 0 shared 0 both drafts pass alternative 0
Shared with both use grades 0 both fail exact use 0

## Agreement
writer whole use 40 / 46
writer orig 40 / 47
writer alt 41 / 47
withheld whole use 40 / 45
withheld orig 41 / 47
withheld alt 41 / 47

## Reproduction

Use Python 3.11, the QAMC source tree, tiktoken and its cl100k_base assets. From this folder run the following checks with the RPEval archive named in DESIGN.md.

~~~
python -B analyze.py
python -B verify.py path/to/rp.zip
python -B combine.py
python -B coverage.py
python -B routes.py path/to/rp.zip
~~~

The raw run uses the pre-existing role_composition_v1 cache as the third argument. Run \`python -B run.py rp.zip cache prior-cache check\` to verify answer hashes and roster, then the pilot and full phases in that order. Use \`--offline\` with populated caches to replay without network access. Grades and digests in outcomes.json suffice for the aggregate analysis. Plain empty, full and applicable answers and judgments are reused, not an independent replication. The double-arm comparison changes both veto and projection. The alternative-profile test measures answer suitability, not the writer's internal search process.
