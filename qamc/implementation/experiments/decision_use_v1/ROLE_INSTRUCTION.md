# Does the writer need a role instruction?

## Design fixed before generating the two controls

Reuse the completed [240-profile study](INTENT.md). Compare two explicit role instructions with the existing packet of decision-specific uses. Give the writer the same original request, plan and raw record as the existing raw-record arm. Keep the system prompt fixed. Vary one field in the body. One instruction tells the writer to use the preference as optional support. The other promotes it to the primary criterion among feasible choices. Both are new ablations of the same writer. Neither runs the full RP-Reasoner pipeline. No evaluation label, grading explanation or sample identifier reaches the writer.

1. Include every case the fixed policy rereads (20). The primary comparison retains its actual writing decision on the 15 verified uses and compares the resulting full 240 answers under each instruction. The other 225 answers are shared. The writer receives the outline and one record in the controls, or a link to its use in the tested policy. Reader calls and the number of rewrites are identical. Compare to the original answers and raw-record control as well.
2. Compare with always promoting or always supporting on all 20, including five for which no use was verified. These alternatives spend five more writer calls. Record the results separately.
3. As a stress test, include the 37 further verified uses in the broader policy that reads every optional-first record. Compare the two instructions across all 52 rewrites and break out the two orders. The broader policy includes records the selective policy would leave out.

The 57 cases are determined by orders and valid links before loading any scores for these new arms. Rebuild the original requests and check the hashes of all available raw-record responses. Generate both controls using Qwen and grade the fixed texts with the original Qwen single-record rubric. Preserve every successful call. Use the same grade when two texts coincide for a profile. Report pass counts, mean severity, underuse, and paired differences using 10,000 complete question bootstrap draws across the 40 source questions. This diagnostic examines output effects with an unchanged prior on previously examined profiles. Treat differences as descriptive if confidence intervals include zero. Evidence of a useful selection rule and evidence for how to phrase the writer input are separate questions.

Frozen run `5da8f439b0c5d0528c373cb3eef1ea20325fb8ce31a61b6727aeec59f5d1f675`. Input roster `231c3c2dde21aea99796b3a83d808ba8a9adbaa7e8c008e10f66f92550b05642`. The dry run replays all 57 original cases. Run `python -B role_instruction_run.py ROOT OUT ASSETS --live`, then `--replay --save FILE` to verify.

## Results

All 57 cases replayed from immutable receipts. The 114 distinct outputs received 114 new ratings, with two additional calls for a missing rubric field. All 230 requests succeeded. The first comparison fixes the 15 verified rewrites. The second also rewrites the five remaining records selected for a second reading. The last applies the same instruction to every verified rewrite after reading all 108 optional-first profiles.

| Writing rule | Rewrites | Correct /240 | Severity | Underuse |
|---|---:|---:|---:|---:|
| Initial answer | 0 | 193 | 1.1583 | 0.8333 |
| Selective, raw record | 15 | 202 | 1.0458 | 0.6583 |
| Selective, optional instruction | 15 | 202 | 1.0375 | 0.6500 |
| Selective, decisive instruction | 15 | 203 | 1.0375 | 0.6500 |
| Selective, verified uses | 15 | 204 | 1.0333 | 0.6375 |
| Bypass verification, optional | 20 | 205 | 0.9833 | 0.5792 |
| Bypass verification, decisive | 20 | 207 | 0.9792 | 0.5750 |
| Broad, optional instruction | 52 | 200 | 1.0750 | 0.5042 |
| Broad, decisive instruction | 52 | 196 | 1.1750 | 0.5000 |
| Broad, verified uses | 52 | 199 | 1.1125 | 0.4917 |

On the same 15 rewrites, the compiled input gains two answers against optional use (0.83 points, 95% interval 0.00 to 2.08) and one against decisive use (0.42 points, 0.00 to 1.25). Neither contrast establishes an independent advantage in representation. The same decisive instruction gains ten answers on the 15 verified rewrites with a decisive second choice but loses seven on the 37 with omission second. Both groups have the same first choice. The original outcomes on these two groups are 4 and 29 correct respectively.

Among the five additional rewrites under the bypass, four initial responses miss a decisive preference. The decisive instruction recovers all four and preserves the fifth. The net margin of three over the verified policy has a paired interval of −0.42 to 2.92 points. The five cases motivate a separate test of the choice to stop after an unsuccessful read.

The [stored scores](role_instruction.json) contain no identifying information or response text. Run `python -I -B role_instruction_results.py role_instruction.json --check role_instruction_stats.json`. Add `--archive PATH_TO_RPEVAL_ARCHIVE` to recover reference counts. In each presentation style, the 150 singles split evenly across the three roles. Among multiple preferences, 641 of 803 positions require omission, 79 optional use and 83 decisive use. The primary measures in the paper grade generated answers.
