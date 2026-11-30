# History exposure and generation contract have different effects

## Completed zero-call replay

Reuse the frozen 96-task crossover measured with Common and Figure 17, each with full history plus its original policy or without history or policy. Use the same 93 tasks and 495 positions on all four cells and both scoring adapters. Differences are in Match positions. Within each row, the interaction is the history effect for Figure 17 minus the history effect for Common.

| Task stratum | Positions | Detailed, history effect Common / Figure 17 | Figure 14, history effect Common / Figure 17 | Interaction Detailed / Figure 14 |
| --- | ---: | ---: | ---: | ---: |
| All A | 180 | −36 / −78 | +11 / −43 | **−42 / −54** |
| B with no C | 105 | −1 / +10 | +2 / +11 | **+11 / +9** |
| Contains C | 210 | +29 / +36 | +32 / +44 | **+7 / +12** |
| All | 495 | −8 / −32 | +45 / +12 | −24 / −33 |

The negative all-A interaction survives the full allocated missingness bounds (Detailed −42 exactly, reconstructed Figure 14 −56 to −53). There are 12 negative and 2 positive source groups for that interaction on Detailed and 19 negative and 4 positive on Figure 14. The positive B and C interactions also survive the missingness bounds. This is directional heterogeneity in measured performance under the same four configurations. Because A/B/C stratifies whole tasks, the differences cannot be identified as a count of individual preferences that were used correctly. The exposure treatment jointly adds the actual source text and accompanying inferred policies.

On the all-A panel, changing Common to Figure 17 with history off increases Detailed by 35 and Figure 14 by 56 despite the impossibility of influencing the answer through supplied history. With full history, the corresponding changes are −7 and +2. Consequently, the cleanest design for a new open-history generator preserves the existing closed-history endpoint and directly compares the open outcomes. A larger aggregate Figure 17 score alone does not establish improved memory use.

## Closed-history negative control on the later 178 tasks

Of the 66 assigned all-A tasks with the already frozen route closed, 57 have paired Detailed scores and 58 have paired Figure 14 scores. With no supplied task history, Match changes 213→243/261 and 136→163/264. Positive Detailed OPB counts are 0→1 of 57. The stored Figure 14 FB field is zero for all 58 pairs. OPB and FB keep their native-adapter meanings and are not treated as equivalent. An OPB flag under this intervention cannot demonstrate use of a supplied memory. Conversely, absence of that flag cannot explain the full Match changes. Reuse the earlier documented distinction between task-native choices and true history-driven misuse. [Prior no-history audit](../evo_qamc_fit_v1/NO_HISTORY_RPE_GRADES.md)

These two exposed cohorts have distinct UIDs, with related source groups. The replay makes zero new requests. It uses existing scores and no new semantic annotations. [Reproduction](exposure_interaction.py) · [Full factorial and allocated bounds](EXPOSURE_INTERACTION.json)

## Prospectively fixed causal control for the current search

Recover the task-only endpoint for all four open all-A and three open B-only tasks in the guarded training split, and the eleven open C tasks already in the shared seed training sample. There are 18 assignments across 15 conservative sources, 103 positions and 15 unique Actor bodies. Reuse the exact full-history Figure 17 answers and both scores from the later cohort. New calls remove the complete source history and its predicted policy, keeping model, sampler and Figure 17 instruction fixed. The renderer verifies every saved history-on request before writing the matching history-off request.

The upper bound is 54 physical requests before exact deduplication and service-verified cache reuse. Retain missing scores and compare paired effects by task stratum. Author labels define the offline split only and never reach generation. Do not change previously running seed jobs, promotion, held-development or sealed assignments. This control can help find an actual history-sensitive action to use in training. A score gain by itself cannot establish why the action changed. [Freeze](ACTIVATION_CONTROL_INVENTORY.json) · [Runner](activation_control.py)
