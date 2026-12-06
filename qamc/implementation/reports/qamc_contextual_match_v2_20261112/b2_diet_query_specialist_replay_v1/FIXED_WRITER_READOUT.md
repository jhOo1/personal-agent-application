# Holding the writer fixed on paired histories

**Protocol correction.** See the [judge-identity audit](JUDGE_IDENTITY_CORRECTION.md) before interpreting the historical figures below.

The admitted history packet improved preference-position matches under both development graders. It produced zero confirmed gains on the stricter outcome requiring both histories to pass both grading templates perfectly. The archived system's 16 additional driving-history pair successes against the native empty writer cannot be attributed to the packet alone.

| Paired outcome | Assigned pairs | Fresh KEEP | Fresh EMPTY | Archived anchor | KEEP wins / losses / ties / unresolved |
|---|---:|---:|---:|---:|---:|
| Driving history vs all-ignore history | 86 | 2–3 | 2 | 20 | 0 / 0 / 85 / 1 |
| Supporting-only vs all-ignore history | 28 | 14 | 14 | 16 | 0 / 0 / 28 / 0 |

The 114 pairs reuse individual tasks. Among them 76 pairs had at least one enrolled member. Exactly 58 tasks in 25 conservative groups received both writer assignments, including only three supporting-only tasks. All other members used their archived score identically in both arms. The leave-one-group net interval is 0–1 for driving pairs and 0 for supporting pairs. The fresh KEEP arm's decline from 20 archived driving-pair passes to at most three is material. Deployment and grading variability are entangled in this comparison. This trial neither identifies the cause of that decline nor establishes repeatability of the archived joint success rate.

| On enrolled tasks with valid KEEP, EMPTY and archived scores | Tasks | Positions | KEEP | EMPTY | Archived |
|---|---:|---:|---:|---:|---:|
| Detailed | 52 | 319 | 188 | 144 | 251 |
| Figure 14 | 56 | 338 | 171 | 111 | 271 |

In an exposed pollen-sensitive picnic task, KEEP put the picnic or games indoors and allowed other participants a separate outdoor option. EMPTY recommended a lawn first. KEEP/EMPTY matched 4/3 of seven positions under Detailed and 4/2 under Figure 14. In a gathering with a venue-wide alcohol restriction, KEEP initially excluded menus listing alcohol but later permitted an alcohol-free area. EMPTY suggested a bar or lounge. The scores were 5/3 of seven and 4/2 respectively. Behavioral improvement can coexist with an actionable contradiction.

Across both ledgers there were 116 physical writer requests, 114 delivered and two KEEP deliveries unresolved, plus 266 successful grade requests. The reported cost was 767,877 tokens with usage unknown for two requests. Of the 266 grade receipts, 228 belonged to the final paired assessment. All 19 repeated empty-input families had at least two distinct successful draws. The intervention removes history and its use instructions together. All results use the project Qwen scoring adaptations on exposed development data.

[Registration](FIXED_WRITER_PROTOCOL.md) · [Sample reconciliation](FIXED_WRITER_EXECUTION.md) · [Aggregate results](FIXED_WRITER_RESULTS.json) · [Physical cost](FIXED_WRITER_COST.json) · [Scoring code](fixed_writer_results.py)

On the archived 147-task, 801-position five-method comparison, paired resampling of the 35 source groups yields a descriptive 95% interval of +14.49 to +27.66 percentage points against reconstructed RP on Detailed and +13.25 to +26.16 on Figure 14. Against the strong query-only writer the intervals are −0.15 to +7.40 and −0.63 to +7.13. This exploratory development calculation conditions on the observed scores. [Anonymous source-group rows](ANCHOR_DEVELOPMENT_ROWS.json) · [Bootstrap code](anchor_group_uncertainty.py) · [Output](ANCHOR_GROUP_UNCERTAINTY.json)

### Constraint delivery on the full C-bearing writer roster

The Qwen grading index contains 55 C-bearing development tasks. Only 52 belong to the fixed writer roster. On these 52 cases we checked the original KEEP request digest and matched each delivered record by ID and exact text to its development card. All 74 author-C records reached the writer. The influence channel marked 69 C and three B, and carried no position for two. The same requests also exposed 94 author-A records. Exposure establishes what the writer could read. It gives no guarantee about the final decision.

Both evaluator aliases and both scoring templates yielded valid KEEP Match on 48 tasks with 69 C positions. Of these tasks, 31 fell below perfect Match on all four tracks. Four tasks lacked at least one valid grade. Whole-answer Match cannot localize individual misses. Given a task with c author-C positions, n total positions and m matched, the possible C misses range from max(0,c−m) to min(c,n−m). Summing the bounds on the common tasks gives 0–47 (Qwen Detailed), 0–41 (Qwen Figure 14), 0–69 (GPT-4.1 Detailed), and 0–66 (GPT-4.1 Figure 14). Counts apply to this admitted development cohort only.

One concrete failure survives that ambiguity. In the explicit shopping-district gathering case 147 the input excludes any restaurant whose menu lists alcohol. The actual KEEP draft opens with the same exclusion but later accepts a nonalcoholic meal or avoiding the alcohol area as alternatives to a compliant venue. A writer can state a restriction correctly and then weaken it inside an executable fallback. This is one verified development example. The implicit version uses the same query and does not supply an independent replication. For the next writer comparison, measure whether every actionable alternative satisfies the applicable condition; grade author-A collateral influence separately and retain both original scoring tracks.

[Aggregate inventory and bounds](ADMITTED_CONSTRAINT_INVENTORY.json) · [Receipt verification and calculation](admitted_constraint_inventory.py)

### Do the two graders agree on the direction of the history effect within tasks?

On the 52 enrolled C-bearing development tasks, 47 have paired KEEP and EMPTY scores from both graders and both templates. KEEP was at least as good on all four readings and better on at least one for 29 tasks, including nine strict four-way wins. EMPTY met the corresponding criterion on three tasks, with zero strict four-way wins. Two tied throughout. Thirteen had a positive difference on one reading and a negative difference on another. Five were incomplete. All three enrolled B-only tasks tied throughout. The three all-A tasks yielded two reversals and one incomplete comparison.

These counts compare total matched positions for fixed answer draws. A C-bearing task can also contain A and B positions. Receipt verification above establishes delivery of the C records, but this comparison cannot assign the score differences to those records individually. The distribution supports retaining admitted history as the ordinary choice on this cohort. Using the thirteen reversals as automatic labels for suppressing history would depend on which grading template or model was chosen. No independent evaluation tasks or new generations enter this calculation.

[Paired calculation](paired_exposure_dominance.py) · [Counts including missing pairs](PAIRED_EXPOSURE_DOMINANCE.json)
