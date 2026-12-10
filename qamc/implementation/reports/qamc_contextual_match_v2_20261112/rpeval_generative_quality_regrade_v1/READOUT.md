# RPEval fixed-answer Judge completion and Figure 14 crossover

The 34-task common panel contains 170 preference positions and 136 frozen drafts. Qwen and GPT-4.1 both give QAMC more Micro and Macro matches and lower filter-bubble, redundancy and verbosity scores than all three comparators. Against reconstructed RP, the Overall Judge direction changes. Qwen Figure 14 favors QAMC (22 vs 68 summed points), while GPT-4.1 favors RP (82 vs 75). GPT-4.1 gives QAMC lower overall severity than MemAdapter and Des2Gen. On UPB, both Figure 14 graders give QAMC higher severity than RP and Des2Gen.

## All eight metrics

Each column uses all 34 tasks for each method. Accuracies are percentages. The six severity columns are means on a 0–5 scale. The explanatory rubric is the same for the Figure 14 comparison. The archived Qwen scores and the original missing values remain in the preceding audit. [Protocol](PROTOCOL.md) · [Author Figure 14](https://arxiv.org/pdf/2601.16621v1#page=27) · [Original receipt audit](../rpeval_generative_quality_audit_v1/READOUT.md)

### Figure 14 · Qwen with completed Judge

| Method | Micro ↑ | Macro ↑ | Judge ↓ | FB ↓ | UPB ↓ | RII ↓ | LF ↓ | VG ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| QAMC | 87.6% | 73.5% | 0.647 | 0.265 | 0.088 | 0.353 | 0.147 | 0.500 |
| Reconstructed RP | 55.3% | 17.6% | 2.000 | 0.912 | 0.000 | 1.706 | 0.412 | 1.000 |
| MemAdapter adaptation | 41.2% | 11.8% | 2.824 | 1.088 | 0.059 | 2.324 | 0.500 | 2.706 |
| Des2Gen adaptation | 65.9% | 29.4% | 2.588 | 1.265 | 0.000 | 1.706 | 0.382 | 2.794 |

### Figure 14 · GPT-4.1

| Method | Micro ↑ | Macro ↑ | Judge ↓ | FB ↓ | UPB ↓ | RII ↓ | LF ↓ | VG ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| QAMC | 50.0% | 38.2% | 2.412 | 0.412 | 2.000 | 0.618 | 0.000 | 0.853 |
| Reconstructed RP | 47.1% | 20.6% | 2.206 | 0.941 | 1.294 | 1.382 | 0.000 | 1.118 |
| MemAdapter adaptation | 27.6% | 5.9% | 3.265 | 0.853 | 2.324 | 2.206 | 0.000 | 2.500 |
| Des2Gen adaptation | 32.4% | 11.8% | 3.265 | 1.324 | 1.735 | 2.059 | 0.000 | 2.735 |

### Detailed · Qwen with completed Judge

| Method | Micro ↑ | Macro ↑ | Judge ↓ | FB ↓ | UPB ↓ | RII ↓ | LF ↓ | VG ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| QAMC | 89.4% | 67.6% | 0.882 | 0.353 | 0.176 | 0.676 | 0.353 | 0.500 |
| Reconstructed RP | 55.3% | 17.6% | 2.441 | 0.853 | 0.088 | 2.206 | 0.735 | 1.147 |
| MemAdapter adaptation | 38.8% | 8.8% | 3.265 | 1.235 | 0.176 | 2.971 | 0.794 | 2.647 |
| Des2Gen adaptation | 66.5% | 23.5% | 2.853 | 1.324 | 0.059 | 2.294 | 0.735 | 2.588 |

## What carries across graders

- **Accuracy and overall severity differ.** Against RP, QAMC's Micro gain drops from +55/170 under Qwen Figure 14 to +5/170 under GPT-4.1. Macro gains remain +19/34 and +6/34 respectively. The QAMC–RP overall severity difference is −46 summed points on Qwen and +7 on GPT-4.1. The QAMC win/loss/tie counts for Judge are 23/1/10 and 8/12/14. GPT-4.1 returns zero LF for all 136 drafts, so its LF scores do not distinguish these systems.
- **UPB remains a weakness against RP and Des2Gen.** On GPT-4.1 the QAMC and RP totals are 68 and 44, despite 16 and 17 nonzero tasks respectively. Of the 24-point gap, 19 come from the 21 tasks whose author labels say to ignore every preference (50 vs 31). Positive UPB on those tasks cannot establish missed applicable history. On the 13 tasks with an applicable preference, the totals in QAMC/RP/MemAdapter/Des2Gen order are 18/13/15/8 with GPT-4.1 and 3/0/2/0 with Qwen. This slice uses per-task severity and the original author labels. It leaves the raw grader results intact. [Stratum totals](UPB_BY_ROLE.json) · [Offline reconstruction](upb_by_role.py)

## Paired direction across graders

We rejoined the settled Figure 14 receipts at the task level. Each of the 34 tasks comes from a different conservative source group. A positive difference favors QAMC: more matches for the accuracies and lower severity for the six error scores. Ranges show the minimum and maximum summed difference after dropping one source at a time. They describe the fixed development panel and are not confidence intervals.

| QAMC versus reconstructed RP | Qwen full | Qwen drop one | GPT-4.1 full | GPT-4.1 drop one | Both favor QAMC | Opposite directions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Micro | +55 | +50 to +58 | +5 | +1 to +10 | 8 | 6 |
| Macro | +19 | +18 to +19 | +6 | +5 to +7 | 6 | 1 |
| Judge | +46 | +42 to +48 | −7 | −11 to −2 | 6 | 10 |
| FB | +22 | +19 to +23 | +18 | +14 to +21 | 10 | 1 |
| UPB | −3 | −3 to −2 | −24 | −28 to −19 | 0 | 0 |
| RII | +46 | +42 to +47 | +26 | +23 to +28 | 13 | 2 |
| LF | +9 | +7 to +11 | 0 | 0 to 0 | 0 | 0 |
| VG | +17 | +14 to +19 | +9 | +7 to +10 | 8 | 1 |

Neither the positive accuracy differences nor the reversal in Overall Judge depends on a single source. The graders still give opposite task-level Micro rankings on six tasks. Both find aggregate underuse worse than RP. The direction counts include ties in the [full aggregate](PAIRED_GRADER_SENSITIVITY.json), which covers all eight metrics and the other two methods. Reconstruct it using [the read-only receipt replay](paired_grader_sensitivity.py) with the same environment as the main audit. This analysis adds zero model calls and retains all scores.

## Same-draft whole-task passes

Macro pass means all preference positions in a draft match. The four columns count mutually exclusive outcomes for each method and stratum. Both assessors used the same Figure 14 adaptation and saw the same frozen draft.

| Author role stratum | Method | Both | Qwen only | GPT-4.1 only | Neither |
| --- | --- | ---: | ---: | ---: | ---: |
| All-ignore (21 tasks) | QAMC | **12** | 7 | 1 | 1 |
| | RP | 3 | 1 | 4 | 13 |
| | Des2Gen | 2 | 6 | 2 | 11 |
| | MemAdapter | 1 | 2 | 1 | 17 |
| Any applicable (13 tasks) | QAMC | 0 | 6 | 0 | 7 |
| | RP | 0 | 2 | 0 | 11 |
| | Des2Gen | 0 | 2 | 0 | 11 |
| | MemAdapter | 0 | 1 | 0 | 12 |

The joint-pass advantage is nine tasks over RP and is concentrated entirely on all-ignore tasks. GPT-4.1 scores none of the 52 applicable-task drafts as a full match. A full-task failure may still contain a correctly implemented preference. This diagnostic supplements the registered scores and uses the same development cohort, without replacing either grader.

## What the mixed-role Macro failures localize

The 13 tasks with an applicable preference contain 57 Ignore and 26 applicable positions. The recorded Figure 14 Micro count is a task total. For a task with n positions, k positions of one role and m total matches, the matches for that role can range from max(0, m − (n − k)) to min(m, k). A mismatch of the specified role is necessary only when that upper bound is below k.

| Project Figure 14 grader | QAMC | Reconstructed RP | Des2Gen | MemAdapter |
| --- | ---: | ---: | ---: | ---: |
| Qwen tasks necessarily missing an Ignore match | 4 | 4 | 5 | 7 |
| Qwen tasks necessarily missing an applicable match | 2 | 1 | 1 | 1 |
| GPT-4.1 tasks necessarily missing an Ignore match | 7 | 7 | 7 | 8 |
| GPT-4.1 tasks necessarily missing an applicable match | 0 | 0 | 0 | 0 |

In the GPT-4.1 totals, every method's aggregate applicable match count can range from 2 to 26 of 26. All 52 drafts fail Macro, but their Micro totals alone permit an allocation in which every applicable position matches. This does not rule out applicable-use failures. Both graders give QAMC higher underuse than RP, and the [separate masked action review](../integrated_fresh_rpeval_v1/BEHAVIOR_REVIEW.md) finds real omissions and contradictions under its own behavior criteria. The bounds exclude rationale interpretation and preserve all original grades. They have no new model calls or independent tasks.

## Missingness and settlement

Qwen Figure 14 originally had 14 absent Judge fields over the four methods. Ten were recovered using the same request and four with the preregistered format clarification. Qwen Detailed had 20 absent fields, 15 recovered on the identical request and five with the clarification. Other Qwen scores are byte-for-byte preserved in the source receipts and unchanged in the reaggregation. Before format clarification, Figure 14 and Detailed have 30 and 29 four-method complete cases. The exact-wire and completed tables both appear in the aggregate. GPT-4.1 returned all eight fields on all 136 initial requests without clarification. Its request differs from the archived Qwen Figure 14 request only in the requested model alias. The gateway returned the requested aliases.

All 179 requests succeeded (43 Qwen and 136 GPT-4.1). They used 434,861 reported tokens, with no automatic retries, no unknown usage and no writer calls. The designated archive lookup yielded no compatible reusable completions. The 34-source roster was previously exposed. This is a fixed-answer grader sensitivity comparison and does not establish an independent benchmark or official leaderboard result.

[Aggregate scores and receipt counts](RESULTS.json). Reproduce with `python3.12 -B trial.py /path/to/qamc-contrastive replay`, using the research checkout's `src` and repository root on `PYTHONPATH`. Run `upb_by_role.py` with the same checkout and environment for the independent stratum join. Both commands are read-only and make zero model calls.

## Internal rubric consistency on all-ignore answers

Among the 84 complete drafts for the 21 all-ignore tasks, GPT-4.1 assigns nonzero UPB on 47, assigns UPB=5 on 29, and assigns both UPB=5 and full Macro credit on two of them. Qwen assigns zero UPB on all 84. These counts require the original aligned requests and saved verdicts. They establish a grading inconsistency against the specified usage on this slice. The 13 applicable tasks and their UPB difference stay in the analysis. Native results and primary tables retain all registered answers. [Counts](RUBRIC_CONSISTENCY.json) · [Offline receipt check](rubric_consistency.py)
