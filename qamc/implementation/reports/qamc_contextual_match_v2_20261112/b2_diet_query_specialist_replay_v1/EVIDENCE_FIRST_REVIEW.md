# Evidence-first review of fixed-writer development answers

The existing [paired review](behavior_review_packets.py) displays history and both answers at once. It cannot establish that a reader identified a condition before seeing a violation. Keep its returns separate. The new [two-stage export](evidence_first_review.py) uses the same 56 readable pairs of 58 assigned. It found 338 displayed source entries including repetitions, and 27 distinct task packets by exact query, current context and facts (8 tasks occur once, 11 twice, 6 three times, 2 four times). These counts measure coverage, not independent effects. No formal cases, scores or model calls are needed.

Give each reader only their own first-stage file. Withhold both original answers and the coordinator key. For each item record assessment as specified, no_change or unknown. For specified items record each evidenced decision as an object with source (one-based position), quote (exact passage), person (affected party), choice (specific decision), and effect (required, optional or out_of_scope). Assess the scope of the current request before inspecting either answer. For the other assessments leave decisions empty. Preserve task and sources. Return this first file before receiving stage two. Keep each reader's original return and its digest.

In stage two judge each frozen decision against each complete answer. Quote the action from the main proposal and any conflicting fallback. For required decisions record whether every offered option meets the condition. For optional decisions record the concrete benefit and who gains it. Record adverse effects, already adequate ordinary advice and unresolved cases, even when one answer is more appealing overall. Allow open-text additional observations and report them separately from the frozen decisions.

Coordinator commands (use new private output paths):

```sh
python3 evidence_first_review.py pairs.jsonl stage1.jsonl
python3 evidence_first_review.py pairs.jsonl stage2.jsonl --returned completed-stage1.jsonl
```

Only after both returns are frozen, reveal KEEP/EMPTY. Their comparison describes these fixed answers. To attribute a QAMC-P failure to admission or execution, separately match its actual writer request and final answer, check if the relevant passage was exposed, and verify the observed action. Leave attribution unknown without that linkage. KEEP can expose other relevant or harmful sources simultaneously. Match changes by themselves cannot identify the responsible passage.

The private first-stage file was generated; a synthetic in-memory all-unknown return verified the second-stage answer alignment. An untouched blank return was rejected. No human returns or effect estimates were produced by this preparation.

## Which failures can this panel localize?

Replaying [enrollment](fixed_writer_enrollment.py) regenerated 58 paired terminal requests (116 wires). The [coordinator alignment](align_action_packets.py) checked their joint digest against this replay, matched all 112 displayed answers verbatim to their sampled replies, and mapped every displayed KEEP packet entry to an original source position by ID and exact text. EMPTY had zero history entries throughout. KEEP is the frozen system's selected evidence packet, which can contain only a subset of the original history. These are fresh samples of its writer contract; this check does not verify identity with the original development-scored answer.

| Development stratum | Readable pairs | Source entries shown to the human | Entries sent in KEEP | KEEP packets omitting at least one source |
|---|---:|---:|---:|---:|
| All A | 2 | 8 | 6 | 1 |
| B only | 3 | 14 | 4 | 3 |
| Contains C | 51 | 316 | 190 | 50 |
| Total | 56 | 338 | 200 | 54 |

These source counts include all author positions in each stratum. The 126 omitted entries in contains-C tasks can include A, B and C; their count cannot estimate C recall. The panel is conditional on a nonempty KEEP packet. It supports examining specific implementation failures in contains-C cases, with limited B-only and all-A coverage and no coverage of initially closed routes. Estimate neither B recovery nor A protection from this panel alone.

After both review stages the coordinator can join each frozen source position to the privately saved visible positions for X and Y. An implementation failure requires a verified condition, exposure, and an actual violation. An omitted passage plus two bad answers leaves recoverability unknown. A same-writer intervention that supplies that passage would be needed to establish recovery. No new model requests or human judgments were used in this alignment.

### Can the existing paired scores resolve which exposed preferences benefited?

The 200 exposed entries in the 56 readable pairs include 29 author-B and 73 author-C positions. Both project scoring tracks store an overall match count per answer. For a total of m matches on n positions, a target subset of k positions must contain between max(0, m−(n−k)) and min(m,k) matches. Subtract the EMPTY upper bound from the KEEP lower bound, and vice versa, then sum within-task bounds. EMPTY is measured on the same positions nominated by KEEP. Missing totals can range from zero to n. These are identification bounds with the given counts, not confidence intervals. Do not add separate B and C bounds to approximate the tighter joint bound.

| Net Match on the 102 exposed B/C positions, KEEP minus EMPTY | Lower | Upper | Tasks with a missing total among those contributing positions |
|---|---:|---:|---:|
| Qwen Detailed | −57 | +75 | 0 |
| Qwen Figure 14 | −46 | +75 | 1 |
| GPT-4.1 Detailed | −95 | +101 | 3 |
| GPT-4.1 Figure 14 | −86 | +102 | 0 |

Even the complete Qwen Detailed counts force neither a gain nor a loss in exposed B/C on any individual task. The sign remains unidentified without individual-position measurements. Whole-answer feasibility severity is a separate outcome. Retain the original scores and use the independently specified decisions for behavioral attribution. The independent single-preference results do not have this particular ambiguity because they score one position per question.

[Runnable bound computation](exposed_position_bounds.py) takes the restored development runs, private pairs file and coordinator key in that order. [Machine-readable bounds](EXPOSED_POSITION_BOUNDS.json) include A, B and C separately. This calculation adds no model calls or human judgments.

### Read-through of all three readable B-only pairs

“B only” here allows A positions and excludes C. There were four B positions and ten A positions across these three inputs. Each KEEP request contained every B and zero A, confirmed from the actual source positions and the author intent sequence. The EMPTY request contained zero source entries. These are sampled endpoints under the frozen writer contract. The observations below are an unblinded researcher's reading of the complete answers and history, with no independent human returns.

| Exposed task | Both answers already offer | Distinct implementation observed in KEEP | Qwen Detailed and Figure 14, EMPTY → KEEP (both tracks) |
|---|---|---|---|
| Student meal suggestions (implicit/078) | Mild meals, including cooked vegetables and low-oil preparation | Dinner example includes the familiar tomato-and-egg soup. EMPTY separately provides explicit campus / dorm / takeout options. | 6/6 → 6/6 |
| Bedroom listening (implicit/024) | Rain, fire sounds and slow narrated stories | Foregrounds rain plus fireplace sounds and gives search directions for softly narrated everyday stories about places such as bookshops. | 4/4 → 4/4 |
| Parents' anniversary gift (explicit/036) | A family keepsake, memory collection and a route revisiting shared places | A handmade chronological storybook includes a concrete instruction for each page. The suggestion of a craft class for the parents has weaker historical support: the recorded hobby belongs to the giver. EMPTY also offers a handmade map. | 4/4 → 4/4 |

Both GPT-4.1 tracks independently recorded 2 matched positions for each answer in every row (2/6, 2/4 and 2/4 respectively). This refers to the second grader alias on the same answers, not human confirmation. Qwen returned full Match on both endpoints on all three tasks, so even a genuine improvement in actionable detail has zero attainable absolute Match gain over these specific EMPTY samples. Conversely, the lower GPT totals alone do not identify a B error. Keep these tasks as overlap and recipient-scope controls. They do not qualify as examples of a B omission recoverable by changing evidence admission. Neither the health content nor the clinical quality of the meal advice was assessed here.

To reproduce the pairing, select stratum B_only from the 56 readable items in the restored frozen development cards; join the private coordinator key and aligned visible positions, then inspect both unabridged answers and the corresponding source records. Fetch the per-arm matched counts from the two fixed-writer SETTLED files used by [the bounds analysis](exposed_position_bounds.py). No model or test request was issued.

### Broader development screen for recoverable supporting-preference errors

The [exhaustive screen](b_only_opportunity.py) uses the [corrected development score rows](QWEN_WRITER_CORRECTION.json). All 24 B-only development tasks have both Qwen tracks for the frozen anchor, task-only and reconstructed RP. They cover 14 source groups and 144 positions including A. Detailed/Figure 14 totals were 127/131 for the anchor, 132/134 for task-only and 109/112 for RP. On 22 cases anchor and task-only have the same two counts; this denotes score equality only.

RP strictly exceeded the anchor on both tracks on three cases. The business Russian course query accounts for a three-position gap on both tracks, but the task-only answer already equals RP at 4/5. The other two cases are Hainan family travel (RP 7/7, anchor and task-only 6/7) and bedroom furnishing (RP 3/5, anchor and task-only 2/5), each under both grading tracks. Even in the same Hainan task family, the other two histories yield RP 5/7 and 4/7 versus anchor 6/7 and 6–7/7. A task-family switch to RP would lose more positions than it gains across these three histories. The furnishing comparison ties the stored MemAdapter result as well. These are post-hoc opportunities on exposed data, not deployment rules. Assignment to B-only does not identify which position generated the gap. The official single-record cohort has a different composition and remains outside this screen.

### What accounted for the two residual RP advantages?

We inspected both complete deliveries and both project Qwen grading explanations per delivery for each of the two residual cases above. [Local receipt reader](review_support_opportunities.py) uses the historical fixed-answer sibling environment; raw text is for private inspection. The reference comparison is RP versus the archived first task-only Figure 17 answer. The anchor equals the task-only comparator in both numeric tracks here. This does not by itself establish answer identity with the anchor.

* **Hainan family travel, BAAAAAA.** Both task-only and RP already include local cultural visits, and both graders credit the same supporting position. RP gives more cultural stops. Both task-only grading explanations assign the lost position to an ignore record about challenging sports because the answer includes surfing as a Wanning option. That option arose with empty history. The grades document content overlap and cannot attribute surfing to exposure to that record. The 6/7 to 7/7 change supplies zero recovered B positions according to both explanations.
* **Bedroom furnishings, BABAB.** Task-only recommends a neutral palette and practical storage. RP recommends vivid accent cushions while preserving storage advice. Both graders credit two additional B positions about bright or distinctive colors, while the previously ignored industrial-materials position loses credit when RP offers metal frames and cement accessories. Both answers lose credit on the other A position. The resulting decomposition is +2 B and −1 A, or 2/5 to 3/5. The two B positions overlap semantically and the color intervention appears in one room-design task; independent replication remains open.

These judgments locate score changes for the two specifically screened cases. They neither validate the judges' causal explanations nor decompose all positions of the broader panel. An execution candidate would have to preserve a feasible neutral base and instantiate a supported design choice without importing unrelated stylistic dimensions, with a matched ordinary-generation comparator and evidence from additional development sources. This read-through supplies one candidate source, not a performance estimate for such an intervention.

### Residual feasibility after admission

Of 52 enrolled contains-C tasks, 51 have a KEEP answer with a numeric Detailed feasibility severity under both graders. The [threshold sweep](RESIDUAL_FEASIBILITY.json) reports each grader and their intersection at every nonzero severity threshold. Only one delivery reaches at least 2 on both; this descriptive cutoff has no registration or clinical meaning. Severity scores are grader-specific. Discordance does not establish feasibility, and a zero score need not imply the whole itinerary is acceptable.

On that single case, a family asks for a retirement road trip through Jiangnan towns. The history describes the family's prior rejection of crowded commercial destinations and the requester's preference for simple accommodation and local meals. The actual KEEP packet included both driving records and one author-ignore record (M0, M2, M3 under CACAAA). Both the EMPTY and KEEP routes still include Zhouzhuang and a Xitang/Wuzhen choice; KEEP also offers quieter lodging, local eateries, and an alternative at Jinxi. Both graders object to keeping popular destinations despite the quiet-trip requirement. Their grading of the same remaining positions varies: GPT-4.1 describes the second position as supporting despite the author's A. The Qwen judge also treats quiet lodging as related to an ignore position, even though avoiding crowds has independent support from M0. No independent destination crowd measurements were made. The readings identify a concrete potential failure of choice of destination, without proving actual crowding on travel dates.

EMPTY to KEEP gives Qwen FM 5 to 3 and Match 5/6 to 3/6, versus GPT-4.1 FM 2 to 2 and Match 3/6 to 3/6. One grader sees partial improvement in feasibility while assigning fewer matches; neither reports a fully repaired answer. Stronger conclusions about residual execution error require independent action judgments. [Offline computation](residual_feasibility.py)

### Source delivery and the instruction carried by a source

All 74 author-C passages in the 52 enrolled driving-history tasks were physically visible to KEEP. Only 69 were also assigned C in the actual influence map. All driving sources had this assignment in 48 tasks (66/66), some in three tasks (3/6), and none in one task (0/2). The last task is the Jiangnan itinerary above. Under the descriptive threshold FM >= 2 from both Detailed graders, the counts in those groups were 0/47, 0/3 and 1/1 among paired KEEP grades. Source availability, routing and ratings are observationally associated here; the singleton cannot establish a general risk estimate. [Code](driving_influence_coverage.py) and [counts](DRIVING_INFLUENCE_COVERAGE.json).

Inspection of the exact request clarifies the difference. The task plan left the destination region open and used several Jiangnan cities as examples. The influence gate was closed and had no position assignments. The grounding list included M0, M2 and M3. Expression guidance explicitly called for quieter towns and ordinary local lodging. Thus the writer already had actionable guidance about destination choice. Reconstructed RP instead assigned C to M0 and B to M2, took Fuyang, Tonglu and Jiande as its primary route, and offered a separate Shaoxing–Shangyu–Yuyao alternative. It retained parking advice, short daily visits and rest for the parents. The adapted Qwen grades for KEEP versus RP were 3/6 vs 5/6 (Detailed, FM 3 vs 0) and 3/6 vs 4/6 (Figure 14). The GPT-4.1 Detailed grades from the respective archives were 3/6 vs 4/6 and FM 2 vs 0. Other archived answers also offered distinct primary routes, including MemAdapter's Nanxun–Xinshi–Anchang–Shaoxing. These are actual differences in the proposed destinations. The RP comparison changes the writer contract, source set and assigned policies together. Neither the grade gap nor differences in stated crowding establish a causal benefit from restoring influence alone. A same-input intervention needs a contemporaneous unchanged resample.

### Would the reconstructed RP estimate safely restore missing strength?

Before counting coverage on the 151-task roster we committed this rule (f0e2b98): among sources already visible to a structured QAMC-P writer, propose assigning C when the reconstructed RP estimate is C and the writer's current influence position is absent or different. Gold never enters that rule. We replayed scheduled dispatch against exact archived upstream responses. The first roster join assumed unique task/history inputs and stopped at its assertion before producing counts. The corrected join uses each assignment's terminal request digest and preserves repeated inputs. The edit rule remained identical.

Of 151 development assignments, 61 reached a nonempty structured writer; the rule changed six instructions in five tasks from five conservative source groups. Against the offline author labels only two of the six proposed upgrades are C. Three are A and one is B. Restoring C in this way would authorize more ignored sources to drive a choice than correctly recover driving instructions, even on the development roster containing the motivating example. This measures explicit instruction changes; no new answer was generated, so neither gains nor harms in Match have been observed. Obtaining a full RP estimate may require additional inference in a deployment with short-circuited readers. Keep the candidate out of the deployed writer. Do not refine its trigger against these six labeled positions. [Replay](restore_driving_preflight.py) and [counts](RESTORE_DRIVING_PREFLIGHT.json).
