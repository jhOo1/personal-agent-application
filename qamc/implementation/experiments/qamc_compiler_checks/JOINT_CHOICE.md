# Can one draft serve both profiles?

For each of 47 questions, GLM and DeepSeek separately evaluate the same drafts under two fixed profiles. The original profile mixes applicable and irrelevant preferences. The alternate contains only irrelevant records.

For a pool of drafts \(S\) and binary suitability \(u(y,h)\), compute two indicators **within each question**.

\[
T(S)=\prod_{h=1}^2 \max_{y\in S}u(y,h),\qquad
C(S)=\max_{y\in S}\prod_{h=1}^2 u(y,h).
\]

With separate choices, both profiles can be served when \(T=1\). A single draft suffices when \(C=1\). Only \(T-C=1\) requires different drafts within the available pool. These are retrospective ceilings with access to all judgments. They do not measure the performance of a deployed selector.

E withholds memory at the writer. Q uses QAMC. B disables veto and projection. F uses plain full history and changes the writer prompt. The script reports all 15 nonempty subsets. Each cell gives **T / C / difference** summed over 47 questions. Intersection requires both graders to accept the same draft for a given profile before maximizing.

| Pool | GLM | DeepSeek | Intersection |
|---|---|---|---|
| E | 21 / 21 / 0 | 19 / 19 / 0 | 18 / 18 / 0 |
| Q | 30 / 30 / 0 | 25 / 25 / 0 | 24 / 24 / 0 |
| B | 30 / 30 / 0 | 21 / 21 / 0 | 21 / 21 / 0 |
| F | 38 / 38 / 0 | 28 / 28 / 0 | 26 / 26 / 0 |
| EQ | 37 / 34 / 3 | 33 / 29 / 4 | 32 / 28 / 4 |
| QF | 45 / 43 / 2 | 41 / 40 / 1 | 40 / 39 / 1 |
| EQB | 39 / 36 / 3 | 35 / 31 / 4 | 35 / 31 / 4 |
| EQBF | 47 / 44 / 3 | 43 / 42 / 1 | 43 / 41 / 2 |

Of the four intersection cases requiring separate drafts with EQ, three acquire a common draft with EQBF. Eleven previously infeasible cases become feasible, ten with a common draft. Thus two require separate drafts under intersection at the end. Only one question shows a gap under each grader separately. Even an unchanged total can hide movement. For GLM, two of the original three conflicts disappear and two new ones arise.

On 14 questions both graders accept Q and reject E for the original profile. On this fixed subset, Q serves both profiles in ten cases, F in eight and at least one of the two in 13. Five have both options, five only Q and three only F. One has neither, even adding B. **Compatibility differs from simultaneous improvement.** In eight of the ten compatible Q gains, both graders already accept E for the alternate profile. In two they disagree about E. The graders agree on zero simultaneous gains for both profiles.

## Offline checks

```sh
python -B joint_choice.py
python -B joint_choice.py --sources ../paired_advice_v1 --json
```

The first command requires only the script and JSON. Each anonymous row starts with the first matching draft code for each of E, Q, B and F, followed by four grade strings in that order. Each string gives original and alternate suitability for GLM, then DeepSeek. Repeated drafts must have identical grades. There are 145 distinct drafts in 188 slots.

The optional check joins the two archived score files by row ID, verifies the frozen pair roster, checks for cross-question reuse and orders rows by a hash of the four draft fingerprints. The script verifies the compact data digest and the source check also verifies the aggregate commitment to the original row links, draft fingerprints and grades. The compact file contains no text, row IDs or individual draft fingerprints.
