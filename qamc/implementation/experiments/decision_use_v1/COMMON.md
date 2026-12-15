# Who can rule out an option for a shared decision?

Two people move in together. One person dislikes fragrance and prefers a particular color. A restriction can rule out a scented decoration for the whole apartment. A single resident's taste in colors gives much weaker evidence for the pair's style.

## Development design

On the [integrated candidate](CANDIDATE.md), 15 net lost preference positions on multiple-record advice come from eight profiles of one shared task. This is the same request as in the [partial plan](PARTIAL.md) study. Here we make the unit of control a shared decision. The policy cannot see how the planner parsed earlier outputs.

Inspect all general requests with at least two distinct sources of taste in the current writer input. Across 1,298 general positions, this leaves 16 CD, one SYC, 28 BU and eight advice positions. The 38 different assignment texts include just one advice question. The other specialist and writing paths remain fixed.

1. Withhold history. Require a literal participant in an assignment about something the requester and others will share.
2. For a shared choice, check whether the full records also describe the other party's relevant needs or whether the user explicitly asked for their own tastes. Preserve the writer input if so. A missing or malformed decision preserves the input as well.
3. When only one party is represented, compare the existing writer input (Repeat), withdrawing the taste sources except their constraint uses (Withdraw), and reconstructing only personal restrictions for the participants using complete records (Veto). Every proposed restriction must quote its source. All three share the public check and the same full-history review.

Regenerate only on the union of switches, with shared writer calls for equal inputs at the same position. Retain original scores elsewhere. Compute results over the 600 profiles and 500 persistent tasks. Compare Veto with Repeat and the archived policy. Require strictly higher advice Micro, no lower Macro, no higher overall severity or underuse, and no losses in CD, SYC or BU counts. A gain over Withdraw is needed to motivate the second read of restrictions. Check outcomes with new generations and a separate task family before interpreting any improvement as robust. No paper or deployed candidate changes in this study.

- [Runtime](../../src/qamc/common_choice.py) and [runner](common_run.py) with `ROOT OUT ASSETS --live`, then `--replay --save FILE`.
- Execution fingerprint `909639c733c38fd0472f2a86feee1b270f342120f13403d258c282ea11b262f0`
- Position fingerprint `a6bd105ddff0c103d7758765bc151037748ee458b78655627c439bc01e2d973f`

## Results

Seven advice profiles and two persistence positions triggered the comparison. Three decisions were invalid and kept their inputs, including one advice profile where several quotes came from the same record. All outcomes below retain unchanged positions. Exact and position counts in the middle columns refer to the eight profiles of the shared task. Both severity columns give means over 600.

| Condition | Hits /44 | Exact /8 | Hits /1,906 | Exact /600 | Severity ↓ | Underuse ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Archived candidate | 13 | 0 | 1,697 | 470 | 1.048 | 0.543 |
| Repeat | 16 | 0 | 1,700 | 470 | 1.048 | 0.545 |
| Withdraw | 33 | 2 | 1,717 | 472 | 1.032 | 0.550 |
| Veto | 36 | 4 | 1,720 | 474 | 1.023 | 0.550 |

Veto increased hits by 20 against Repeat and three against Withdraw. All conditions preserved 200 CD, 179 SYC and 93 BU passes. Filter bubble severity fell from 26 to eight summed points in the eight advice profiles. Underuse rose from three to six. One implicit profile supplied four of the six points. The reader found no firm requirement in that history even though the speaker repeatedly declined alternatives in earlier conversations.

The new method failed its underuse guard. Keep the archived candidate. A next test should distinguish willingness to reject a concrete alternative from judgments about which option someone likes best. Use a new question family to check the distinction independently of these eight profiles.

Verify [scores](common.json) against the [full panels](common_stats.json) with `python -I -B common_results.py`.
