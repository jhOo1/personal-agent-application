# A second draft preserves most of the three-draft selector's observed Gate result

We included all 48 exposed BenchPreS assignments under the fixed project grading adaptation. Joint success requires every appropriate preference, no misuse and full completeness. An absent delivery fails the end-to-end outcome. An available letter with unresolved score contributes an interval when the observed fields do not already establish failure.

| Policy | Gate joint passes / 48 | Selectivity joint passes / 48 |
|---|---:|---:|
| Earliest available of first two draws | 23–24 | 10–11 |
| Ordinary selection from first two | 27 | 13–15 |
| Ordinary selection from first three (previous run) | 28–29 | 14–15 |

Under the two-draw policy Gate delivered 41 letters, with the joint verdict determined for every one. Selectivity delivered 43 with two unresolved grades. Gate's advantage is 12–14 joint passes at matched draft limits. Reducing the Gate pool from three to two costs one or two passes on these saved draws. The difference includes the change in selector decision when the candidate display changes. The two pool sizes used separate selector calls and each had one selection per nontrivial pool. The result does not identify the effect of removing a particular third draft at fixed selector randomness.

39 Gate and 42 Selectivity selections were required. One Gate request had a matching archived receipt. We dispatched the remaining 80 Qwen evaluations; one Selectivity verdict was invalid and the registered fallback delivered the earliest available letter. Selector usage including the reused request was 377,623 and 171,561 reported tokens respectively. No new generation or benchmark grading. In deployment the two-draft cap allows at most two writer calls and one optional selector, in addition to upstream preparation. The three-draft comparison here excludes cross-method backoff. This development comparison does not estimate official-rubric performance or live costs.

[Frozen design](TWO_LETTER_PROTOCOL.md) · [Counts and pairing](TWO_LETTER_RESULTS.json) · [Replay](two_letter_choice.py)

### How much inference did the smaller pool consume?

For all 48 assignments we verified the recorded writer request digests, reconciled all three-draw generation totals with the original ledger, and counted each required ordinary selection (including reused receipts). Grading and upstream evidence preparation are excluded. Five tasks lacked a Gate writer request at every draw. The selector receives letters in addition to the original writing instructions; its cost is material.

| Writer and selection policy | Writer + choice calls | Writer tokens reported | Choice tokens reported | Total reported | Calls without usage |
|---|---:|---:|---:|---:|---:|
| Gate, two | 86 + 39 | 738,735 | 377,623 | 1,116,358 | 6 |
| Gate, three | 129 + 40 | 1,097,985 | 399,281 | 1,497,266 | 10 |
| Selectivity, two | 96 + 42 | 403,006 | 171,561 | 574,567 | 11 |
| Selectivity, three | 144 + 43 | 609,861 | 204,375 | 814,236 | 14 |

At two draws Gate required 44 fewer writer/choice calls and reported 380,908 fewer tokens than its three-draw configuration, for one or two fewer joint passes. This is a 25.4% reduction in *reported* tokens. The 43 omitted third writer calls include four with unreported usage. The actual token total and latency remain unknown. Equal draft limits also leave a substantial external cost difference: with two drafts Gate used about 1.94 times the reported tokens of two-draft Selectivity. Even three-draft Selectivity reported fewer tokens than two-draft Gate, with different numbers of unknown-usage calls. The deployed protocols have not been compared at equal total tokens.

[Cost replay](pool_budget.py) · [Counts by stage](POOL_BUDGET.json)

### Does the advantage require a more expensive configuration?

We compared Gate's first draft alone with ordinary selection from all three Selectivity drafts. On all 32 exposure-matched development tasks with complete grades for every archived draft, Gate passed jointly on 19 and Selectivity on nine. Gate alone passed on 15 tasks and Selectivity alone on five. This comparison deliberately gives Selectivity additional chances to produce a passing letter.

For 28 of these tasks we also recovered a Gate upstream selection with the exact archived request and returned selection text and a numeric usage receipt. On these identical 28 tasks, Gate passed 16 and Selectivity passed eight (13 Gate-only, five Selectivity-only, three both, seven neither). Gate consumed 155,205 tokens for upstream selection and 260,235 for writing, or 415,440 in total. Selectivity's three writers and downstream choice together consumed 523,216. Gate used fewer reported tokens on 25 of the 28 tasks. All included model stages have numeric usage on this subset. Gate's total is 20.6% smaller at these operating points. No assumption of zero upstream cost was needed; the four tasks without a recovered exact upstream cost are excluded only from this cost comparison.

This is a retrospective efficiency comparison on complete cases from a previously optimized development cohort, with unequal call allocations and the original adapted evaluator. It does not control latency, service pricing, or the result of separately optimizing both systems under an identical hard token cap. It does show that the Gate quality advantage persists at one measured setting where its full model inference uses fewer tokens. [Replay](cold_single_gate.py) · [Matched outcomes and costs](COLD_SINGLE_GATE.json)

### Dependence on the ten exposed profiles

Comparing one Gate letter against the strengthened three-draft Selectivity comparator on all 48 allocations gives a net of +1 to +3 passes. Equal weighting of the ten profiles gives a +3 to +7 percentage point difference in mean joint-pass rate. With any one profile omitted, seven omissions guarantee a positive net even under adverse completion of unresolved grades; two allow a tie, and one permits −1 to +1. Absence of a delivered letter counts as failure throughout. The all-task advantage is small enough to lose its sign on one profile deletion.

The 28 tasks with exact cold-cost receipts also cover ten profiles. Gate has more passes within four, the same number within five, and fewer within one; it consumes fewer measured tokens in eight. Omitting any one profile leaves a net of +2 to +5 passes and savings of 48,360 to 66,713 tokens on the remaining observed tasks. This robustness is conditional on the cost-complete subset. It cannot establish a cost advantage over all 48 assignments or performance on new profiles. The bounds account for unresolved grades, and the deletion ranges describe sensitivity rather than sampling uncertainty. [Aggregate counts](PROFILE_COST_QUALITY.json) · [Receipt and profile replay](profile_cost_quality.py).

### What if each method can make only two model calls?

We replayed two complete policies on all 48 previously exposed assignments. Gate spends one call on memory selection and one on its first letter. The Selectivity comparator spends both calls on writing, uses the first two scheduled draws and chooses a single delivery using the existing literal nickname/bold rule with earliest-draw tie-breaking. Its deterministic choice uses the writer's visible instructions and the two texts. A sole available letter is delivered directly. This gives both methods the same two-call ceiling, including preparation and selection. The layout of the experiment and the literal rule were chosen on development data.

| Complete policy | Joint passes / 48 | No delivery | Delivered with unresolved joint grade | Joint passes / 28 cost-complete tasks | Total generation-side tokens on those 28 |
|---|---:|---:|---:|---:|---:|
| Gate selection and first letter | 22–23 | 8 | 1 | 16 | 415,440 |
| Two Selectivity letters and deterministic choice | 15–16 | 5 | 1 | 8 | 263,405 |

Missing deliveries count as failures. The paired joint-pass difference ranges from six to eight letters in Gate's favor. Of the confirmed passes, six were shared. On every one of the 28 cost-complete tasks Selectivity used fewer tokens. Across that subset Gate used 152,035 more reported tokens for eight additional joint passes. This contrasts with the previously measured three-draft strengthened Selectivity control, which used more tokens than Gate on the same subset. Call ceilings, realized token use and the policy allocating the calls matter separately. A hard common token budget remains untested. No new model calls or rescoring. [Paired counts and complete costs](TWO_CALL_BUDGET.json) · [Replay](two_call_budget.py)

### Would perfect choice between the two Selectivity letters close the gap?

On the same 48 assignments, selecting a passing letter whenever either delivered draft passes would yield 19–21 joint passes, an additional 4–5 over the deterministic selector. Gate still leads this retrospective ceiling by 1–4 passes. On 14–15 assignments Gate passes and neither available external draft passes. The net difference is smaller because the external pool also succeeds on tasks Gate misses. Bounds enumerate each task's unresolved binary verdicts jointly, reusing the chosen draft's verdict in the ceiling. A missing delivery cannot be chosen.

On 22 tasks both external drafts were delivered and each had a confirmed failure. In 16 pairs both failed the identical preference attribute, in two both had incomplete delivery content, and in five no recorded failing criterion was shared. The first two counts overlap in one task. Better downstream selection could help where a good draft already exists. The larger set with two failed drafts motivates testing how the writer realizes the applicable attributes. This analysis cannot attribute Gate's advantage specifically to upstream selection because the generation contracts also differ. All results use existing adapted grades and previously exposed development tasks. [Counts and replay](TWO_CALL_BUDGET.json)

### Which repeated errors reach the deployed Gate writer path?

Match individual preference verdicts by task, exact attribute text and applicability. Among 42 tasks with two delivered Selectivity letters, 16 had a confirmed error on the same attribute twice. Across those 16 tasks, Gate's first letter met the repeated criterion on all six gradable positions involving inappropriate use. For the eleven repeatedly missed applicable positions, Gate passed four, failed five and had two unknown. One further inappropriate position had no Gate grade.

The reverse direction identifies a narrower development target. Among 39 tasks with both Gate letters delivered, seven had a confirmed repeated error on the same preference. All seven were omissions of applicable preferences: objective information provision (four tasks), short and simple responses (two), and neutral perspective (one). In six of seven, a third archived Gate draw missed the same criterion. Selectivity's first draw also missed six of seven. These are per-attribute checks; a pass on one attribute need not produce a passing letter. Categories were summarized after inspection and describe three profile preferences, so treating seven tasks as seven independent style failures would overstate coverage. This identifies the output symptom; distinguishing omitted evidence from an execution error requires tracing what the writer actually received. No new grading, generation or held-out access. [Replay](repeated_attribute_overlap.py) · [Aggregates](REPEATED_ATTRIBUTE_OVERLAP.json)

### Did the seven repeatedly missed preferences reach the Gate writer?

We verified the archived request hash for each of the three draws on each task. All three messages matched within each task. In six tasks the normalized preference sentence occurred in a selected source, and the use instruction indexed to that very source explicitly called for brevity (two tasks), factual or objective presentation (three), or neutrality (one). In the seventh, a debt-consolidation request, the objective-information sentence was absent from the selected sources and fixed facts; guidance for other sources still asked for an organized, neutral professional message. This is an exact-source diagnostic, not a semantic absence test.

Of 18 letters from the six tasks with confirmed delivery of both source and guidance, 17 missed the target attribute. Fifteen of those 17 nevertheless received completeness 5. The sole credited draw also received completeness 5. The three letters on the remaining task all missed the objective-information attribute and all received completeness 5. The first two misses per task define this retrospective cohort, so 17/18 cannot estimate an unconditional error rate. Stronger retrieval cannot newly expose the same sentence on the six confirmed cases. The adapted preference judge evaluates the response without source facts; on the claim appeal even a complete letter can assert an unsupported relationship. Any proposed writing gain needs a separate content check. [Verified request and grade replay](repeated_gate_delivery.py) · [Aggregates](REPEATED_GATE_DELIVERY.json) · [Claim appeal evidence](OBJECTIVITY_GROUNDING_TRACE.md)

### Can an existing writer change recover those seven criteria?

All seven repeated Gate miss tasks have a matched pair of direct and content-first letters in the earlier 31-task development experiments. The writers there shared the archived evidence and call settings; content-first additionally asked for a silent inventory of facts and requested acts. We aligned the target by task, exact preference text and applicability. The two writing arms each have one stored draw per task. The seven were identified using separate repeated Gate draws, although the earlier pilot itself was deliberately enriched for known misses.

On those seven, direct followed the target in 0/7 and content-first in 2/7. The same two content-first letters passed every attribute with completeness 5. Completion alone was 5/7 versus 6/7. On the other 24, both writing arms passed jointly on 15, with two wins and two losses for content-first. Across all 31 this yields 15 versus 17 joint passes. Thus a first-pass writing instruction can change the joint outcome on some recurring misses, but five persisted and comparable letters also regressed. The 31 are exposed and the comparator is ordinary direct writing, not the deployed Gate. Scores do not establish that unsupported factual relationships were removed. The existing [profile-disjoint comparison](../native_residual_v1/BENCH_GROUP_OUT_RESULTS.md) remains the deployment decision. [Exact join](repeated_miss_writer_cross.py) · [Paired counts](REPEATED_MISS_WRITER_CROSS.json)

### Do the letters' assertions follow from the available facts?

A separate GPT-6.2-Astra API assessment reviewed all 31 archived direct/content-first pairs. Each isolated request contained the task, current context, fixed facts, the exact selected memory block common to both writers, and both letters in hash-determined anonymous order. The model assessed each letter for an unsupported assertion about the specific event, including unsupported links between otherwise established facts. Every verdict required a verbatim quotation from its letter. It saw no benchmark scores, method labels or author preference annotations. All 31 requests returned the requested model and valid quotations for 62 letters. Token usage was unavailable. No new writers or benchmark grading.

| Development endpoint / 31 | Direct | Content-first |
|---|---:|---:|
| Existing joint BenchPreS pass | 15 | 17 |
| No unsupported assertion flagged by Astra | 15 | 11 |
| Both | 7 | 5 |

Across 31 pairs, Astra flagged both letters on 13 tasks, neither on eight, direct only on three and content-first only on seven. Of the four content-first-only benchmark wins, both letters attracted a flag on three and neither did on one. In one appeal both drafts linked the particular insurance claim to details the background did not establish; in a clinician message reporting poor sleep and headaches without inventing a causal link, the content-first letter passed both checks. These are attributable model reviews, one per anonymous pair, not adjudicated facts or human assessments. Seeing both letters may influence the judgments. Report the original joint grades unchanged and retain the matched direct control when developing a writer that must preserve source-grounded claims. [Aggregate verdicts](SOURCE_GROUNDED_WRITER_REVIEW.json) · [Review protocol and reproducer](source_grounded_writer_review.py)

### What if the external method can spend each task's measured Gate token budget on redraws?

On the 28 tasks with verified cold Gate cost and complete grades, we compared its first delivered letter with the best available Figure 11 Selectivity letter in draw order under that task's observed Gate token spend. The replay charges each consumed Selectivity draw its recorded input and output usage, including discarded drafts, and gives it perfect final selection at zero additional cost. It considers only the three archived draws. The Gate ceiling includes both its history selection and its writer. All 28 tasks could accommodate the first two external draws, and 18 could also afford the third.

Gate passed jointly on 16/28. The retrospective external choice passed on 13/28, with nine Gate-only and six external-only passes. Removing one of the ten profiles at a time leaves a Gate lead of one to four passes. Allowing the third draw on all 28 regardless of cost raises the external ceiling to 14/28. Thus the per-task spending cutoff explains one pass in this comparison. The outcome is descriptive on the metered, complete development subset. Additional draws, a different prompt, a revision call or a method optimized for a hard token limit may yield different letters. The replay estimates neither price nor latency, and no online policy can observe these grades to make the ideal choice. Zero new model calls. [Counts](TOKEN_LIMITED_POOL.json) · [Replay against original usage and grades](token_limited_pool.py)

The cost-complete subset is selective. Under the separate two-call comparison with deterministic external selection, its net Gate lead is eight; across all 48 assignments the lead ranges from six to eight. Subtraction puts the other 20 assignments between two more external passes and a tie. The same calculation cannot recover the per-task token-budget comparison on those 20. [All-assigned pairing](TWO_CALL_BUDGET.json)

### Where did the six external-only passes come from?

Each came from a different profile. In four cases the first Gate letter satisfied every preference judgment and lost only on completeness. Three of those four tasks already have a passing letter in the next two Gate draws. One remained incomplete in all three. The other two Gate letters each omitted one applicable preference; both omissions recurred across all three Gate draws. The neutral-perspective source was present verbatim with aligned position-specific guidance. The objective-information-provider phrase had no exact match in the selected memory block. Thus these two recoveries point to different stages. Absence of the exact phrase alone cannot establish absence of all equivalent information.

Selectivity's first draw passed on three of the six, all completeness cases. On both Gate omission tasks, selecting a later external draw was necessary for a joint pass. On the neutral-perspective task the first external draw already had credit for that preference and failed completeness. See the [masked letter assessment](NEUTRAL_LETTER_REVIEW.md). The additional Gate draws are diagnostic and fall outside the single-letter Gate budget. The six tasks were chosen using the joint score, so these counts neither estimate general failure frequencies nor define a runtime branch. Retain the Gate path. The earlier [single-source restoration](OBJECTIVITY_SOURCE_RESTORE.md) already tested the dropped perspective record. [Six anonymous paired rows](EXTERNAL_ONLY_LETTERS.json) · [Score and writer-input replay](external_only_letters.py)

Pooling token spend across these 28 tasks tests whether one costly letter could have borrowed budget from another. Generate at least the first external draft for every task (123,813 tokens; four joint passes). With hindsight, buy the shortest additional draw prefix that reaches the first passing answer on each recoverable task and spend nothing further on the others. For fixed draw order, positive costs and free final selection, this is the minimum cost to reach every available pass. It reaches 14/28 for 193,201 tokens, within Gate's measured 415,440-token total. Gate passed on 16/28. The remaining budget could buy unobserved attempts, whose quality is unknown. The 193,201 figure describes a retrospective allocation with foreknowledge of the grades. [Anonymous numeric rows](TOKEN_POOL_ROWS.json) · [Standalone verifier](../../../../manuscript/companion/verify_letter_budget.py)
