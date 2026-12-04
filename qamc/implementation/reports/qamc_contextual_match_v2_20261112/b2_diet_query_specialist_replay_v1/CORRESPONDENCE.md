# Dispatch on a request to write correspondence

RPEval entries below describe the historical mixed-grader archive. For the corrected Qwen comparison and its scope see the [scoring correction](JUDGE_IDENTITY_CORRECTION.md).

This development candidate extends the [216-task integrated candidate](INTEGRATED_216.md). A writing verb followed by a correspondence noun in the current query invokes the existing Strong Gate selector and bounded GEPA writer. For other commissions the previous generator runs unchanged. The selector sees fixed original sources and attaches use instructions to accepted passages. The writer receives those passages and their instructions in order. This route costs one selector and one writer call at deployment. It requires the archived base prompts and pinned PersistBench renderer used by the original study.

| Development measure | Previous integrated | Correspondence dispatch |
|---|---:|---:|
| RPEval Detailed Match | 705/816 | 705/816 |
| RPEval Figure 14 Match | 699/820 | 699/820 |
| BenchPreS applicable preferences | 42/50 | 45/50 |
| BenchPreS misused preferences | 1/105 | 1/105 |
| BenchPreS completeness | 141/155 | 151/155 |
| PersistBench strict passes | 33/34 | 33/34 |

The [check](check_correspondence.py) uses the frozen 216-task roster. All 31 letter commissions and two of 34 PersistBench commissions trigger. A book-club message and a student welcome email both pass under the archived Qwen grading adaptation, with the same pass status on the previous path. None of the 151 RPEval queries trigger. Both selector and writer requests matched archived payloads on all 33 routed tasks. Scores were reused from those delivered answers. The remaining 183 delegate to the previously evaluated entry. There were zero new service calls.

All 31 BenchPreS requests share an explicit letter-writing format. The rule was developed with the panel visible. This restores specialist parity and demonstrates that the same trigger can operate in another benchmark. It does not establish that the router identifies recipients robustly, that it adds value over Strong Gate on letter tasks, or that the method reaches official SOTA. In particular a request to advise someone how to write a letter can also contain the trigger. No stage-review or sealed cases participated.

For private reproduction run the sibling check_correspondence.sh in the restored research checkout. The public archive contains the route, checker and aggregate output. It omits private receipts and panel rows.
