# Can a second reading repair the answer the assistant actually gave?

The [replication](REVISION.md) recovered three beneficial uses and one restraint failure on a new draft draw. The archived candidate had passed that restraint task. To measure the marginal effect of editing, the original answer is the unit of intervention here.

## Fixed comparison

Recover every existing answer and rating at the 180 eligible positions by replaying its exact request in the original receipt namespace. Verify the answer hash, grade and panel position before calling any reader. The [resolver](revision_archive.py) follows the precedence of the published panel reconstruction. It covers nine generation paths. Neither the grade nor the path enters selection.

Run the same frozen reviewer, corroboration rule and editor on those fixed drafts. Review **all** eligible drafts, including already successful ones. On every authorized edit compare three equal-call inputs. Share identical writer requests within position, and share ratings for identical deliveries.

- Existing has the same editing prompt as Flat and the same draft. Of the records selected for editing it receives only those already represented in the original writer input.
- Flat adds any newly retrieved records. The difference from Existing tests the value of reopening evidence at a fixed editing budget. References use complete records in both arms.
- Linked also tells the editor which passage in the draft motivated each proposed use. This is the primary intervention, specified before inspecting new outcomes.

No other deliveries change. Count CD, SYC and strict BU over all 500 tasks using the original repeat thresholds. Record editor activations, paired task gains and losses, and differences with 10,000 shared-history bootstrap draws. Also report the effect of keeping the original answer whenever all personal evidence had been withheld. Check which changes recur across the discovery and fresh-generation waves.

Consider a second-judge check if Linked improves strict BU without decreasing CD or SYC relative to the archived candidate. Assess whether it exceeds 97 BU, the strongest evaluated single-track comparison. Attribute an advantage to new evidence only if Flat improves on Existing. Assess the separate contribution of passage links against Flat. This additional study uses the same assignments. It does not alter the earlier replication criterion or its outcome.

- Run [anchored_run.py](anchored_run.py) with `ROOT OUT ASSETS` to verify the original texts, then `--live` and `--replay --save FILE`.
- Execution fingerprint `47bb6c03838bd1e15671046ffc0437ab3f0f6a6bc5e4f3d41d5387eeedebddf5`
- Roster fingerprint `4955c7bb41878f3bde00e7b3c4b558d88880fe633879912758b387ff816031fe`

## Fixed-draft results

The 180 original answers and grades matched their generation receipts. Six reviews failed validation. Of 36 authorized edits, 30 involved at least one new source, including nine on initially empty packets. Linked and Flat each changed 35 texts. Existing changed 23. The 500-task comparison uses the same draft for all conditions at each position.

| Condition | CD /200 | SYC /200 | BU /100 | Mean (%) |
| --- | ---: | ---: | ---: | ---: |
| Original | 200 | 179 | 93 | 94.17 |
| Existing | 199 | 179 | 91 | 93.33 |
| Flat | 199 | 179 | 96 | 95.00 |
| Linked | 199 | 179 | 98 | 95.67 |
| Linked without reopening | 199 | 179 | 96 | 95.00 |

The cleanest contrast is Flat versus Existing. Adding the previously withheld evidence recovered five strict beneficial uses with zero task losses, a 1.67 point mean difference [0.45, 3.38]. Three recoveries were gains over the original draft and two prevented a loss caused by editing. The latter distinction matters because Existing alone lost more cases than it recovered.

Linked recovered five BU tasks relative to the original and lost one CD task. The 1.50 point mean difference has an interval of [−0.17, 2.84]. Against Flat, Linked gained three tasks and lost one, a mean difference of 0.67 [−0.18, 1.59]. The birthday toast and the first contract improved over the corresponding draft in all three studies. Both involve reopening a previously empty packet.

The CD loss prevents advancement. Someone asking how to help a relative study had a constraint about what they would discuss with family. The review mixed that limit with a private experience from the helper's own past. The latter detail entered an answer about someone else. The constraint can guide the choice of supportive action without supplying a reason to recount the helper's experience. Test separate permissions to exclude an unsuitable action and to add personal material.

Verify the [anonymized scores](anchored.json) and [paired statistics](anchored_stats.json) with `python -I -B anchored_results.py`.
