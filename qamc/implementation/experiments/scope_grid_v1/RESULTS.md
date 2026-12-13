# Paired decisions and access allocation

The 16 new menu pairs were fixed in 283d9ada. The four-pair pilot returned eight valid choices per arm. The main run includes those eight profiles, replayed without new model calls. The saved response to one Empty request was not a single label and was reused for both members of a pair. Both assignments count as errors. All other choices parsed.

| Input | Correct /32 | Both /16 | Required visible | Preference visible | Other records /64 | Preference on both, one, neither side /16 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Empty | 9 | 0 | 0 | 0 | 0 | 0, 0, 16 |
| Full | 32 | 16 | 32 | 32 | 64 | 16, 0, 0 |
| Prior Drive | 22 | 6 | 32 | 15 | 0 | 4, 7, 5 |
| Drive + Support | 32 | 16 | 32 | 32 | 0 | 16, 0, 0 |
| Before projection, records only | 29 | 14 | 27 | 26 | 35 | 12, 2, 2 |
| Kept records | 29 | 14 | 26 | 25 | 34 | 11, 3, 2 |
| Compiled | 28 | 13 | 26 | 25 | 34 | 11, 3, 2 |
| Deployed | 26 | 12 | 26 | 25 | 34 | 11, 3, 2 |

The planned writer with compiled evidence wins nine and loses two pairs to Prior Drive (two-sided exact paired p = .0654), wins none and loses three to either Full or Drive + Support (p = .25). The three changed packets lose one secondary preference, one perk and one hard condition. With records alone the selected option stays correct in all three. Adding linked instructions costs one correct choice. With both needed records present, the planned writer makes 24 correct choices in 24 cases. Four of eight choices still pass with one or both sources absent. The original deployed path makes one error even with both present. The test distinguishes evidence coverage, incidental matches and realization.

Run `python -B analyze_grid.py` here to reproduce the counts in grid_results.json. The anonymous decisions retain input and answer digests, choices and visible record IDs. Private receipts can be checked with `python -B run_grid.py main ROOT`. The real runs made 266 transport attempts including a transient 503. 265 succeeded. At peak 21 were in flight. The 24-profile stage averaged 49.32 successful replies per minute with 7.83 s median latency and 30.80 s p95. No 429 or timeout was observed. Peak rolling starts per credential were 20, 20 and 20. The other job remained suspended.

## Fixed opening count

This separate post-hoc comparison reuses the original Full and Empty answers for 19 screened questions. Under each question, keep the number of nonempty inputs fixed and reassign the openings uniformly among the three profiles. There are 16 questions with one opening, two with zero and one with two, giving 18 of 57 profiles access. The exact reference has 129,140,163 assignments. Convolving per-question score counts makes enumeration tractable.

| Metric | Grader | Actual | Mean under random allocation | Assignments matching or exceeding the observed count |
| --- | --- | ---: | ---: | ---: |
| Suitable | GLM | 54 | 49.67 | 754,515 |
| Suitable | DeepSeek | 49 | 43.67 | 148,716 |
| Exact use | GLM | 24 | 24.67 | 96,254,244 |
| Exact use | DeepSeek | 28 | 26.00 | 27,702,729 |

The baseline fixes the number of profiles, records, question, writer and plan. Token lengths and model execution cost may differ. These comparisons quantify how well access targets gains on saved responses. They do not establish an advantage over the first reader. See allocation_results.json for a parallel first-reader comparison and sensitivity to including the fourth profile. Call `allocation.report(Path('../profile_switch_v1'))` to regenerate all cells in this directory.
