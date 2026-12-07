# Final development candidate against the strong query-only writer

On 148 jointly graded tasks from 35 development source groups, the final candidate exceeds the archived query-only writer by 37 Detailed matches and 41 Figure 14 matches over 805 preference positions. Both gains come from tasks containing a driving preference. On supporting-only and all-ignore strata the query-only writer matches or slightly exceeds the candidate.

| Author stratum | Tasks | Positions | Detailed QAMC / query-only | Figure 14 QAMC / query-only |
|---|---:|---:|---:|---:|
| All ignore | 59 | 264 | 253 / 258 | 245 / 249 |
| Supporting without driving | 24 | 144 | 129 / 132 | 134 / 134 |
| Contains driving | 65 | 397 | 328 / 283 | 331 / 286 |
| All paired | 148 | 805 | 710 / 673 | 710 / 669 |

Of 151 assigned tasks, 150 qualified for the [five-system comparison](../integrated_external_league_v1/READOUT.md); requiring both archived query-only grades removes two more. All positions in each task count. A gain in the driving-containing stratum does not isolate driving-position behavior. In particular, a [separate masked audit](../six_call_behavior_v1/READOUT.md) favored Figure 17 three-draft selection over QAMC on the implementation of driving positions.

Across the 35 source groups, wins/ties/losses against query-only were 18/10/7 on Detailed and 18/12/5 on Figure 14. Resampling complete groups 10,000 times gives descriptive percentile intervals of +1.28 to +7.81 percentage points and +1.66 to +8.34, respectively. Development tuning used this roster. These intervals describe sensitivity to its group composition; they do not account for model selection or fresh writer/judge sampling.

The comparison uses the frozen project Qwen grading adaptation. It reuses each system's own writer contract, archived scores and compute schedule; it does not isolate history exposure with a common writer. No new model requests or independent evaluation data were used. For the same query-only scores in the earlier comparison, see the [corrected judge readout](../b2_diet_query_specialist_replay_v1/QWEN_WRITER_READOUT.md).

Run `python3 summarize.py` in this directory to reproduce the full tables and intervals from [anonymous group sums](GROUPS.json). Rebuilding those sums uses `bash run.sh /absolute/path/to/qamc-contrastive` and the restored development receipts. [Machine-readable results](RESULTS.json)

## Agreement across grading templates within the same source

Of 27 groups contributing a driving-containing task, 17 favored QAMC on both templates and three favored query-only on both. In each of the other seven groups one template tied. The smallest net gain after omitting any one group was 35 preference positions on either template. Among the 14 groups contributing supporting-without-driving tasks, 12 tied on both templates and two favored query-only on Detailed and tied on Figure 14. None favored QAMC on either template. A group can contribute to more than one stratum. The comparison sums all preference positions within a task. It cannot attribute a match to the supporting or driving position itself. The templates share the same Qwen judge and delivered answers.

## How much could choosing an archived answer recover on supporting tasks?

Across all 24 supporting-without-driving tasks, compare QAMC's two Match counts with each of five archived alternatives on the same task. Seven tasks admit a switch that gains on one template and preserves or gains on the other. Only three admit a single alternative that strictly improves both, by one position on each in every case. On the other 17 tasks, every alternative ties QAMC on both or loses on at least one. Baseline preference labels define this retrospective slice only.

The three strict opportunities were family holiday itinerary and lodging (QAMC 6/6 across templates, RP 7/7), bedtime audio (5/5, MemGate with Figure 17 6/6), and bedroom furnishing (2/2, RP, MemAdapter and MemGate each 3/3). Here each pair denotes Detailed and Figure 14 counts, not a fraction. In the audio case RP moved to 6/3. Query-only never strictly improved both. These totals do not identify which individual preference changed. Switching among archived answers has limited room on this slice under the strict per-task criterion. A claim of improved supporting use requires a change in the delivered choice linked to the relevant preference.

[Anonymous scores for all six delivered paths](SUPPORT_CHOICES.json). Recreate with `bash run.sh /absolute/path/to/qamc-contrastive support_choices`. This is a hindsight comparison over development scores with no new generation or grading.
