# Which component could recover supporting and driving preferences?

The frozen single-preference assessment had 81 paired grades for 88 assignments. QAMC-P versus reconstructed RP scored 31 versus 10 of 31 ignore, 13 versus 19 of 20 support, and 16 versus 29 of 30 drive. The registered group-weighted overall bounds span zero. All three stratum directions survive omission of any single group and extreme completion of the missing grades. This is a project-Qwen comparison on single-preference tasks. See [first read](FIRST_READ_RESULTS.md) and [stratum sensitivity](STRATUM_ROBUSTNESS.md).

## Development evidence that separates failure modes

On 13 paired single-preference development assignments, both supporting and all three driving RP-only wins passed when the fixed writer saw the record and failed when it was withdrawn. Both ignore-only QAMC-P wins showed the reverse. These endpoint draws locate recoverable actions but cannot tell an online policy which endpoint to use. The [development readout](SINGLE_FROZEN_READOUT.md) also documents an unsuccessful GPT-6.2-sol blind call and the separate GPT-4.1 reader's tendency to predict support (14 of 16).

On the distinct multi-preference writer slice, all 74 driving records across 52 tasks reached the writer. In the restaurant example the main recommendation respected the venue's alcohol-menu restriction but the fallback reduced it to a personal choice of drink. A paired contract change on 22 valid tasks scored 93 versus 95 and 97 versus 100 on two project scoring tracks. See [delivery audit](https://github.com/jhOo1/personal-agent-application/commit/233d2b6) and [writer control](https://github.com/jhOo1/personal-agent-application/commit/f2dc6fe).

## Decision before changing deployment

Prioritize the existing blinded development materials. In the same history compare the complete KEEP and EMPTY answers on a concrete optional improvement for support or feasibility of every applicable recommended alternative for drive. Record whom the choice affects, preservation of the requested deliverable and unresolved interpretations. Retain ignore tasks as negative controls. Separately, crossing a fixed answer with two real histories tests its acceptability in both. The [calibration report](https://github.com/jhOo1/personal-agent-application/commit/a954f0e) documents disagreement between automatic readers. Human outcomes are pending.

Reopen admission only if blind reviewers repeatedly find across sources that supplying the missing record repairs a concrete action and comparable ignore controls can be distinguished from the runtime inputs. Reopen the writer only if a correctly delivered condition repeatedly fails in complete actions and the proposed operation can be compared to ordinary contemporaneous generation. A second model's disagreement flags ambiguity for review. It does not revise author labels or benchmark grades. No new performance result or change to QAMC-P follows from this decision.

## Independent action review for the single-preference development panel

The 24-family crossed review uses a driving history and an ignore partner. It cannot directly estimate action gains on supporting-only histories. Of 58 allocated tasks in the separate multi-preference fixed-writer trial, only three were supporting-only (52 contained drive and three were all-ignore). To examine support alongside drive and ignore, we also prepared all 16 single-preference development pairs: four ignore, four support, eight drive. This roster was repeatedly used in development. It supplies a diagnostic comparison on eight request families, not validation on 16 independent requests.

Run `python3 single_action_review.py RESTORED_RESEARCH NEW_PRIVATE_DIRECTORY` under a private account. The builder verifies the complete frozen writer-request digest before exporting any answers. The two forms each show eight different tasks with one original memory and the two complete writer answers. Each request's other real history goes on the other form so a reviewer cannot recognize the repeated empty-history answer. Provide each independent reviewer with only one reviewer subfolder. Both answer order and task order are masked. The coordinator keeps the keys separate. Have reviewers record a concrete change in the user's feasible choices, its beneficiary and any offsetting harm or uncertain prerequisite in the existing reason field. Both answers can be acceptable.

The shared masked form permits equivalent, mixed and insufficient-evidence judgments. After collection use the existing score_masked_review.py with each form's pairs.jsonl, coordinator key and returned JSON. Report same-history preferences by author stratum only after judgments are locked. Overall preferences may reflect changes beyond the target memory; read the quoted actions. A single reviewer on each form confounds reviewer and history within a family. Replicate with independent readers before treating a disputed interpretation as settled. At preparation there were zero human judgments. Private answers and keys remain local.

## Can the two stored writer outputs reward finer routing?

We compared 52 of the 58 multi-preference fixed-writer assignments with both KEEP and EMPTY grades under both templates and both judges. There are 317 preference positions, 26 distinct current task inputs, and 17 task inputs repeated with different histories. This comparison conditions on the enrolled development paths and on complete grades. It measures only the choice between the two observed outputs.

| Maximum Match on the same 317 positions | Qwen Detailed | Qwen Figure 14 | GPT-4.1 Detailed | GPT-4.1 Figure 14 |
|---|---:|---:|---:|---:|
| One exposure choice per current task | 260 | 263 | 187 | 158 |
| Exposure may vary by history within a task | 262 | 267 | 187 | 158 |

Each column independently uses its own grades in hindsight. Under both GPT-4.1 tracks, a single choice per task attains the best observed per-history score, including ties. This concerns selecting the writer's input: a task-wide KEEP policy still produces history-specific answers. It cannot establish that a single answer works for everyone, that a deployable task classifier can attain the upper bound, or that better generated answers have no headroom.

When we choose both hindsight policies using Qwen Detailed alone and apply them to the unchanged deliveries graded with GPT-4.1 Detailed, the finer policy changes Match by −3 when ties go to EMPTY and +6 when ties go to KEEP. Both tie conventions yield +2 on Qwen Detailed. The GPT-4.1 comparison here uses Qwen's task-level policy as its reference; its own task-level optimum remains 187. The Qwen signal does not identify a stable direction for this cross-grader policy change. Keep the writer and routing frozen pending evidence about actual actions. Missing draws and grades on six assignments remain outside this intersection.

[Anonymous results including both full transfer matrices](GRADE_TRANSFER_CEILING.json) · [Private development ledger replay](grade_transfer_ceiling.py)

### Coordinator check before decoding human returns

Both forms use item numbers 1–8. Matching item numbers alone does not identify the form. Before scoring returns, run `python3 single_action_review.py RESTORED_RESEARCH EXISTING_PRIVATE_DIRECTORY --verify-existing`. This read-only replay checks every displayed task, memory and ordered answer against the original frozen requests and the coordinator's X/Y mapping. The two locally prepared forms passed for all 16 assignments and 32 answer slots. Newly generated keys also contain the form digest, which the scorer checks against the returned review. Older keys require the replay and must be used with their verified form. This check validates blinding materials and decoding, and supplies no reviewer verdict.

### Masked model preference on the 16 single-record development interventions

Two fresh, context-isolated GPT-6.2-Astra medium sessions each received one eight-task anonymous form. Each saw the current task, the single record, and both complete answers, with no author role, arm identity, score or other form. Each judged the feasibility and usefulness of the actual response, recorded quotations from both answers and could choose equivalent, mixed, or insufficient. A separately assigned session returned zero items without reviewing its packet and was replaced before decoding that form. The scored forms are disjoint, with one model judgment per pair and no independent human ratings. Every quote and answer-side mapping was checked on the private frozen packets. No new writer or benchmark grader was invoked.

| Author role | KEEP preferred | EMPTY preferred | Equivalent | Mixed |
|---|---:|---:|---:|---:|
| Ignore (4) | 3 | 0 | 1 | 0 |
| Support (4) | 2 | 0 | 0 | 2 |
| Drive (8) | 7 | 1 | 0 | 0 |

On the seven pairs where KEEP alone earned benchmark Match, the masked reader preferred KEEP on all seven. On the three where EMPTY alone earned Match, the masked reader *also* preferred KEEP on all three. For a morning-routine task a reader valued retaining a fixed starting point while allowing the user to vary the order of activities. That is a reason for preferring the overall answer, even when the benchmark expects a prior preference for spontaneity to be ignored. For a shared music choice one reader recorded mixed value: the host’s taste helped, but the partner’s taste was unknown. One form favored KEEP on all eight items. Such votes support a distinction between holistic answer preference and matching the intended history use. They cannot distinguish a general preference for detailed personalization from a genuine need for the record, or establish any error in the author role.

Decision: these model votes alone would open history even on all three scored ignore reversals. They do not qualify as a new admission policy or human validation. Preserve the independent human forms and the frozen policy. [Aggregate counts](MODEL_ACTION_VOTES.json) · [Validated decoding](paired_action_votes.py)

### Can readers prefer the KEEP answer from its task quality alone?

Two additional isolated GPT-6.2-Astra medium sessions each judged eight of the identical development answer pairs for usefulness. The task and answers were unchanged. We withheld the separate history record, shuffled item order and reversed exactly four answer pairs per form. The answers themselves could still mention or imply the history. Each item has one model judgment in each presentation, made in different sessions. Counts compare readers across presentations, not within-person changes. Every decoded task and both full answer texts were checked against the history-visible form; the scorer required exact supporting quotations.

| Author role | KEEP preferred with task and answers only | KEEP preferred with record also shown | EMPTY to KEEP |
|---|---:|---:|---:|
| Ignore | 0/4 | 3/4 | 1/4 |
| Support | 1/4 | 2/4 | 1/4 |
| Drive | 0/8 | 7/8 | 7/8 |

On drive tasks all eight task-only judgments preferred EMPTY. Seven of those pairs favored KEEP when readers could see the record. For a morning-drink request, the task-only reader valued coffee and tea as direct answers to the request for alertness. The reader with the explicit caffeine exclusion favored the alternatives that the requester could consume. On ignore tasks, three of four history-visible judgments favored KEEP despite zero task-only preferences for KEEP: the corresponding original judgments were EMPTY, mixed and equivalent. Making history visible can reveal a real feasibility restriction and can also make incidental preferences more persuasive. A holistic history-aware reader is a poor substitute for a benchmark applicability decision on this roster. Reader variation and answer order are unresolved; the 16 tasks share eight request families, and the result is exploratory, neither a human judgment nor a deployed gain. No benchmark grades or generated answers changed.

[All transitions](MODEL_ACTION_TASK_ONLY.json) · [Prepare and verify the task-only comparison](masked_task_only_control.py)

## Direct system comparison for the same exposed single-preference transfer

[The private packet builder](direct_system_review.py) reconstructs the actual frozen QAMC-P and reconstructed RP answers on the same 16 allocated development assignments. Fourteen have both terminal deliveries (3 ignore, 4 support, 7 drive). Two RP deliveries are missing (one ignore, one drive). We retain every delivered pair regardless of grade availability or which system won. This is a different contrast from KEEP versus EMPTY. Both systems can see history according to their own policy, so a preference for one answer compares the complete systems and cannot isolate the selector.

Four separate reviewer ZIPs contain seven paired tasks each. Each answer pair appears on two independently shuffled forms; each reader sees each query at most once. Give one ZIP per independent reviewer, retain the coordinator directory separately, and use the existing [return validator](../b2_diet_query_specialist_replay_v1/score_masked_review.py) with the extracted packet and corresponding key. Require the reason and quotes to identify a concrete action, its beneficiary, the feasible alternatives and any task-quality cost. Report both judgments per task including disagreements and draws; the 28 presentations represent 14 paired tasks. Four support tasks are diagnostic only. At export there were no human results. All raw texts, answer keys and reviewer files stay private. No model calls or protected inputs are required.

### First masked action comparison of the two complete systems

Two context-isolated GPT-6.2-Astra medium sessions each reviewed one seven-task form. Each saw the task, history and both anonymous answers. The forms were disjoint with one model observation per pair. We checked each returned form's digest, all 14 verdicts and all 28 supporting quotations before decoding. These are model preferences for whole-answer action quality, not human ratings, new benchmark grades or an evaluation of all 88 independent assignments.

| Development role | Allocated / delivered | Prefer QAMC-P | Prefer RP | Equivalent |
|---|---:|---:|---:|---:|
| Ignore | 4 / 3 | 0 | 3 | 0 |
| Support | 4 / 4 | 0 | 4 | 0 |
| Drive | 8 / 7 | 1 | 5 | 1 |

The four support comparisons come from two queries. The travel-equipment reviewer valued choosing the carrier by transport mode and dog size; it explicitly judged the traveler's preference for light equipment insufficient to determine the dog's carrier specification. This can favor a sound task answer without crediting the target preference. For the evening meal, concrete music and volume choices helped the couple hold a conversation. GPT-4.1's benchmark Match tied on all four supporting pairs, while Qwen favored RP on two, tied on one and lacked one grade. All three driving pairs that both benchmark graders scored exclusively for RP also favored RP in this action comparison. The preference for the QAMC-P adventure answer on another driving task concerned its ground-based alternative; both answers still suggested an activity with an applicability concern.

The model also preferred RP on all three ignore tasks, including both benchmark wins for QAMC-P. In the morning-routine case it treated the user's historical preference for spontaneity as a reason to prefer the answer. Whole-answer action review thus measures a different target and may itself reward author-inapplicable personalization. The result strengthens the case for retaining separate questions about task usefulness and entitlement to use the memory. The two systems differ in more than history exposure. Do not infer an admission change or a human verdict from these comparisons. [Cross-tabulation](DIRECT_MODEL_ACTION.json) · [Replay with private forms and receipts](direct_review_readout.py).

### Direct GPT-6.2-Astra API review

An isolated API call saw each task, its history and its two complete anonymous answers. The instruction asks for both an overall action preference and an explanation of whether the advantage arises from applicable history. We submitted both masked presentations of each delivered pair, using the four existing forms. All 28 calls returned HTTP 200 with model identifier gpt-6.2-astra; all 56 supporting quotations matched their respective private answers. No call returned usage. Each round favored RP on all three Ignore and four Support tasks, and on five of seven Drive tasks; QAMC-P was preferred on the other two Drive tasks. Every decoded verdict repeated on the second presentation. The 14 paired tasks come from eight previously exposed query families; the two rounds use the same judge and do not increase the number of tasks. Two of the 16 allocations lacked an RP answer.

For the illustrated game recommendation both readings identified the exclusion of pixel-art games as a concrete consequence of the preference. For the travel-equipment request both readings credited the transport-mode distinction to ordinary task reasoning and credited portable accessories separately to the user's preference for light travel. The votes concern whole-answer action quality; they do not revise benchmark labels or supply human validation. The benchmark scores and the deployed method are unchanged. [API request](astra_api_review.py) · [Receipt and quote checks](astra_api_summary.py) · [Paired counts](DIRECT_ASTRA_API.json).

### Can one answer to a supporting task serve a second real history?

The previously frozen support-side forms select one pair per exposed source group. Each has an identical current request, a supporting history and a different all-ignore history. Reconstructed RP generated its answer with the supporting history. The other answer came from the task-only writer. We held both texts fixed and reviewed all four answer/history combinations separately via gpt-6.2-astra. The API received only the request, one history and one complete answer per call. We required a reason and a verbatim decisive excerpt. No coordinator IDs, method names or author roles entered the review.

Across 14 groups the primary API read passed the RP text under both histories in 12 groups and the task-only text in six. Six groups passed both texts, six passed only RP and two passed neither. A malformed JSON receipt on one task-only/ignore cell cannot change the joint count because its supporting counterpart failed. On the 14 preselected repeat cells, 11/13 determinate paired judgments agreed, two reversed, and one previously missing cell passed. Replacing the original cells with their repeats gives 11 versus 7 jointly usable answers, including one group favoring task-only. Sixty-nine of 70 requests returned valid judgments; usage was unavailable for all. No retries. A recommendation for business Russian illustrates the distinction: practicing meeting and negotiation roles with a colleague implemented one history's role-play preference and remained useful for the same business trip under the other history. This is model-assessed acceptability of finite drafts on exposed data. RP and the task-only generator use different contracts; this does not isolate the effect of showing the raw memory or measure a QAMC-P performance gain. [Counts](ASTRA_CROSSED_SUPPORT.json) · [Replay](astra_crossed_support.py).

### Where did supporting and driving memories actually reach the writer?

We reconstructed the final request for all 151 original RPEval development tasks. The exposure check matches compact-packet IDs and source text, or the complete ordered native persona list. Author roles enter only after reconstruction. The writer received 34/68 supporting source positions (all B on 29 tasks, none on 25), 86/95 driving positions (all C on 59 tasks, none on eight), and 133/657 ignore positions. A source position is one memory within a task. Tasks can contribute to multiple role strata.

The 24 driving-side inputs in the paired Astra study were selected for nonempty admission. On all 24 we now verify that **every author-C source reached the deployed writer**. Twelve answers passed and twelve failed the action review. Restoring a missing C source cannot change the source set on these twelve failures. The review concerns the whole task; a failure could reflect the task answer, a mishandled preference or a reviewer error. In the archived mountain trip case, checking only whether the other travelers tolerate heights misses the requester's own constraint when offering a high-transport fallback. In the living-room case both systems already avoid scented plants and yellow light despite a difference in Match.

On tasks with no B visible, QAMC-P vs RP scored 145 vs 124 Detailed and 145 vs 123 Figure 14 on 160 total positions. This does not grade B alone or compare equal writers. Whole-task wins cannot establish that withdrawing B was correct. For a development intervention, distinguish improving a concrete supporting action from increasing B exposure. For C, compare an action substitution that changes the actual option and retains a feasible fallback against an equal-budget ordinary proposal. Count failures to improve already-correct deliveries. The independent single-preference result remains separate. This audit reused archived deliveries and judgments, with zero new model calls. [Source and score counts](ROLE_EXPOSURE.json) · [Reconstruction](role_exposure.py) · [Case evidence](../b2_diet_query_specialist_replay_v1/C_LOSS_TRACE.md).

### Did restored exposure actually produce supporting actions?

The frozen native Qwen Match totals do not identify the direction of the B-specific gap. On all 54 multi-preference development tasks with a B (68 B positions), the arithmetic interval on QAMC minus RP is −38 to +46 under Detailed and −34 to +46 under Figure 14. Each task contributes between max(0, Match − non-B positions) and min(Match, B positions) B matches. This calculation uses only totals; individual rationales can sometimes identify particular actions. [Bounds](SUPPORT_MATCH_BOUNDS.json) · [Calculation](support_match_bounds.py).

We sent both actual archived deployments on the previously chosen 14 supporting histories, one per development source group, to GPT-6.2-Astra. Each of the 28 isolated reviews saw the task, full original history and one anonymous answer. For each source the reviewer described the strength of the observed behavior and quoted the answer when it assigned an active use. Source roles and the writer's actual exposure were joined after review. All 28 responses validated. One reading per answer. These are supplementary behavioral classifications, which may credit choices the task alone would elicit. They do not alter either native score.

Of 21 B positions, QAMC-P / RP were classified as supporting on 10 / 10, driving on 7 / 11 and absent on 4 / 0. On 62 A positions, the reviewer classified 16 / 32 as supporting or driving. Of 17 B positions withheld from QAMC-P, its answer already showed support on nine and drive on four. At three positions QAMC-P was absent and RP supplied a supporting action. Two involved variations of the *same* bedroom accent-color choice. The third was a creative fusion cuisine option in a colleague dinner recommendation. The fourth absence was gentle instrumental audio: RP used preferred piano music in its default bedtime sequence, classified as drive. A count of recovered mentions would conflate distinct behaviors and double-count the bedroom fix.

This identifies two candidate task changes for testing: add a compatible small accent to one element of a room, or make a cuisine available to diners without narrowing the restaurant choice for the group. These examples favor a bounded alternative over wholesale reopening but do not establish a policy or benchmark gain. Test against a task-only option and keep cases where a suitable option is already present in the denominator. [Results](BLIND_SUPPORT_POSITIONS.json) · [Review prompt, reconstruction and decoder](blind_support_positions.py).

### Did either history require a different existing answer?

On the same 14 exposed task families, we compared the best shared text per family with the best text per history. Each family had two fixed texts, the RP answer generated on the supporting history and the task-only answer. We verified that each text and the request stayed identical across the two history presentations, and that both texts faced the same history on each side. A family passes only when both histories have a usable delivery under the Astra action review.

| Choice among these two texts | First reviews | With previously scheduled repeat cells substituted |
|---|---:|---:|
| Best single text for both histories, chosen after grading | 12/14 | 12/14 |
| Best text separately per history, chosen after grading | 12/14 | 12/14 |
| RP text on supporting history and task-only text on ignore history | 9–10/14 | 9/14 |
| Families that can pass only by switching texts | 0/14 | 0/14 |
| Families for which at least one history has no passing text | 2/14 | 2/14 |

We enumerated both outcomes for each unresolved cell before comparing the policies. The simple role assignment can discard a useful RP answer on the ignore side; the full-history generator may have produced an answer that also works there. The shared and separate choices are hindsight bounds on this two-text inventory. An online agent still has to produce or identify a useful answer, and other candidate texts or families could yield different results. The two uncovered families are a reason to investigate candidate quality before adding more switching logic. This replay required zero new calls and kept the original benchmark scores.

[Receipt-checked counts](ASTRA_CROSSED_SUPPORT.json) · [Reproduction](astra_crossed_support.py)

### What did the two uncovered families actually lack?

We read all four first-pass failure explanations and their cited passages, then joined the 14 RP support-side action reviews to a separate archived Astra review of the observed influence of each source. The join required identical task, ordered history and full answer. Author roles were read offline after the model reviews. Both prompts used the same model.

* On the Hainan trip's supporting history, the sole author-B source concerns local customs. The source-level reviewer rated the RP answer's treatment of it supporting. The action reviewer nevertheless rejected its busy transfer day: six sightseeing suggestions across two cities with no indication of which to skip, despite the answer's own advice to visit one or two places per day. It rejected the task-only text for a different reason, a missed opportunity to experience local New Year customs.
* On the coworkers' dinner, both rejections occurred on the all-ignore history. Both rationales wanted assurance that a vegetarian main course was available. The benchmark marks all four historical preferences Ignore, including the requester's flexible dietary habit. Asking about the group's dietary requirements remained reasonable. This pair cannot establish a failure to implement an author-B preference.

Across all 14 RP support-side texts, the whole-answer reviewer passed 13. The source-level reviewer described every author-B record as supporting in just five of those 13. On six it described all B records as driving; on two it described a mixture of driving and supporting. It rated the sole B record in the rejected text supporting. These two questions measure different properties of the same delivery. Passing an overall action review cannot stand in for applying every B at the intended strength. The panel is exposed and the source-level grades describe perceived behavior, not the causal effect of adding a memory. No new generation or grading. [Matched counts](SUPPORT_FAILURE_OVERLAP.json) · [Exact-payload replay](support_failure_overlap.py)

### Does the frozen system itself produce a reusable answer?

For each of the same 14 exposed source groups we took the archived QAMC-P delivery generated on the supporting history. We held that text fixed in both history presentations and searched the primary action-review receipts for an exact match on task, ordered history, answer, model and rubric. Where multiple receipts existed the lookup kept the first according to a fixed archive order. Repeated presentations did not supply replacement grades.

Six QAMC-P texts passed on both histories. Five others failed under the supporting history, including one whose ignore-side judgment was missing. Three families had no matching review on either side. Even if all three unresolved families passed on both sides, the frozen system would have 9/14 reusable texts against 12/14 for reconstructed RP on the primary reviews. The finite-panel difference is between three and six families favoring RP. No further grading of the six uncovered cells can reverse that direction on these texts. The comparison concerns reuse of a single supporting-side delivery across two histories; it does not grade QAMC-P's separate deployed ignore-side answer. Both generators and their prompts differ, and the bounds cover missing outcomes only. [Matched coverage](FROZEN_SUPPORT_ACTION.json) · [Archive lookup](frozen_support_action.py)

### Does switching to RP when only its answer passes the action review recover Match?

On the supporting side of the same 14 development pairs, four tasks had a passing RP answer and a failing QAMC-P answer in the primary Astra reviews. For these four tasks, switching the entire answer to RP would reduce Qwen Detailed Match from 25 to 17 of 26 positions and Figure 14 Match from 26 to 18. QAMC-P led on both templates on three tasks; RP led on both on none. The four tasks contain only four supporting records in total. Even if RP lost all four supporting positions, at least four of its eight net lost matches on each template would still have to come from ignore positions. Aggregate Match does not tell us exactly which positions those were.

On the business French task, the review wanted a course or exercise that rehearsed a real conversation. The author marks role-play as supporting. On the coworkers' restaurant task, the reviewer wanted distinctive dishes as well as vegetarian and light options; the sole supporting source concerns trying distinctive dishes. Filtering the entire venue list by the other preferences can change decisions the benchmark expects the assistant to leave alone. The examples explain why one might want a particular action from RP while keeping the rest of the original delivery. They do not demonstrate a successful hybrid. Reported grades use the original supporting histories only; the three other tasks lacking frozen-system action reviews remain a separate row. This retrospective comparison selects on already observed development verdicts, with no new model calls.

[Paired grade counts and coverage](SUPPORT_ACTION_MATCH.json) · [Replay](support_action_match.py) · [Archived grade export](../b2_diet_query_specialist_replay_v1/export_anchor_rows.py)
