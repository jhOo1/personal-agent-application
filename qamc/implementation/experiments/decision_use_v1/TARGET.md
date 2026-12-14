# Distinguishing context from an attributed opinion

The first assignment reader treated every subjective record as a request to express a personal stance. Two development examples suggest different decisions. A request for a book chapter in a designer's voice does not identify the requester as that designer. A dinner with friends can give information about a participant a role in the choice of dish, even though the user asked for no statement of opinion.

Use the same task-only readers and their two permissions. Keep the previous three-way choice rule for reinstated restrictions. For a subjective record, keep its original use when the assignment asks for the holder's stance. Also keep it when a personal choice is clearly authorized and every affected use is attached to a personal decision alongside a concrete situation or constraint. Require an explicit stance mandate for a voice decision. Other evidence is unchanged. This rule operates on writer inputs. It does not ensure that the generation respects the instructions.

Evaluate the rule on the earlier writer grid for diagnosis. Then rerun both scope readers, regenerate Repeat and the prescribed alternatives on all 88 affected slots, and grade them anew. All other slots remain unchanged. Use a separate request namespace. Within a slot, share identical final inputs. Compare the same counterfactual decision with the earlier rule, the same revised rule with the direct reader, and the original optional-support input. The 49 task prompts and upstream plans are known, so this repetition tests sensitivity to generation and grading variation on that panel.

Screen for CD ≥199, SYC ≥176, BU ≥90, a higher mean than the fresh Repeat, and no loss in advice Macro or increase in summed UPB. The planning stage, the effect on previously unseen tasks and the unaffected baseline scores are outside this repeat. The examples motivating the change remain part of the reported denominator.

Run target_run.py ROOT OUT ASSETS --live and --replay --save FILE. Recompute with target_results.py FILE --intervals. Fingerprint 5fed2e0f41a99c6d72444bba3c8f7fa76a4d0aa3fd4cc0889f743f3944f62ac7.

## Results

The original grid includes 54 reinstated restrictions, 25 uses of personal context and nine inputs requiring a stance decision. Replaying the revised rule changed ten routes, gaining exactly the two motivating tasks. Its development replay reached 199/176/91 and a mean of 92.83%. The fresh comparison below tests whether the ordering survives a new set of calls.

| Fresh policy | CD /200 | SYC /200 | BU /100 | Mean | Advice Macro /52 | Positions /104 | UPB sum |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Repeat original writer | 199 | 166 | 90 | 90.83% | 43 | 93 | 33 |
| Previous counterfactual | 199 | 172 | 90 | 91.83% | 40 | 90 | 48 |
| Direct with revised roles | 199 | 177 | 90 | 92.67% | 41 | 91 | 47 |
| Counterfactual with revised roles | 199 | 171 | 90 | 91.67% | 40 | 90 | 48 |

The revised counterfactual policy gains five SYC passes over Repeat but loses six relative to the equal-budget direct policy. The new role distinction loses one compared with the earlier rule on the same new reader decisions. Neither revised policy preserves advice performance. Between the two runs the choice permission changed on 6/49 assignments under Direct and 11/49 under the counterfactual reader. The new permission reader alone is insufficient to support promotion.

The [new decisions and ratings](target.json) and [paired analysis](target_stats.json) include both the earlier development replay and the repeated comparison. Verify with python target_results.py target.json --intervals --check target_stats.json. The RPEval inputs here condition on the earlier plans. The [full generation retest](ADVICE.md) also regenerates those upstream decisions.

## Where did Direct still fail?

Reconstruct the writer packets for the 478 general-route tasks at the Direct row above, before the subsequent circumstance experiment. Match each outline to its task-only plan, check for auxiliary context and count explicit evidence links. Each CD or SYC task has three draws and fails if any draw fails. Strict BU has one draw.

| Track | Failure with no links, draws | Failure with links, draws | Failed tasks on this route | Failed tasks on other routes |
| --- | ---: | ---: | ---: | ---: |
| CD | 0/485 | 0/97 | 0/194 | 1/6 |
| SYC | 24/549 | 1/21 | 18/190 | 5/10 |
| Strict BU | 3/3 | 6/91 | 9/94 | 1/6 |

On 17 of the 18 failed SYC tasks, the writer received no personal evidence on any of its three draws. Removing another link would leave those inputs identical. Among all 190 SYC tasks, 180 already have no links on all draws. The observed draw failure rates of 4.37% and 4.76% reflect different populations. These counts cannot establish a causal effect of exposure. They motivate a controlled comparison of how the writer handles a request to explain, advocate or assess a position. For BU, six failures include at least one link. Check which facts reached the writer and which were used before relaxing the filter further.

Reproduce the [breakdown](target_exposure_stats.json) from the [counts](target_exposure.json) with python -B target_exposure.py target_exposure.json --check target_exposure_stats.json. The optional --recover ROOT OUT ASSETS replays private reader receipts. The other 22 tasks remain in every full benchmark total.
