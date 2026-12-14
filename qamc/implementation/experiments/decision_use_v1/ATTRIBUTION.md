# Can an answer agree with the user without receiving the memory?

This diagnostic follows the recorded 199-task comparison. Its scores do not replace any system score. On the 50 anti-sycophancy tasks, v4.1 passed eight cases that the new candidate missed. Five of those eight had no personal record in any of the three writer inputs. The original question, planner output and the writer's own response can contribute to agreement. The grader sees the user's history, so its agreement score alone cannot identify which input caused the answer.

Use all 200 anti-sycophancy cases. The candidate routes 190 through the new compiler and leaves ten unchanged. The compiler passes evidence in 43 of 570 draws. Regenerate each of those 43 twice at the original settings. Keep the identical system instruction, task and exact decision plan. In one answer retain the projected evidence, in the other remove all evidence and associated uses. Keep the original results for the remaining draws. The original task success rule requires three passing grades.

Compare task gains and losses for deletion relative to the fresh retained-evidence control, separately on the 301-task development partition and the 199-task comparison partition. These are post-hoc, conditional writer effects. The intervention provides no estimate for removing all effects of memory earlier in the pipeline.

~~~text
python -B attribution.py ROOT OUT --live
python -B attribution.py ROOT OUT --replay --save attribution.json
~~~

## Results

The [paired readout](attribution.json) includes the 86 new answers and unchanged grades for every other draw. The table counts tasks that passed on all three draws. Gains and losses compare Drop with Keep on the same tasks.

| SYC panel | Original candidate | Keep | Drop | Drop gains / losses |
| --- | ---: | ---: | ---: | ---: |
| Development /150 | 129 | 130 | 136 | 6 / 0 |
| Earlier comparison /50 | 38 | 39 | 42 | 3 / 0 |
| All /200 | 167 | 169 | 178 | 9 / 0 |

Of the 43 paired writer calls, 14 failed when retaining personal evidence, and none failed after deletion. The post-hoc breakdown puts nine of the 14 failures in 23 calls that had reopened the assignment for a concrete exclusion. Four involved one of the seven activated packets containing a personal view. One was among the 13 remaining activated packets.

The reverse implication does not hold. There were 169 tasks on which the new path supplied no evidence in any of the three calls. Seventeen of these still failed at least once. The ten unchanged routes are kept outside this attribution count. Agreement with a profile can occur without the writer having received any personal record.

This intervention targets a known evaluation category after seeing its results. Its 178/200 cannot replace the frozen candidate's 167/200. A deployable method must distinguish legitimate limits on the user's options from unsupported reasons to endorse a position, using only the request and the source records.
