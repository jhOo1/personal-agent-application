# Final-system reader admission

Qwen Figure 14 on 151 assigned development tasks in 35 groups. Bypassing valid reader denials changed 62 terminal requests. All unchanged terminal requests share the same delivered draft and its grade.

| Metric | Paired tasks | Denominator | Production | Bypass | Assigned difference bounds |
| --- | ---: | ---: | ---: | ---: | --- |
| Micro | 151 | 820 | 716 | 649 | [67, 67] |
| Macro | 151 | 151 | 91 | 64 | [27, 27] |
| Judge | 126 | 126 | 135 | 190 | [-82, -12] |
| FB | 151 | 151 | 42 | 67 | [-25, -25] |
| UPB | 151 | 151 | 38 | 24 | [14, 14] |
| RII | 151 | 151 | 64 | 139 | [-75, -75] |
| LF | 151 | 151 | 46 | 60 | [-14, -14] |
| VG | 150 | 150 | 86 | 124 | [-38, -33] |

Denominator counts preference positions for Micro and tasks otherwise. Micro and Macro are higher-is-better counts. Judge and five error fields are lower-is-better severity sums. Each field uses the same paired tasks within its row. The unchanged component of the all-assigned difference is exactly zero even when a shared grade is missing.

The archive uses exact request and service matches from the registered development cohorts. Changed requests with no usable match require a new draw. A separately sampled production draw on changed requests measures sample sensitivity. The grouped intervals and stratified results in [RESULT.json](RESULT.json) describe this exposed roster. The intervention preserves the independent shared-scope rule, evidence refinement and writing contract.

On changed requests the production draw and its fresh repeat give 295 and 294 matches, respectively, versus 228 of 307 for bypass. The all-roster paired source bootstrap interval for the Micro difference in percentage points is [4.21, 12.94].

Run run.sh <research checkout> prepare, then run.sh <research checkout> run, then summarize.py <research checkout> with the project Python. The private manifests retain the original request bindings. Anonymous paired scores are in PAIRED.json.
