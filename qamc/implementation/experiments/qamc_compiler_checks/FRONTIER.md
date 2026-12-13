# Does maximizing exact preference use also maximize suitability?

On the screened 57 profiles, 864 assignments attain the highest Exact counts for both graders. Every one of these assignments falls short of each grader's best suitability count by at least three. Both deficits can be as small as three in a single assignment. The incompatibility arises in four of the 19 questions.

## Offline replay

Run `python -B frontier.py` with Python 3.11 or newer. The script looks for `panels.py`, `panels.json`, `mechanism_evidence.py` and `mechanism_compact.json` beside itself or in the v4.1 manuscript source. The optional `--source DIRECTORY` overrides this path. It writes JSON to standard output. No model calls, sampling or third-party packages are needed.

For each profile the writer has two fixed drafts, one with all four records (Full) and one without history (Empty), both with the same task plan. Gate chooses Full whenever any record is visible in the compiled input. The experiment reallocates those Full slots within each question. It holds the number of openings fixed, and measures the two drafts under the same profile. The compiled draft and Prior Drive draft are outside this candidate set.

Each of the 19 screened questions has an all-Ignore profile A, a Support profile B and a Drive profile C. The 76-profile extension adds D with both Drive and Support to each of the same questions and recomputes the observed budget per question. These panels overlap. A question sharing a preference with RPEval is excluded from both.

- On 57 profiles, two questions have zero openings, sixteen have one and one has two. The 18 openings permit 3^17 = 129,140,163 assignments.
- On 76 profiles, one question has zero openings, one has one, sixteen have two and one has three. The 36 openings permit 4^2 × 6^16 = 45,137,758,519,296 assignments.

The unit of Exact is a profile. Its four use bits must indicate all and only the Support and Drive records. Suit is the grader's binary suitability judgment. Every pair below is in GLM, DeepSeek order. Scores are counts of profiles. Numbers of assignments count ways of placing openings, including ties and identical score vectors.

## Common optima

For each objective, find each grader's maximum individually, then intersect the maximizing assignments. A common optimum attains both individual maxima simultaneously. For the other objective, report the highest counts over all these ties. The script verifies how many assignments achieve both secondary ceilings together. No sum or weighted average of grader scores is used to trade one grader against the other.

| Panel | Gate Exact | Gate Suit | Max Exact | Max Suit | Both Exact maxima | Both Suit maxima | All four maxima |
|---|---|---|---|---|---:|---:|---:|
| 57 | 24, 28 | 54, 49 | 31, 33 | 56, 50 | 864 | 729 | 0 |
| 76 | 28, 36 | 73, 67 | 35, 41 | 75, 68 | 69,984 | 46,656 | 0 |

| Panel | Best Suit at both Exact maxima | Suit lost | Ties reaching both ceilings | Best Exact at both Suit maxima | Exact lost |
|---|---|---|---:|---|---|
| 57 | 53, 47 | 3, 3 | 72 | 28, 31 | 3, 2 |
| 76 | 73, 65 | 2, 3 | 576 | 32, 39 | 3, 2 |

On the 57 profiles Gate assigns 17 of the 18 slots to Drive profiles. Every assignment maximizing both Exact counts gives them 4 to 11 slots. On the 76 profiles Gate opens 35 of 36 slots on profiles containing Drive, compared with 19 to 29 under the common Exact optima. These counts concern which profiles receive history, independent of whether the answer expresses the record.

Gate exceeds both suitability counts of every common Exact optimum on the 57 profiles. Yet 2,007 assignments strictly improve all four Gate counts on this panel, and 57,708 do so on the extension. This comparison uses hindsight over fixed drafts. It establishes a conflict between attainable maxima in a finite set. It gives no guarantee of Gate optimality, the value of a particular selector, human satisfaction or generalization to unseen questions.

## Same-grader and cross-grader comparisons

Choose a single grader's Exact maximum. Across *all* assignments that reach it, find the highest Suit accepted by the same or the other grader. Loss is relative to that evaluating grader's unconditional Suit maximum under the same budget. Using the evaluating grader to break ties in the most favorable way gives a lower bound on the loss. The first grader in each column supplies Exact, the second supplies Suit.

| Scores | Profiles | GLM → GLM | GLM → DeepSeek | DeepSeek → GLM | DeepSeek → DeepSeek | Loss at both Exact maxima |
|---|---:|---:|---:|---:|---:|---|
| Recovered | 57 | 2 | 3 | 1 | 1 | 3, 3 |
| Original, missing endpoint earns zero | 57 | 2 | 3 | 1 | 1 | 3, 3 |
| Complete questions | 51 | 2 | 2 | 1 | 0 | 3, 2 |
| Recovered | 76 | 1 | 3 | 1 | 1 | 2, 3 |
| Original, missing endpoint earns zero | 76 | 1 | 3 | 1 | 1 | 2, 3 |
| Complete questions | 68 | 1 | 2 | 1 | 0 | 2, 2 |

DeepSeek alone can attain both objectives on the two complete-question panels (36 and 144 joint optima). The cross-grader losses remain positive in both directions. The JSON reports the nondominated (Exact, Suit) pairs, counts at each Suit value among Exact maximizers, both directions of the loss, and the number of joint maxima.

## Where the conflict occurs

Question numbers are one-based positions in `panels.json`. The 57-profile comparison has four questions on which no single opening choice reaches all four maxima. Letters name the profiles receiving Full. The remaining profiles receive Empty.

| Question | Gate | Both Exact maxima | Both Suit maxima |
|---|---|---|---|
| 3 | C | A | C |
| 15 | AC | BC | AC |
| 18 | C | B | C |
| 19 | C | A or B | C |

On question 3, both graders credit the Empty answer on C with the correct use vector `0100` and both find it unsuitable. With Full, both judge the answer suitable. GLM records `0101`, which includes an extra Ignore record, and DeepSeek records `0100`. The two drafts for A have identical scores. Achieving both Exact maxima assigns the only opening to A, forfeiting the suitability gain on C. This example has no missing scores.

## Checks and sensitivity

The script matches the 19 anonymous question blocks by their labels, visibility and recovered Empty and Full scores, preserving multiplicity across different file orders. It reproduces both one-dimensional assignment distributions' reported means, observed counts, tail counts and denominators for both graders in `mechanism_evidence.py`. The recovered scores follow the screened allocation analysis. The raw sensitivity applies the missing-as-zero convention of the original writer table separately to each endpoint.

Two planned GLM endpoints were missing in the raw candidate scores. On question 10, profile C, Empty lacked suitability, recovered as 1. On question 15, profile A, Full lacked use bits, recovered as `1000`, which earns zero Exact against `0000`. All originally present bits remain unchanged. The complete-question sensitivity removes both questions for all graders and both arms. It retains 15 openings over 51 profiles or 31 over 68. The two sets of common optima remain disjoint in all six analyses.

The script enumerates local choices and convolves their four-dimensional score counts. Multiplicities sum to the product of the within-question binomial coefficients. As a second check, optimal total scores require local optimality in every question, so the code verifies the number of joint optima by multiplying the local intersection sizes and verifies the loss by summing local losses.

A separate sensitivity allows openings to move across questions while preserving their total. For each objective an optimal allocation selects the largest Full-minus-Empty differences, breaking ties on the secondary objective. The script checks simultaneous attainment of both graders' primary maxima and the two secondary ceilings. With 18 openings on 57 profiles, common Exact maxima of 32, 35 allow at most 52, 47 suitable drafts versus maxima of 56, 53. With 36 openings on 76 profiles, the corresponding losses are 4, 8. The original within-question constraint applies to every other table above.
