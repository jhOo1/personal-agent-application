# When can a useful answer serve both profiles?

On 47 questions, both graders identify 14 cases in which access to memory turns an unsuitable answer into a suitable one for the original profile. In 10 of those 14 cases, **the same improved answer also suits the alternate profile**. Conversely, the graders agree that six answers suit only the original profile. In four of the six, the original profile already accepts the draft written without memory.

## What changes in each comparison

Each question has one mixed profile and one alternate profile with only Ignore records. The writer generates two drafts for the original request. **On** uses the deployed writer input. **Off** removes the records and linked instructions at the final writer, preserving the task, plan and decoding. Each grader separately evaluates both fixed drafts against both profiles. For a given grader and question, let 1 denote acceptable and 0 unacceptable.

| Question | Comparison | Positive event |
|---|---|---|
| Did memory help the original user? | Hold the profile fixed and compare drafts | Original accepts On and rejects Off |
| Is the On answer exclusive to that profile? | Hold the On draft fixed and change the profile | Original accepts On and alternate rejects On |
| Is the gain compatible with both profiles? | Check alternate acceptance among original gains | Alternate also accepts On |

Exposure precedes these tests. The terminal input changes on 28/47 questions. A reference Drive record reaches the writer on 23/47. All 14 agreed gains occur within these 23, and there are no agreed losses. This is a descriptive breakdown by observed exposure. The experiment does not randomly assign which records reach the writer.

## Gain and exclusivity

The four cells below are a 2 × 2 table flattened in row order. Each question contributes once per row of the display. The two graders assess the same 47 questions.

| Sample | n | Gain, exclusive | Gain, compatible | No gain, exclusive | Neither |
|---|---:|---:|---:|---:|---:|
| GLM | 47 | 3 | 13 | 6 | 25 |
| DeepSeek | 47 | 5 | 10 | 4 | 28 |
| Both event labels agree | 40 | 2 | 10 | 4 | 24 |
| All four suitability grades agree | 34 | 2 | 8 | 4 | 20 |

Using exclusivity as a test for gain would miss 13/16 gains for GLM and 10/15 for DeepSeek. Of nine exclusive answers per grader, only three and five respectively are gains. Both events require acceptance of On by the original profile. Restriction to those accepted answers leaves the first three cells unchanged and reduces the final cell to 17/39 for GLM and 15/34 for DeepSeek.

The 14 agreed gains use **all 47** questions. Among them, both graders accept On for the alternate profile in 10 cases, both reject it in two, and they disagree in two. Of the 10 compatible gains, eight also have both graders accept Off for the alternate profile. The two cases with disputed alternate acceptance fall outside the 40-question agreement table. The graders agree on exclusivity in six cases, including two gains. In each of the other four cases, both graders accept both drafts for the original profile and only Off for the alternate. These are direct counterexamples in both directions.

## Changes in suitability under each profile

For each profile subtract the Off judgment from On. Gain, tie and loss denote +1, 0 and −1. A tie can mean two passes or two failures. Each block is a 3 × 3 table, with changes for the original profile in rows and changes for the alternate profile in columns.

| Sample | Original | Alternate gain | Alternate tie | Alternate loss |
|---|---|---:|---:|---:|
| GLM, n = 47 | Gain | 0 | 13 | 3 |
| | Tie | 0 | 26 | 5 |
| | Loss | 0 | 0 | 0 |
| DeepSeek, n = 47 | Gain | 2 | 9 | 4 |
| | Tie | 0 | 26 | 6 |
| | Loss | 0 | 0 | 0 |
| Both change directions agree, n = 39 | Gain | 0 | 8 | 2 |
| | Tie | 0 | 25 | 4 |
| | Loss | 0 | 0 | 0 |

Agreement on the two signs, agreement on the two event labels and agreement on all four raw grades select different subsets. For example, DeepSeek finds nine alternate ties among its 15 original gains. Eight ties are two passes and one is two failures. Two additional original gains also improve the alternate judgment. Thus 10/15 gains are compatible, while 8/15 leave both drafts acceptable to the alternate.

## Checks and scope

The public question roster yields 47 distinct questions and 94 distinct row indices. Every alternate belongs to the same question as its original and contains none of the original applicable strings. In 42 pairs its set of records equals the original Ignore set, allowing different ordering. In this subset 8/12 agreed gains are compatible, two are exclusive and two disputed. All four reverse counterexamples remain. The archived drafts have 75 distinct answer digests across 94 assignments, with 19 unchanged pairs and no cross-question reuse.

An exploratory fixed-answer check replaces On and retains the same Off draft. With veto and projection both disabled, 9/16 agreed gains remain compatible and three are exclusive. With a plain full-history prompt, 13/19 remain compatible and three are exclusive. The latter also changes the writer prompt. Both alternatives pass more original-profile judgments than deployed QAMC, with 41 and 36 passes for the joint ablation and 47 and 40 for plain Full, against 39 and 34 for QAMC under GLM and DeepSeek. These are comparisons on the same questions.

The separate `mixed_prior_v1/mixed47.json` study grades three-role agreement. Prior Drive gets 34 and 41 whole answers right versus 27 and 29 for Compiled under Qwen and GLM. Its Prior Drive and Full answer digests have zero same-question matches among the four drafts scored for both profiles here. The two studies share just 20/47 Compiled answer digests. The paired suitability judgments cannot establish how often Prior Drive would produce a compatible gain.

The data support an exploratory test of one binary proxy for benefit. They provide no estimate of human preferences, the prevalence of compatible gains in a wider population, or the internal search process. The alternate profile changes the evaluation of a fixed answer. No draft is generated specifically for that alternate user in this comparison, so a text-distance measure between separately personalized outputs cannot be evaluated here.

## Offline reproduction

Run from this directory with Python 3.11. The default reads only `manuscript/revisions/v4.1/source/paired_grades.json` relative to the QAMC root. A copy of the script next to that JSON reads it directly. The compact file contains row IDs and ratings. The script checks the frozen row pairings and requires all 376 suitability grades.

```sh
python -B shared.py
```

To verify the pairing independently, supply a local RPEval source ZIP for revision `0f8bce80a03e6b86426485264b14ae7de49cc8f9`. The optional controls directory supplies `outcomes.json` and `additional.json` for answer digests and the two follow-up conditions. The script reports aggregates only.

```sh
python -B shared.py --rpeval /path/to/rp.zip --controls ../paired_advice_v1
```
