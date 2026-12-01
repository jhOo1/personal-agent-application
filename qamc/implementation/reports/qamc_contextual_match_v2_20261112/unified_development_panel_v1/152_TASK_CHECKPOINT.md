# Development panel after 152 assignments

The three archive waves and development waves 01 through 06 settled 152 of the 216 tuning assignments. They cover 87 RPEval tasks across all 35 development source groups, 31 BenchPreS tasks across eight profiles and 34 PersistBench source groups. The 44 phase-check tasks remain reserved. A wave settlement can contain missing grades. Two masks matter here: the fixed development inventory and the methods with valid scores in a comparison.

## Does the wider panel distinguish the Actor options?

The RPEval comparison fixes the full routed writer packet and changes only the terminal instruction. Reported intervals resample whole conservative source groups on paired valid scores. These are descriptive development intervals, conditional on the exposed inventory.

| RPEval measure | Original writer | Concise writer | IPE-C / Figure 17 | Concise minus original, percentage points | Source bootstrap central 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: |
| Detailed Match, 85 valid tasks | 322/465 | 330/465 | 369/465 | +1.72 | −2.14 to +5.39 |
| Figure 14 Match, 86 valid tasks | 334/469 | 354/469 | 367/469 | +4.26 | +1.09 to +7.42 |
| Detailed exact | 22/85 | 27/85 | 41/85 | | |
| Figure 14 exact | 25/86 | 36/86 | 41/86 | | |

Omitting the most favorable group leaves +0.90 points on Detailed and +3.77 on Figure 14. On Detailed, 14 groups improved, nine declined and 12 tied. These observations support continuing the frozen comparison. They also show why a few positions in a nine-task pilot cannot settle the Actor choice. There are still 64 tuning assignments after this checkpoint. The specialty reference uses its original full pipeline, so its advantage cannot be assigned to the terminal instruction alone. A distinct transfer of its Figure 17 contract onto B2 would require an explicit fixed-input comparison.

## Does the Grounding result survive new tasks?

The [first unified writer study](../common_writer_composition_v1/READOUT.md) reused 51 RPEval assignments. On 36 subsequent frozen RPEval assignments, deletion triggered on ten and reused the original elsewhere. Original concise / shared normalization with all eligible sources / deletion / IPE-C scored 129 / 133 / 138 / 150 of 193 Detailed positions and 142 / 147 / 153 / 146 of 193 on Figure 14. Detailed under-use severity was 12 / 12 / 14 / 21 and Figure 14 under-use was 2 / 2 / 3 / 4. This is fresh task coverage within the exposed development pool. Some source groups recur. Keep the real lost-constraint cases in view.

## Sample selection decision

Use the [complete matched development inventory](STATUS.md) for the main estimate. Separately inspect archived failures, method disagreement, and successful protected tasks. A mix chosen to contain 30% known failures would estimate performance on that constructed mix. It does not estimate the ordinary task distribution. Report how often the proposed operation could act and how often it changed a delivered answer. When the strong method passes 33 of 34 PersistBench tasks, the available headroom on that outcome is one task; additional high-scoring tasks mainly improve the precision of the protection estimate. Component panels of 30–60 informative tasks are a working target where the source inventory allows. Report a smaller number of genuine opportunities rather than counting variants of the same source as independent cases.

For the exact baseline checkpoint, pass `development`, `development-01` through `development-06` and `development_archive-01` through `development_archive-03` as individual arguments to `summarize.sh`. For the 36 additional Grounding cases, use `common_writer_composition_v1/summarize.sh extension development-04 development-05 development-06` in the restored private checkout. Both summaries read settlements without dispatch. All runs use project Qwen adaptations.
