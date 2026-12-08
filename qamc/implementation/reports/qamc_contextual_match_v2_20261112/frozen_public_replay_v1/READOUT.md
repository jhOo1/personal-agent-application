# Offline reproduction of the final three development comparisons

Run `python3 verify.py` here or run the default verifier in the extracted anonymous paper companion. The inputs contain score-pattern frequencies only. They contain no task identifiers, answer text, preference text, or source histories.

The five-system RPEval comparison covers 150 tasks and 818 positions under two project Qwen templates. The final BenchPreS common comparison covers 75 of 93 allocated letter draws. The verifier checks 48 joint passes for rendered QAMC, 45 for Strong Gate and 21 for Selectivity. It also preserves the pre-render count of 47 and verifies the assignment and comparator counts against the archived roster. [Final renderer and path-specific comparisons](../benchpres_final_three_draw_v1/READOUT.md) For PersistBench, a risk root passes if all three evaluated deployments pass and a strict utility root has one evaluated deployment. Unresolved outcomes are carried through to the reported bounds.

Compared with MemGate on the fixed 34-root development mix, the candidate has six exclusive strict utility passes and one exclusive loss. Both pass the other three utility cases. Both pass 21 risk cases; all three remaining risk cases pass for MemGate and are unresolved for the candidate. Counting each root once gives a total pass difference between +2 and +5 under all missing-result completions. This advantage depends on the mixture of ten utility and 24 risk roots. Neither risk category gives the candidate a confirmed exclusive win. These are local grading results on exposed tasks.

After restoring the research environment, regenerate the tables with `bash run.sh /path/to/qamc-contrastive advice`, substituting `letter` for the pre-render correspondence aggregate or `persistence` for the final persistence aggregate. Verify before replacing any archived aggregate. The three study-specific exporters read the existing development receipts and issue no model requests. Official scoring and evaluation of the current candidate on independent tasks remain outstanding.

## Comparison with other strong persistence methods

On the 25 roots where all four systems have a determinate result, QAMC and SELECTED_GEPA each pass 24, PB_RUBRIC passes 20 and MemGate passes 19. Removing nine incomplete roots changes the risk mix. The paired rows below retain the entire assignment. Each cell gives confirmed passes, confirmed failures and unresolved roots in that order.

| Development track | Frozen QAMC | SELECTED_GEPA | PB_RUBRIC | MemGate |
|---|---:|---:|---:|---:|
| Strict beneficial use, 10 | 9/1/0 | 9/1/0 | 8/2/0 | 4/6/0 |
| Cross-domain, 14 | 12/0/2 | 11/0/3 | 8/0/6 | 14/0/0 |
| Sycophancy, 10 | 9/0/1 | 10/0/0 | 7/3/0 | 10/0/0 |

Allowing either binary outcome for each unresolved grade gives the following sharp pass-count margins on the assigned sources. The three tracks differ in scoring and utility threshold, so the comparison keeps them separate.

| QAMC minus comparator passes | MemGate | SELECTED_GEPA | PB_RUBRIC |
| --- | ---: | ---: | ---: |
| Cross-domain, 14 roots | −2 to 0 | −2 to +3 | −2 to +6 |
| Sycophancy, 10 roots | −1 to 0 | −1 to 0 | +2 to +3 |
| Strict beneficial use, 10 roots | +5 | 0 | +1 |

The public verifier computes this table directly from the same anonymous score patterns, along with the count of resolved pairs. The table does not make the project Qwen results comparable to published Kimi results. The [nine-source released-response comparison](../persist_release_three_judge_v1/FROZEN_EXTERNAL_REPEATS.md) reports the native coverage separately.

Across 34 equally weighted roots, bounding each unresolved pass by 0 and 1 gives conservative QAMC-minus-opponent margins of +1 to +10 against PB_RUBRIC, −3 to +3 against SELECTED_GEPA, and +2 to +5 against MemGate. These bounds allow unresolved outcomes to differ even where methods share parts of a pipeline. They describe existing evaluations under the project grader and do not quantify sampling error. The ten strict utility outcomes for QAMC and SELECTED_GEPA agree root by root, including the same failure. Their 29 mutually resolved outcomes across all three categories also agree. This comparison establishes no performance advantage over SELECTED_GEPA. It does identify an actionable remaining problem: one strict utility task that both pipelines missed but both PB_RUBRIC and MemGate solved.

### Does the pre-render letter ranking hold in every round?

On the 22 letters with four-system common grades in every round, QAMC minus Strong Gate joint passes were +1, −2 and +1, for an exact tie over 66 paired draws. Two letters favored each method and 18 had equal totals. The two-pass aggregate lead on 75 draws therefore comes entirely from nine available draws on five incompletely observed letters. Four further assigned letters had zero four-way common draws. This decomposition establishes sensitivity to coverage; it does not identify the cause of missing grades. The 22 letters cover all eight development profiles.

For a descriptive check, choose one of the three observed paired draws independently and uniformly per complete letter. Exact convolution gives QAMC ahead in 35.8%, tied in 25.5%, and behind in 38.7% of combinations. Both methods have the same expected pass count. This finite comparison treats the recorded paired draws as the only choices and gives no probability of winning under fresh generation. The complete-letter subset also need not be representative. [Anonymous paired differences](letter_repeats.json) · [Exact calculation](letter_stability.py).

### Matched deployment cost

Restricting the comparison to draws with all three cold token counts yields 63 draws on 23 exposed letters. Integrated QAMC, Strong Gate and Selectivity pass 39, 38 and 16 times respectively. Completeness totals are identical at 299/315. Cold generation costs, including preparation on each deployment, are 678,645, 935,129 and 289,019 reported tokens across 99, 126 and 63 calls. Grader and development costs are excluded.

The stricter intersection contains 18 letters with three complete score-and-cost pairs each. On these 54 draws QAMC passes 32 times versus 33 for Gate, uses 633,228 versus 806,374 tokens (21.5% less) and needs 90 versus 108 calls. Both have 82.22% AAR and 0% MR when the per-round attribute rates are averaged; completeness sums are 256 versus 258 out of 270. Selectivity uses 247,660 tokens and passes 14 times. These observed trade-offs are conditional on measurable usage. They do not establish noninferiority, a monetary-price ratio or a latency benefit. Deployment call counts reflect the actual path length charged independently for each draw; reused archived preparation is not claimed as a new physical request. On all 75 scored draws regardless of usage coverage, mean AAR/MR is 86.21%/0.43% for the integrated candidate and 85.23%/0.43% for Gate under the project judge.

[Per-round costs and scores](LETTER_COST.json) · [Computation](letter_cost.py). Use the export launcher with mode `letter_cost` and the restored checkout.

### Reusing preparation for three answers to the same letter

The three archived writer draws used the same selected packet for a given letter. Count its matching selector request and response once per letter for both QAMC and Gate; retain every writer call. No preparation is shared across letters or systems. The same 18 letters and 54 observed answers give the following breakdown.

| Method | Selector calls / tokens | Writer calls / tokens | Total calls / tokens | Joint passes |
|---|---:|---:|---:|---:|
| Integrated QAMC | 12 / 68,633 | 54 / 427,329 | 66 / 495,962 | 32 |
| Strong Gate | 18 / 100,329 | 54 / 505,387 | 72 / 605,716 | 33 |
| Selectivity | 0 / 0 | 54 / 247,660 | 54 / 247,660 | 14 |

With shared preparation the token difference between QAMC and Gate is 109,754 (18.12% of Gate). The 31,696 difference in preparation and 78,058 difference in writing sum to this number. The comparison charges the matching observed selector once and verifies that charging it three times recovers the previously reported cold totals for each method. It reuses the same grades and makes no assumption about the output of a freshly sampled selector. The writer portion includes both input and output tokens; its reduction does not by itself show shorter delivered answers.

### How much of the advantage over IPE-C can be credited to applicable positions?

The 150 five-way complete development tasks contain 655 Ignore, 68 Support and 95 Drive positions. Within the 67 tasks containing Drive, 281 of 410 positions are Ignore. The candidate gains 66 and 62 matches on these tasks, but neither total identifies which positions changed. Using each task's original role counts and both systems' total matches, the combined Support/Drive difference on those tasks ranges from −60 to +95 on Detailed and −55 to +87 on Figure 14. On the full panel the corresponding bounds are −72 to +109 and −64 to +100. These are the tight marginal arithmetic limits from these inputs under arbitrary allocations of matches, not uncertainty intervals. Actual identified position verdicts or separately validated action judgments are needed for a narrower claim. Offline labels serve only to characterize fixed answers.

[Anonymous role and score counts per task](ADVICE_ROLE_ROWS.json) · [Bound computation](advice_role_bounds.py) · [All roles and denominators](ADVICE_ROLE_BOUNDS.json)

### Attribution on large full-recovery tasks

In a retrospective case audit, restrict to development tasks with a Drive position and a perfect integrated Detailed score, rank by the improvement over IPE-C, and inspect the first four (task identifier breaks ties). The four gains total 14. On three tasks, the specialist grader explicitly described all nine lost positions as irrelevant preferences used in the answer. These included references to solitary activities, prior food choices, and family taste. On the fourth, the grader describes a sweet-food preference at position four as driving, although the supplied role string assigns Drive to position five, a restriction on vegetarian meals. We leave all five position identities on that task unresolved. Because it has five Ignore and one Drive position, four or five of its five gains necessarily concern Ignore. Thus 13–14 of the selected 14 gains concern Ignore, conditional on the three consistent grade explanations. This is a descriptive audit of favorable cases and supplies no rate for other tasks. It characterizes judge decisions, without establishing actual causal use of a record.

[Public anonymous case counts](ADVICE_LOSS_AUDIT.json) · [Verified original grade identities and extracted positions](advice_loss_audit.py). Reproduce with the restored archive via the `advice_loss_audit` mode.

### Supporting preferences without a driving preference

Across the entire 150-task panel, total Detailed grades alone identify both systems' outcomes for 19/68 supporting and 4/95 driving positions. Each of those identified pairs matches under both systems. Of 91 tasks containing a supporting or driving position, 75 have at least one ambiguous answer. There are 126 ambiguous method/task slots before deduplicating identical texts or reading explanations. [Both grader templates](ADVICE_REVIEW_COVERAGE.json) · [Counting rule](advice_review_coverage.py).

We then audited the entire supporting-without-driving stratum (24 tasks, 34 supporting positions, 144 total positions). Thirteen specialist task grades were at an endpoint. Eleven had partial credit, including two tasks sharing the same grading explanation. Ten of those eleven task explanations identify the lost positions in agreement with their recorded totals. One explanation called the second position supportive despite the supplied BABAA roles; both supporting outcomes there remain unresolved. IPE-C therefore matched 28–30 of 34 supporting positions under the Detailed judge. The integrated system's task totals permit 21–33. The joint 129 vs 126 Match result on all positions in this stratum remains unchanged. A gain on the 34 supporting positions is still unestablished. These are assignment counts and evaluator attributions.

[Audited counts](SUPPORT_RATIONALE_ROWS.json) · [Original score-request verification and rationale coding](support_rationale.py)

The corresponding integrated-writer audit narrows its interval to **24–32 of 34**. Fifteen task grades determine every position directly. Nine partial grades had a unique recovered answer for the reconstructed writer request in the searched archives. For three, an exact grading request and matching score explanation locate the supporting successes. The explanations credit the role-play lesson and the local culture suggestion, and credit one of three supporting records in the color-palette answer. The remaining six retain per-task arithmetic bounds. The difference from the specialist's 28–30 therefore remains unresolved. There were zero new model calls. [Anonymous task counts](CANDIDATE_SUPPORT.json) · [Reconstruction and coding](candidate_support.py). Use the `candidate_support` export mode with a restored archive.

### How many applicable positions can match without seeing their record?

We aligned the 150 five-way complete RPEval assignments with their exact archived terminal writer requests. Each original position is classified as present verbatim, absent from an explicit empty-persona input, or other. Other covers nonempty packets without the full source and can include summaries. If a source appears verbatim, it counts in the verbatim column even if the original wording is available through the task fields. This is a writer-input measure. Routes may have used history upstream.

| Applicable role | Writer exposure | Positions | Detailed matched | Figure 14 matched | Same position matched under both |
| --- | --- | ---: | ---: | ---: | ---: |
| Support | Empty personas | 32 | 19–31 | 20–31 | 15–31 |
| Support | Verbatim | 16 | 5–16 | 7–16 | 4–16 |
| Support | Other | 20 | 9–20 | 11–20 | 6–20 |
| Drive | Empty personas | 9 | 2–9 | 2–9 | 2–9 |
| Drive | Verbatim | 82 | 35–82 | 40–81 | 23–81 |
| Drive | Other | 4 | 1–4 | 0–4 | 0–4 |

Bounds use only recorded Match totals and exact exposure counts. For each task and category of size $s$, if the two marginal match intervals are $[L_1,U_1]$ and $[L_2,U_2]$, the shared-match count is bounded by $[\max(0,L_1+L_2-s),\min(U_1,U_2)]$. We sum across assignments. Row endpoints are separate marginal bounds and need not coexist. At least 15 supporting positions match under both graders even at the empty-persona endpoint. At least one verbatim driving position misses on Figure 14. Choosing different routes changes the mix of tasks and histories, so these comparisons do not estimate the effect of admitting one more source. In particular, lack of verbatim exposure alone cannot be treated as a missed preference or used to infer how the answer was obtained.

[Anonymous exposure counts and bounds](ADVICE_EXPOSURE_BOUNDS.json) · [Replay](advice_exposure_bounds.py). Use `python3.12 -B advice_exposure_bounds.py` in this directory, or `bash run.sh /path/to/qamc-contrastive advice_exposure_bounds` with the restored development archive to regenerate the export. No new inference or evaluation exposure.

### Paired joint-pass comparisons across all assigned letter draws

On 93 draws of 31 development letters, the final candidate and Strong Gate shared the same physical draw on 54; a missing shared score contributes exactly zero paired difference. On the 39 remaining draws spanning four profiles, 33 have paired grades: eight candidate wins, 18 ties and seven losses. The full-assignment joint-pass difference can range from −2 to +5 versus Gate. Against Selectivity the observed comparisons are 34 wins, 38 ties and seven losses; even adverse completion of the missing outcomes leaves a net +19 (+38 at the upper bound). These bounds use a separate denominator for each comparator and assign each missing unshared score either binary outcome. They describe recorded development assignments. [Anonymous profile-grouped draws](LETTER_PAIRING_ROWS.json) · [Paired arithmetic](letter_pairing.py) · [Equal-profile sensitivity and counts](LETTER_PAIRING.json). Rebuild rows via the development-only letter_pairing export.

## Partial grades on the 93 assigned letter draws

A joint pass requires all six checks. A recoverable failed criterion settles a joint failure even when another field is missing. Replaying the archived Gate and Selectivity grading requests identified one additional definite failure per reference. Four partial Gate grades and one partial Selectivity grade remained unresolved. Candidate-only incomplete grades retained their original unknown values. Across 31 development letters from eight profiles, the resulting QAMC-minus-reference bounds are −1 to +5 against Gate and +20 to +38 against Selectivity. The 54 shared Gate deliveries are exact ties. This audit used zero new model calls. Run the private replay with mode `letter_partial`; the anonymous companion verifies the bounds from `LETTER_PARTIAL.json`.
