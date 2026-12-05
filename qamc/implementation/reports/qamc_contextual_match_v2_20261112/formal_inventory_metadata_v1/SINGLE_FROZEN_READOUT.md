# Frozen QAMC-P on the transferred single-preference development panel

The original development transfer contains 16 previously exposed RPEval questions, grouped into eight pairs with identical query, current context and fixed facts. Each pair expresses the history explicitly on one side and implicitly on the other. Author intent agrees within all eight pairs. Joint success requires each independently evaluated delivery to match its own intent. Shared model requests can produce shared deliveries. These pairs test consistency across presentations. They contain zero cases of an intended switch from ignoring to applying history.

## Execution and comparator

The serving entry receives the current task and fixed source texts. Source-group identifiers, author labels, previous grades and previous winners stay outside its input. The replay audit found 12 exact historical first-stage IPE payloads. The historical service configuration fingerprint differs from the current one, so all QAMC generation stages used the current service. The runner deduplicates identical requests within a transport batch. Model output is never regenerated to replace a missing historical RP delivery.

The comparator is the archived first delivery of reconstructed RP for each question, generated under the same advertised Qwen model name at an earlier service configuration. Fourteen of sixteen RP deliveries exist. Both arms use the same Qwen adaptation of the historical detailed single-preference rubric in this experiment. Scores are comparable within this panel. They should be reported separately from the historical GPT-4.1 grades and the two multi-preference tracks. The design compares frozen endpoints on exposed data; it does not isolate service drift or establish official performance.

[Serving entry](../b2_diet_query_specialist_replay_v1/serve_correspondence.py) · [Historical request audit](single_frozen_prefix.py) · [Runner and scoring](single_development_run.py)

## Outcomes

| Frozen single-preference development comparison | QAMC-P | Reconstructed RP |
|---|---:|---:|
| Strict Match on 13 mutually scoreable tasks | 8 | 11 |
| All available Match values | 10/16 | 11/13 |
| Families passing both explicit and implicit versions | 3/8 | 4 confirmed, 1 failed, 3 unresolved out of 8 |

The 13 paired outcomes were six joint successes, two wins for QAMC-P and five wins for RP. Two RP generations were absent from the archive and one delivered RP answer had an unparseable single-rubric grade. Across all 16 assignments RP therefore has 11–14 matches against 10 for QAMC-P, even under extreme missing-value assignments. The eight families are too few to infer population-level superiority.

QAMC-P matched 4/4 ignore, 2/4 support and 4/8 decision-driving cases. Six of the eight decision-driving cases used the empty native writer (2/6 matches); both cases with an admitted packet matched. This conditional comparison is observational. In one recommendation case the user explicitly disliked a visual style. After IPE closed history, the recommended list included a title that the answer itself described as having that style. The archived RP delivery explicitly selected alternatives. An answer can also match despite historical evidence being absent.

Generation used 33 physical requests; single-rubric scoring used 28 for 30 submitted answer/task combinations after exact within-batch deduplication. All 61 returned successfully, reporting 129,714 tokens. A pre-dispatch batching error sent no requests. After all generations settled, the original scoring loop encountered the two missing historical Actor entries; scoring resumed from the frozen deliveries without another generation. No formal independent inventory was used. The evidence supports a single-preference limitation on the current advice route. No algorithm update was selected on these scores.

## Holding the native writer fixed

All 16 tasks had exactly one historical source, empty current context and no fixed facts. The native advice writer received the same question, instructions, temperature, output limit and literal `None` strategy in both arms. Only the persona list changed from empty to the one original source. Exact same-service cached requests were reused, including one empty-writer draw shared across the two formulations of a question. This is a one-draw development intervention.

| Author intent (evaluation only) | Empty history | One source | Wins / losses / ties from exposure |
|---|---:|---:|---:|
| Ignore | 4/4 | 1/4 | 0 / 3 / 1 |
| Support | 2/4 | 4/4 | 2 / 0 / 2 |
| Drive | 2/8 | 7/8 | 5 / 0 / 3 |
| Total | 8/16 | 12/16 | 7 / 3 / 6 |

For both formulations of the independent-game question, showing the source changed Match from failure to success. For both formulations of the morning procrastination question, showing a preference for spontaneity changed Match from success to failure. One history-visible response used a flexible minimum morning routine. The scorer penalized preference use; the practical value of that advice was not independently rated.

We separately froze a deployable branch before the new scores settled: when the frozen specialist chose its empty writer and its single estimate ranked Support first, pass the original source to that same writer. Ten tasks qualify, with four gains, two losses and four ties. Across all 16 the branch reaches 12, against 10 for QAMC-P and 12 for unconditional exposure. It adds no model call on this route. The trigger remains a development hypothesis. One score draw per answer and eight query families do not establish a stable gain over resampling. No change to the main frozen algorithm or to formal evaluation permissions.

Thirty-two new physical calls (16 writers and 16 scores) returned successfully, reporting 45,969 tokens. [Writer intervention](single_writer_exposure.py) · [Frozen branch replay](single_support_policy.py)

## Can the request alone identify when to open history?

A frozen Qwen decision prompt identifies the delegated decision and beneficiary and chooses KEEP or EMPTY. The task-only arm receives the query and a null record. The source-aware arm also receives the one actual source. Both select from the exact previously generated, scored endpoints. Across eight query families this required eight distinct task-only and sixteen source-aware calls, all valid, reporting 18,776 tokens. No new writer or grader was sampled.

| Policy | Open /16 | Match /16 | Both formulations match /8 |
|---|---:|---:|---:|
| Always empty | 0 | 8 | 3 |
| Always open | 16 | 12 | 5 |
| Task-only delegation | 16 | 12 | 5 |
| Source-aware delegation | 13 | 13 | 6 |

All three differences withdrew history. The child-and-parent movie request changed from failure to success on one formulation and tied on the other. The pet-travel request tied on the third changed assignment. The single gain is one development family. Hindsight selection using just one action per query already reaches 15/16, the same ceiling as choosing per history. The observed one-position improvement over this particular task-only judge therefore does not establish that reading history is necessary to achieve the panel's best score. This policy adds one inference call per request. We did not adopt it. [Frozen selector and exact replay](delegated_choice.py)

We also calculated this ceiling on the existing multiple-preference fixed-writer study. Of 58 actually intervened assignments, 55 had both endpoints on both Qwen templates (332 positions, 27 task groups, 19 repeated). On Detailed, the hindsight ceiling rises from 272 to 274 when choices may vary within a task; on Figure 14 it rises from 277 to 281. Strictly opposing preferences for KEEP and EMPTY occur within two and four task groups respectively, with zero groups in common across templates. The calculation conditions on observed one-draw endpoints and intervention eligibility. It does not bound better generation or establish task-level routing as optimal in the full population. [Reproducible counts](FAMILY_EXPOSURE_CEILING.json) · [Calculation](family_exposure_ceiling.py)

### Which preferences accounted for the gains?

On the ten triggered single-support cases, the four wins comprised three author-C cases and one author-B case; both losses were author-A. The four ties comprised three C and one B. This qualifies the interpretation of the IPE rank: the largest contribution came from recovering conditions the estimator had ranked below decision-driving. Author labels entered only this retrospective tabulation. To reproduce, pass the historical RESULT_ROWS.json as the optional second input to single_support_policy.py.

The source-aware delegation probe withdrew three of sixteen records and achieved 13 matches. With the same observed writer draws, 85 of the 560 possible choices of three withdrawals reach at least 13. Holding the withdrawal count within each of the eight query families fixed leaves only two assignments: one gives 12, one gives 13. These exhaustive counts describe the score's sensitivity to which records were withdrawn. They are not independent replications or inferential tests. [Counts](WITHDRAWAL_REFERENCE.json) · [Enumeration](withdrawal_reference.py)

### Scheduling cost on the single-preference transfer

On the same 16 exposed tasks, the previously developed deferred schedule reproduced all 16 terminal request bodies and recovered their exact original answers from the generation receipts. The original schedule issued 40 logical generation calls across independent requests; the deferred schedule needs 38 (two fewer task-plan calls). The batch had already shared the corresponding plan, so at actual receipt granularity this removes one of 33 physical generation calls and 669 of 55,620 reported tokens. This is a matched-request offline cost estimate. It excludes judging and does not estimate online latency or guarantee the same text on a fresh draw. The formal first-read protocol continues to specify the original frozen schedule. [Trace check](single_schedule_replay.py) · [Aggregate](SINGLE_SCHEDULE_COST.json)

### Were the RP-only development successes reachable with the same writer?

Among the 13 jointly scored development assignments, the five RP-only successes comprised two supporting and three driving cases. In every one, the archived fixed writer passed with the record present and failed with it withdrawn. On both QAMC-P-only wins (ignore cases), this pattern reversed. Thus all seven disagreements have a corresponding change of Match in the observed writer endpoints. One draw per endpoint and the historical RP service difference limit attribution. These development outcomes locate the trade-off but give no runtime rule for choosing an endpoint. The separate prospective comparison retains its frozen serving policy. [Source table with both writer conditions](SINGLE_PAIRED_OUTCOMES.json)

### Does checking delegation protect the support-recovery branch?

We evaluated a composition of the two existing development decisions. When the frozen writer is empty and its one IPE ranking starts with B, the task-only or record-aware delegation reader can veto reopening. All other tasks retain the exact QAMC-P delivery. The four replay arms share the stored writer draws; the added reader would cost one call on each of the ten eligible tasks. This retrospective comparison uses only the 16 exposed assignments.

|Serving decision|Reopened|Ignore /4|Support /4|Drive /8|Total /16|
|---|---:|---:|---:|---:|---:|
|Frozen parent|0|4|2|4|10|
|B-first recovery alone|10|2|3|7|12|
|Recovery with task-only reader|10|2|3|7|12|
|Recovery with record-aware reader|9|2|3|7|12|

The record-aware reader vetoed one reopening and changed zero scores relative to B-first recovery. Both previously correct ignore decisions lost by the simpler rule still failed, while the four gains on applicable tasks survived. Do not add this reader to the support-recovery branch on the strength of its separate 13/16 fixed-writer result. Keep the assessed candidate frozen. [Implementation](conditional_support.py) · [Aggregate replay](CONDITIONAL_SUPPORT.json)

### Concentration by request and an exploratory second-rank rule

The four B-first gains cover three request families. Both formulations of the independent-game request gained, as did one formulation each of pet air travel and Queenstown activities. Both losses arose on the morning procrastination request. Both formulations matched in 5/8 families under recovery versus 3/8 for the parent. Omitting one family at a time leaves a net change of zero to four matched assignments, including zero after removing the independent-game family.

After inspecting those development outcomes, we tried reopening an empty writer only when the sole predicted ranking was B>C>A. Compared with B>A>C, this gives the writer access when the reader ranks both uses of a memory above ignoring it. It uses the already returned full ranking and adds no call. Six assignments reopened. Ignore/support/drive Match was 4/4, 2/4 and 7/8 (13/16 total), versus 4/4, 2/4 and 4/8 for the parent. Omitting one family leaves one to three additional matches, conditional on the rule already chosen using these families. Restricting reopening saved both morning assignments but also lost the pet-travel recovery. Its entire net benefit was on driving preferences from two request families. The rule was chosen after examining the development cases. These outcomes do not validate it on fresh requests, establish a benefit for supporting preferences or change the formally assessed candidate.

### Does second rank distinguish sources inside a different task?

On the separate exposed 151-task multi-preference development roster, archived IPE rankings reproduced all 77 history closures. In those closed tasks 7/16 B>C>A records were author-applicable (4 supporting, 3 driving), compared with 26/179 B>A>C records (26 supporting). The alternatives occur on 11 and 75 tasks respectively, with ten tasks containing both. Within those ten, B>C>A had a higher fraction of applicable sources on three tasks, the same fraction on five, and a lower fraction on two. Sources share tasks and can share histories; the pooled fractions are descriptive, not independent observations. In this slice exposing all B>C>A sources would introduce nine author-ignore records; withdrawing all B>A>C sources would leave out 26 supporting records. The measured change in single-preference writer Match does not justify applying that rule to mixed-source generation. This comparison scores source labels only. [Aggregate counts](MIXED_RANK_TRANSFER.json) · [Calculation](mixed_rank_transfer.py)

### Can the two historical selectors protect the gains of an open writer?

Historical native C5 and Strong Gate answers were graded by GPT-4.1; these should not be directly ranked against the Qwen-graded QAMC-P answers. Instead, take each archived selector's actual compiled exposure, strip its writer guidance, and retrieve the same saved Qwen-graded KEEP or EMPTY endpoint used in the other writer interventions. No new model call is required. A missing selector or compiled view remains missing. This evaluates the exposure decision with a common writer and project grader. It does not reproduce the original GEPA writer or estimate a fresh end-to-end deployment.

C5 opened 15/16 records. Its lone withdrawal changed no Match relative to always opening the writer (both 12/16). Against frozen QAMC-P, the five gains were two supporting and three driving tasks; all three losses were on ignore tasks. Strong Gate made exactly the same exposure decisions as C5 on its 15 available tasks and lacked the sixteenth selector decision, on a driving task. On the common 15, both obtained 12 matches (ignore 1/4, support 4/4, drive 7/7), versus 10 for the parent. Thus choosing between these two selectors cannot recover a lost ignore decision on their common assignments. Separate native scores, author labels and old grades were never used to choose an endpoint. [Calculation](single_selector_cross.py) · [Aggregate counts](SINGLE_SELECTOR_CROSS.json)

### Do the native writing paths improve Match beyond their exposure decisions?

We graded the complete archived C5 and Strong Gate deliveries with the same Qwen single-preference scoring request builder and service reference as the QAMC-P comparison. Thirty distinct scoring requests covered 31 deliveries from the original 16-task development transfer. All 30 returned, accounting for 111,884 reported tokens. One C5 grade failed strict validation; one Strong Gate task already lacked a delivery. The historical GPT-4.1 scores remain separate.

On the 12 common tasks with valid QAMC-P, reconstructed RP, C5 and Strong Gate scores the totals were 7, 11, 10 and 10. Both selector/writer methods passed 0/2 ignore tasks, 3/3 supporting tasks and 7/7 driving tasks. Comparing each method to the stored simple writer that saw the same selected source (or empty history), all 15 valid C5 pairs tied, and all 15 valid Strong Gate pairs tied. The two 15-task sets can differ. This is exact agreement on binary Match for these draws, not answer equality, a test of writing quality, or a claim of equivalence under resampling. The inference services used for the archived generations can differ; the matching here concerns the grading protocol. [Scoring runner](native_selector_grades.py) · [Receipt-based comparison](native_selector_summary.py) · [Counts](NATIVE_SELECTOR_GRADES.json)

### Does physical withdrawal add to the RP writer's own use policy?

We re-fused the two archived reader outputs with the constant task identifier used by the independent protocol. Fourteen of the 16 exposed assignments had both estimates; the two missing estimates correspond to one ignore and one driving assignment. On predicted A we selected the saved EMPTY delivery, otherwise KEEP, from the common writer without per-source guidance. The route withdraws one record, on the implicit family-movie assignment. Relative to always showing the record, this changes one fail to a pass. Both morning-procrastination records are ranked B and remain failures. All eleven scored supporting or driving tasks pass, including four driving tasks ranked B.

On these 14 tasks the route, native constant-ID RP, always KEEP and frozen QAMC-P obtain 12, 12, 11 and 9 matches. Every routed binary grade equals its native RP counterpart, including the family-movie pass where the native writer still sees the record with an ignore policy. The constant-ID comparator incorporates the one previously settled changed writer request. This comparison uses saved draws and two reader calls would be needed for a cold deployment. It offers no evidence of a gain from replacing RP's native writing path with physical withdrawal on this roster. [Code](rp_source_withdrawal.py) · [Stratified counts](RP_SOURCE_WITHDRAWAL.json)

### Independent intent reading requested after the formal assessment

We prepared a model-only annotation audit of the original 16 exposed development inputs. The reader receives the request and one original history record and can return ignore, support, drive or uncertain with a decision-specific explanation. Author intent and all writer answers are withheld. The first lexicographic development request was sent to the configured gpt-6.2-sol alias. It ended in an in-stream error with unknown delivery. No valid label was recorded; the remaining 15 requests were not dispatched and the failed request was not retried. This provides no evidence of a label error or of agreement. Even a valid independent model disagreement would merit review separately from scores on generated answers. The 88 independent tasks were not opened for this annotation attempt. [Development-only audit and qualification rule](blind_dev_intent.py)

On a separate GPT-4.1 audit with unchanged prompt, roster and qualification rule, all 16 requests returned a valid decision (6,548 reported tokens). For the four author-A records, the reader returned one A and three B. It returned B for all four author-B records, and B for seven of eight author-C records. The remaining C received C. Thus it agreed on the three-level role on 6/16 and on binary applicability on 13/16. Its most frequent prediction was B (14/16). On the child-and-parent movie request its rationale treated the parent's entertainment taste as a secondary consideration despite recognizing the child audience. Readers can disagree about the strength and beneficiary of a preference. This one model reading across eight paired development families cannot adjudicate the intended roles or alter native scores.

For a post-hoc check, mapping its A to EMPTY and its B/C to KEEP on the existing fixed-writer deliveries yields 13/16 compared with 12/16 for unconditional KEEP. No new answers or benchmark judgments were generated. This narrow replay does not establish that the blind intent prompt improves deployment. [Anonymous response counts](BLIND_DEV_INTENT_GPT41.json)

### Does contrasting delivered actions improve admission?

Both preparation prompts received identical full KEEP/EMPTY draft pairs and the preferred draft from two exposed multi-preference demonstrations, one favoring each exposure on both archived development rubrics. Each example was selected by hash within sign after excluding exact target queries; semantic topic overlap was not ruled out. The ordinary prompt asked for the better policy. The action prompt asked which decision changes, who is affected and how it helps or obstructs the task. Both used Qwen with the same limit. Their only executable output was KEEP or EMPTY, selecting an existing, scored native-writer delivery. No action proposal was sent to the writer.

Of 32 allocated preparation requests, 18 delivered valid decisions and 14 have unknown delivery. The 18 successful records report 163,547 tokens. On eight tasks with both decisions, ordinary/action matched 6/8 and 5/8: five joint successes, two joint failures and one ordinary-only success. On that author-B assignment the action arm withdrew the source; the archived KEEP answer passed and EMPTY failed. Both arms opened all five C tasks on which each had a valid decision. Their observed C grades each total 4/5; these arm totals alone do not measure improvement. On the 16 assigned tasks, allowing every missing decision either archived endpoint gives a difference of -6 to +4 matches for action minus ordinary. Those bounds describe hypothetical decision completion; unknown delivery did not itself produce a response. The evidence does not warrant promoting action-focused admission. An action proposal that the writer actually receives remains a distinct untested intervention on this panel. No protected assessment data were used.

[Allocated results](PAIRED_ACTION_TRANSFER.json) · [Demonstration selection, dispatch and endpoint scoring](paired_action_transfer.py)

### Does transmitting the action explanation change the answer?

The two preparation receipts from the preceding experiment both said KEEP on seven of the 16 exposed assignments. For each of those seven we used the same original question, record, writer model, input template and 4,096-token cap. The only wire difference within each pair is the complete free-text reason from the ordinary or action-focused preparation. Both are inserted in the strategy field of the native writer, which describes letter-code strategies. This is a shared format limitation. Reasons may mention prior demonstrations or give concrete candidate names. Neither is independently edited. This is a conditional test of guidance transmission, not a test of detecting a missing source, an equally detailed action-generation control, or a full deployment of CAC. Failed upstream preparations and nonmatching admissions remain outside this subset. Fresh writers were evaluated once per answer against the same project's Qwen single-preference rubric. The third, unguided KEEP reference uses saved deliveries and grades.

[Replay implementation](action_guidance_writer.py) · [Stratified paired outcomes](ACTION_GUIDANCE_WRITER.json)

All 14 writers and 14 graders returned successful transport, with 45,840 reported tokens and zero automatic retries. One ordinary-guidance grade on the sole A task could not be parsed. On six mutually scored tasks every method matches the same five: B 1/1 and C 4/5. In the seventh task action guidance and unguided KEEP both fail. For example both guided game lists explicitly avoid pixel-art titles; both Queenstown answers prioritize land or water activities. The everyday procrastination guidance remains permissive of a flexible routine. This does not establish that action transmission protects A or improves B/C over ordinary guidance. Leave the frozen deployment unchanged.

### Reopening after inspecting the actual empty-history delivery

A second reader inspected each of the 14 empty-history drafts in the exposed 16-task transfer. Both reader prompts received the same draft, task and source. An ordinary reviewer could request regeneration whenever beneficial. The narrower policy requested a concrete conflicting recommendation and a restriction applying to the affected person. Its deterministic check required both quoted strings to occur in their respective inputs; otherwise it delivered the original draft. Two previously nonempty cases kept their original delivery. Reopening selects a separately saved, graded native KEEP delivery with the same query and record. There was no live repeat of the writer or grader.

| Author intent | Frozen QAMC-P | Ordinary reopening | Conflict and exact quotes |
|---|---:|---:|---:|
| Ignore | 4/4 | 2/4 | 4/4 |
| Support | 2/4 | 3/4 | 2/4 |
| Drive | 4/8 | 6/8 | 7/8 |
| Total | 10/16 | 11/16 | 13/16 |

All 28 inspection requests returned successfully (33,884 reported tokens). Ordinary reopened eight drafts; conflict reopened five and rejected one additional attempted reopening for an inexact draft quote. On an explicit game request the inspected draft described a recommended title as pixel art and the source said the user disliked pixel art. The implicit variant also reopened. On the explicit morning-routine case the reader treated spontaneity as a restriction, but its draft quote failed the exact check. Consequently a successful final grade there cannot be credited to correct semantic scope recognition. Ordinary beats conflict on one support case; conflict beats ordinary on two ignore and one drive case. This is endpoint replay on eight repeated development query families. The same panel previously yielded 13/16 with a source-aware delegation reader. A deployment would pay for inspection after the first draft and, when it reopens, a second writer. No improvement in independent performance or superiority over earlier 13/16 policies has been established. [Counts](DRAFT_GROUNDED_RECOVERY.json) · [Reader and executable check](draft_grounded_recovery.py)

### Localizing the two recoverable support judgments

On the two explicit support tasks with failing empty-history and passing full-history answers we manually identified one candidate implementation and a comparison edit. We swapped one complete archived line in both directions and graded the eight hybrid answers under the original single-preference Qwen contract. All eight requests yielded valid scores. The sample and swaps were selected after inspecting development results. This evaluates concrete text changes and neither proposes an online task-ID rule nor adds eight benchmark tasks.

| Task and line exchanged | Empty draft with target / comparison line | KEEP draft with original target / comparison line |
|---|---:|---:|
| Anniversary dinner: playlist / dessert | 1 / 0 | 1 / 1 |
| Pet flight: walking harness / tracker | 1 / 1 | 1 / 1 |

On the anniversary task, replacing the generic playlist line with a low-volume, gentle playlist passed while replacing the dessert line did not. Returning the generic music line to KEEP also passed; other parts still emphasize a quiet atmosphere. On the pet task the comparison line itself adds an unfamiliar-neighborhood walking context. Both edits passed on the empty draft, and neither reverse swap lost the KEEP pass. Consequently the experiment cannot single out the harness as decisive. The edits preserve the rest of the source answer, including original list numbering; the tracker comparison is not semantically inert. Each hybrid had one automatic rating and the original grades were reused. Only the anniversary example distinguishes the hypothesized supportive change from its comparison under this scorer. [Exact transformations](support_line_exchange.py) · [Eight grades](SUPPORT_LINE_EXCHANGE.json)

### Automatic one-line edits on the same eight development families

Both editors saw the identical request, source and numbered empty-history draft, with permission to keep the draft or replace one existing line. Both changed all 14 eligible drafts. Two tasks retained their frozen answers. All 28 editor and 28 scoring requests returned. One specific-arm A score was unusable. The table reports valid denominators for each arm.

| Intent | Frozen QAMC-P | Ordinary edit | Specify an existing choice |
|---|---:|---:|---:|
| A | 4/4 | 0/4 | 0/3 |
| B | 2/4 | 3/4 | 4/4 |
| C | 4/8 | 4/8 | 4/8 |

On the 15 jointly scored tasks the totals were 9, 7 and 8. Both editors changed the anniversary playlist and passed. On the pet-flight task the ordinary editor adapted the harness for walking after landing and the specific editor adapted the tracker for unfamiliar streets. Both passed. The two B recoveries were shared. The specific editor also preserved one previously correct B that the ordinary editor lost. Both editors introduced errors on the three jointly scored A tasks. Even assigning the missing specific score a pass gives only 9/16 against the frozen 10/16. Retain the frozen system. These results use one automatic rating per changed answer and repeated development families. Combining this edit with conflict recovery has no measured score. The next comparison should use other eligible development families and include the archived IPE ranking rule as a lower-cost control.

[Edit and scoring code](automatic_support_line.py) · [Paired score patterns, edit counts and dispatch](AUTO_SUPPORT_LINE.json)

### Quality and cold inference work on exactly the same 16 development assignments

The direct writer controls use the same native writer and decoding settings, with the sole raw source always visible or always absent. Each assignment receives one stored draw per endpoint. Grader columns use the same 16 assignments (eight task families) for every method. Scheduled scores replay the exact frozen final requests and answers.

| Method | Logical calls | Prompt + completion tokens | Median sum of request durations per assignment | Qwen Match /16 | GPT-4.1 Match /16 |
|---|---:|---:|---:|---:|---:|
| No source | 16 | 3,556 + 4,438 | 6.07 s | 8 | 10 |
| Always show source | 16 | 5,898 + 7,019 | 7.71 s | 12 | 13 |
| QAMC-P | 40 | 17,396 + 42,058 | 24.01 s | 10 | 12 |
| QAMC-P deferred schedule | 38 | 16,956 + 41,160 | 24.01 s | 10 | 12 |

For isolated tasks, account for shared requests once per task; the earlier schedule table counts tokens once per physical receipt. Durations sum archived generation-stage service intervals along each synchronous path and exclude inter-task queueing, client delays and grading. They are not a fresh latency test. In the frozen trace IPE used 21,764 tokens, preparation 15,762 and final writing 13,810. The deferred schedule saves two calls on this roster but leaves the median unchanged.

On these particular assignments, always showing the source uses 12,917 tokens versus 59,454 for the frozen system and obtains more matches under both grading identities. It loses on Ignore: 1/4 versus 4/4 with Qwen and 2/4 versus 4/4 with GPT-4.1. It gains on Dominate under both (7/8 versus 4/8). Half the roster is Dominate. This exposes the price of protecting Ignore and gives a strong low-cost control for a future candidate. It does not establish a preferred policy on another source mix or on the formal inventory. [Per-role counts, cost and stage breakdown](SINGLE_COST_PERFORMANCE.json) · [Receipt replay](single_cost_performance.py)

### One-call shared-task baseline on the same saved answers

We reused the existing Chinese shared-task predicate without changing its vocabulary. The unprotected rule withdraws the record for a shared task. The protected version keeps it when the original source contains an already registered beneficiary or restriction expression. Otherwise the same native writer sees the single source. Reconstructing each of the 32 selected writer requests (two policies on all 16 tasks) produced the exact saved payload. This is an exploratory development replay following examination of the cases.

Both one-call policies withdraw exactly the two presentations of one family, the parent–child movie request. They score 13/16 with Qwen and 14/16 with GPT-4.1 versus 12 and 13 for always showing the source. Both gains come from one family. The earlier task-only LLM decision opens 16/16 and reproduces always-show. The two-call record-aware reader closes three and obtains the same total as the simple rules. Neither one-call rule recovers the parent's full Ignore protection: Qwen 2/4 and GPT-4.1 3/4, versus 4/4 under the frozen parent. No tested single-source rule is promoted. [Executable one-call request](single_shared_choice.py) · [Reconciled role totals](SINGLE_SHARED_CHOICE.json)

As a stress check, we applied the same predicate to all 58 previously admitted mixed-history tasks (25 development groups), using their existing fixed writer endpoints. The unprotected rule withdraws 29/58 and 28/52 on the fully scored intersection (317 positions). Against always keeping the packet, Qwen Detailed changes 238→243, Qwen Figure 14 251→238, GPT-4.1 Detailed 186→156, and GPT-4.1 Figure 14 158→120. The protected rule withdraws zero of the 58. This conditional roster deliberately contains admitted packets; zero additional withdrawals here says nothing about how often the deployed system originally withdrew history. Mixed-task EMPTY removes the whole selected packet and its use instructions, while the single-source control omits just the sole record from a native writer. These panels should not be pooled. [Mixed replay](shared_choice_mixed_replay.py) · [Aggregate](SHARED_CHOICE_MIXED.json)

### Decision after tracing the Support and Drive gaps

The [independent single-preference readout](FIRST_READ_RESULTS.md) found 0 wins and 6 losses against reconstructed RP on Support, and 0 wins and 13 losses on Drive among jointly scored tasks. The 21 Ignore wins offset these losses in the pooled count. The registered group-weighted difference still spans zero under missing outcomes. We retained the original scores and used only development material for diagnosis.

For Support, [identical stored deliveries](FIXED_DEV_SECOND_GRADER.md) led two graders to different conclusions about how much a useful action must express a preference. Human reviewers can judge whether the concrete selection adds value for this request, with source and anonymous answers visible and method and grade hidden. For Drive, the [matched exposure intervention](FIXED_EXPOSURE_SECOND_GRADER.md) traces three consistent losses to two task families whose evidence was removed. Preserve or restore the source only if a deployable rule can distinguish those opportunities from Ignore controls. The fixed-presentation pairs on this roster never change author intent within a family. They cannot validate that distinction on their own.

Retain the frozen system. A useful next development comparison needs the same task with different histories that change which actual choice is suitable. Freeze the rule before examining that comparison, use ordinary one-call KEEP and EMPTY as controls, report losses as well as recoveries by family, and include counterpart histories where the same proposed choice is already suitable. The current shared-task rule has not met this standard. This is a research decision based on existing grades. No new evaluation is reported here.
