# Corrected Qwen evaluation with the original answers

This report supersedes the RPEval interpretation in commit 0b9cc5d. The frozen system, retained history, writer samples and rubrics are unchanged. The first fixed-writer assessment used GPT-4.1 in both grading requests and returned that model on its successful grade receipts. Five previously scored cold specialist endpoints also inherited that model. The corrected assessment sets the grader to qwen3.8-flash. The links below preserve the full history.

| Grader and track, on the same physically delivered answers | Common tasks | Positions | KEEP | EMPTY | Paired gain |
|---|---:|---:|---:|---:|---:|
| GPT-4.1 DetailedJudge | 53 | 323 | 190 | 146 | +44 |
| Qwen DetailedJudge | 53 | 323 | 241 | 238 | +3 |
| GPT-4.1 Figure14Judge | 55 | 332 | 167 | 109 | +58 |
| Qwen Figure14Judge | 55 | 332 | 265 | 239 | +26 |

The table requires both arms and both graders to be numerically valid on each task within the indicated template. The common denominator can differ between templates. The 10,000-draw source-group percentile intervals for changes in the paired gain are descriptive and condition on the development answers and grading draws.

- DetailedJudge: Qwen minus GPT-4.1 gain interval -22.53 to -2.37 percentage points across 24 source groups.
- Figure14Judge: Qwen minus GPT-4.1 gain interval -19.75 to -0.95 percentage points across 24 source groups.

| Same-request strict joint result | Assigned pairs | KEEP | EMPTY | Archived anchor | Wins / losses / ties / unresolved |
|---|---:|---:|---:|---:|---:|
| Driving history | 86 | 19–20 | 4 | 21 | 15 / 0 / 70 / 1 |
| Supporting only | 28 | 17 | 17 | 16 | 0 / 0 / 28 / 0 |

The 15 confirmed gains on driving-history pairs occurred on the applicable-history side, covering 12 distinct applicable assignments in ten groups. Omitting any one group leaves at least 12 net gains. On the alcohol-restricted venue example, Qwen scores KEEP 5 and EMPTY 6 of 7 on both templates despite EMPTY recommending a bar. This is a concrete limit of interpreting Match as actionable compliance.

Success requires both histories to pass both grading templates perfectly. This includes 38 unaffected pairs whose members inherit identical archived grades in both arms. Of the 58 distinct enrolled tasks, only three contained supporting preferences without a driving preference. The writer retained its task-only plan in both arms. KEEP versus EMPTY jointly changes the visible source records and their use instructions.

| Whole archived RPEval development assignment, corrected | Scored tasks | Matches | Positions |
|---|---:|---:|---:|
| Detailed | 151/151 | 704 | 820 |
| Figure 14 | 151/151 | 699 | 820 |

All five policies and both templates are observed on 148 tasks and 805 positions. Scores in Detailed / Figure 14 order follow.

- QAMC-P: 697 / 692.
- Reconstructed RP: 533 / 539.
- Released MemAdapter, adapted: 349 / 400.
- Strong query-only: 673 / 669.
- Protected advice specialist: 697 / 692.

On the project development roster the letter and persistence paths retain their prior scores. No correction draw used the typical panel, the stage review panel, or the formal independent stock. A development ranking under either adapted grader does not establish author-protocol SOTA.

## Cost, errors and provenance

238 additional scoring requests, zero new writer requests; 1,175,843 reported tokens. Physical outcomes: DetailedJudge/OK = 119, Figure14Judge/FAILED_DELIVERY_UNKNOWN = 1, Figure14Judge/OK = 118. Usage unknown: 1. Two unknown KEEP deliveries in the original generation remain unknown. Failed grades and missing fields are carried forward without retries.

[Anonymous task scores and paired results](QWEN_WRITER_CORRECTION.json) · [Model and cost audit](QWEN_WRITER_RECEIPTS.json) · [Cluster intervals](QWEN_ANCHOR_INTERVALS.json) · [Offline verifier](verify_qwen_rescore.py) · [Original mixed-judge report](FIXED_WRITER_READOUT.md) · [Correction notice](JUDGE_IDENTITY_CORRECTION.md)

### Direction of change on individual intervened assignments

Counting each of the 58 actual writer interventions once gives 55 assignments with two comparable templates, one with Detailed only, and two with neither. Among the 55, KEEP earns more position matches on both templates on 20, fewer on both on nine, and the same on both on 11. On 12 assignments exactly one template changes; on three Detailed falls while Figure 14 rises. All 20 double gains have a driving preference. Among the nine double losses, seven also have a driving preference and two have all-ignore histories. The three supporting-only interventions tie on both templates. Source strata describe these exposures after generation. In particular, using a driving-history label to predict benefit would miss genuine downside even on this developed roster.

[Recompute the direction table](writer_direction_agreement.py) · [Counts, matching-position changes and denominators](WRITER_DIRECTION_AGREEMENT.json)

### Whole-answer transitions on all 58 intervened assignments

An answer passes only if every position matches under both templates. EMPTY passed on five assignments. Four continued to pass with KEEP; one all-ignore assignment ceased to pass. Of the 53 EMPTY failures, KEEP turned 13 into passes (11 source groups), left 38 as confirmed failures, and had no resolved outcome on two. Thus all 13 confirmed recoveries were on driving-history assignments. Group counts can overlap across transitions. This calculation counts each task/history assignment once and includes tasks with no matched sibling history. It differs from the 86-pair endpoint that additionally requires a sibling answer to pass. These are observed first-draw transitions and do not estimate user satisfaction or repeated-deployment failure rates.

## Same deliveries under strict full-pass scoring

Across all 58 assignments, Qwen confirmed 17 KEEP full passes and five EMPTY full passes; two KEEP deliveries remained unresolved. GPT-4.1 confirmed zero full passes for either arm, with the same two unresolved KEEP outcomes. All 13 Qwen gains and its one loss were GPT-4.1 ties on the strict endpoint. This floor concerns the intersection of two exact-match templates: the position-level comparison above favors KEEP under GPT-4.1. The full-pass gains are specific to the Qwen scoring protocol. There is no human adjudication here to establish which grader better measures feasibility. [Full cross-tabulation](FULL_PASS_JUDGE_OVERLAP.json) · [Arithmetic using restored grade receipts](full_pass_judge_overlap.py)
