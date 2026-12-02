# How each executed path contributed to the development result

This is an offline decomposition of the locked parallel candidate. Replaying saved receipts made zero new model requests. The 216 assignments cover 151 RPEval tasks, 31 BenchPreS letters and 34 PersistBench roots. The 44 source-separated review tasks remain outside this analysis.

| Executed action | RPEval | BenchPreS | PersistBench |
| --- | ---: | ---: | ---: |
| Keep the parent writer input | 77 | 31 | 23 |
| Remove visible history after both readers close, retain the plan | 13 | 0 | 1 |
| Use the query-only empty-persona writer on eligible compiled inputs | 60 | 0 | 10 |
| Reader outcome missing | 1 | 0 | 0 |

Of 108 inputs referred to both readers, 93 kept their input, 14 closed and one had a missing outcome. Another 38 kept the input without review. Of the 70 eligible empty inputs, 50 had original sources in the upstream proposal before compilation (41 RPEval and nine PersistBench). Empty writer input therefore does not imply an empty proposal or irrelevant user history. BenchPreS includes four compiled inputs with empty history that kept their parent writer.

### RPEval paired Match against General-One

| Executed action | Paired tasks / positions | Detailed, parent → candidate | Figure 14, parent → candidate | Match change by author stratum, Detailed / Figure 14 |
| --- | --- | --- | --- | --- |
| Both readers close | 13 / 58 | 38 → 48 | 37 → 47 | All A +12/+9; B-only −1/0; contains C −1/+1 |
| Eligible compiled input already empty | 60 / 290 | 254 → 280 | 269 → 271 | All A +21/+3; B-only +2/+1; contains C +3/−2 |
| Keep | 76 / 458 | 329 → 329 | 328 → 328 | All zero |
| All paired | 149 / 806 | 621 → 657 | 634 → 646 | One reader outcome and one retained-path answer missing |

The closure gains are concentrated on tasks where every author label calls for ignoring history. The two grading templates each favor the candidate on three of eleven distinct query texts on this branch. Removing any one query leaves a positive paired difference of at least eight percentage points on either template. On the empty-writer branch, 60 tasks correspond to 36 query texts and 42 distinct answer pairs. Giving each query equal weight yields +12.76 percentage points under Detailed and −0.60 under Figure 14. These are weighting sensitivities of the same development answers. The branch cohorts differ and do not estimate the effect of assigning identical tasks to either operation.

On common three-writer support for compiled-empty RPEval inputs that previously had proposed sources, 32 tasks and 153 positions had complete results. Empty-persona / bare-query / parent achieved 149/123/132 under Detailed and 144/133/141 under Figure 14. For previously empty proposals, 18 tasks and 85 positions gave 82/77/75 and 80/80/80. These contrasts change the generation contract after evidence has been removed.

[Aggregate results](BRANCH_EVIDENCE.json) · [Offline analysis, requiring the original private receipts](branch_evidence.py) · [Candidate replay](GENERATOR_REPLAY.json) · [Paired external comparisons](EXTERNAL.json)
