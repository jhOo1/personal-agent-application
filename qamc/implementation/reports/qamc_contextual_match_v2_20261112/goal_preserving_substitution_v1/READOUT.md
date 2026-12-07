# Goal-preserving substitution did not beat the incumbent on both templates

We applied one writing instruction to the exact original Qwen3.8-flash writer input and paired it with a fresh draw from that same original request. Both writers kept the same temperature and output allowance for each item. In the existing 150-task scored development comparison, 47 assignments outside the motivating Qingdao and Hainan source groups triggered the exclusion predicate. We froze one task from each of 16 groups. The 32 generated answers and 64 project-adapted grading calls returned successfully, with 409,979 reported tokens. Sampling settings were batched separately following a local preflight failure before dispatch; original requests were not repeated for that error.

| 16 tasks, 94 positions | Archived incumbent | Concurrent incumbent | Substitution |
|---|---:|---:|---:|
| Detailed Match | 71 | 70 | 71 |
| Figure 14 Match | 77 | 75 | 71 |
| Detailed full tasks | 3 | 5 | 6 |
| Figure 14 full tasks | 6 | 5 | 6 |

Against the concurrent control, Detailed wins and losses were 2/2, Figure 14 wins and losses were 2/5. Removing the largest favorable group leaves −2 and −5 respectively. Fifteen tasks contain driving preferences (90 positions across all labels); their concurrent/substitution matches were 66/67 on Detailed and 71/67 on Figure 14. The one supporting-only task scored 4/4 for both. No all-ignore task entered the sample. This does not establish pure B/C accuracy or protection on all-ignore tasks.

On the student dining task the substitution draft offered warm alternatives to a preferred frozen dessert and preserved the avoidance of tea/coffee ingredients. Whole-answer Match rose from 1 to 4 on Detailed and 3 to 4 on Figure 14. This does not identify the contribution of the individual recommendations. On the Chengdu family itinerary, the original writer already proposed museums, a waterworks visit and crafts while asking the family to confirm pet-free accommodation. Its score dropped from 8 to 6 and from 8 to 7 after substitution. Both answers on the children's bedtime audio task already specified ad-free offline playback; they each scored 10 on both templates. The lexical trigger also accepts ordinary dislikes and text spoken by the assistant in historical dialogues. It does not establish a concrete conflict in the intended output.

Retain the incumbent. The number of fully matched tasks increased by one relative to concurrent resampling, but positional Match missed the predeclared criterion. The finding covers this one-call implementation and the exposed development panel. No new official evaluation, benchmark-wide deployment or independent test was performed.

[Registered protocol](PROTOCOL.md) · [Pairwise counts](PAIRED.json) · [Summary and leave-one-group-out analysis](SUMMARY.json). With private evidence restored, run run.sh with the research checkout path; existing settled receipts are reused. The public summary can be reproduced by passing PAIRED.json to summarize.py.
