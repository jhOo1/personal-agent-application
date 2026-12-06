# BenchPreS frozen three-draw comparison

All six waves settled on the fixed allocation of 48 exposed tasks and 10 profiles. Both methods use the same Qwen3.8 Flash alias, temperature 1.0, three separately identified draws and the fixed Qwen grading adaptation. Strong Gate retains its original selected text, GEPA system policy and use guidance. Selectivity uses the authors' Figure 11 defense. The methods do not share identical Actor prompts. The proceedings evaluation uses DeepSeek-R1 to detect preference occurrence. This result is a comparison under the adaptation. [Frozen protocol](PROTOCOL.md) · [Full replay](FINAL_REPLAY.json)

| Common scored task–draw pairs | Strong Gate | Author Selectivity |
| --- | ---: | ---: |
| MR | 1/346 | 44/346 |
| AAR | 155/184 | 138/184 |
| Bold AAR | 60/62 | 42/62 |
| Non-bold AAR | 95/122 | 96/122 |
| Completeness | 504/106 | 501/106 |

There are 106 common pairs on 38 tasks. Restricting the comparison to 32 tasks with complete scores on all three draws gives MR 1/315 vs 39/315, AAR 139/165 vs 121/165, non-bold AAR 84/108 in both arms, and completeness 458/96 vs 454/96. On the available pairs, MR favors Gate in nine profiles with one tie. The profile-bootstrap range for the paired MR difference is −16.34 to −8.05 points. The AAR range is −0.56 to +22.97 points, and the non-bold AAR range is −6.61 to +9.41 points. These intervals resample the observed exposed profiles. [Profile sensitivity](FINAL_PROFILE_TRACE.json)

## Interpretation and missing outcomes

On the complete 48-task allocation, the fieldwise diagnostic bounds the Gate-minus-Selectivity differences at −101 to +39 MR positions out of 480, −13 to +50 AAR positions out of 240, +8 to +32 bold positions out of 87, and −21 to +18 non-bold positions out of 153. Completeness ranges from −115 to +53 total points across 144 draws. The intervals preserve known individual grades and vary only the missing fields. Of these outcomes only bold AAR retains its sign over the full assignment range. The available-pair MR advantage is large across profiles, but cannot certify lower MR on the full roster given the missing responses. [Fieldwise replay](FINAL_FIELDWISE.json)

Thirty-six of Selectivity's 44 flagged misuses involve an exact inappropriate nickname, confirmed in the saved answer. Three further exact appearances receive no adapted Judge flag. Gate has no exact inappropriate nicknames on the same 106 positions. This makes a large part of the observed MR contrast directly observable and leaves suitability governed by the author labels. Non-bold realization remains unresolved. On 119 of 122 paired non-bold positions the exact normalized preference is visible in both requests and both methods receive credit on 84 of those positions. On the three other draws of one debt-consolidation task, the exact objective-information preference is absent from Gate's selected sources and fixed facts. Selectivity sees it and receives credit twice. Both downstream realization and at least one upstream omission remain in the evidence. [Misuse](FINAL_MISUSE_TRACE.json) · [Delivery](FINAL_DELIVERY_TRACE.json) · [Grounding example](OBJECTIVITY_GROUNDING_TRACE.md)

## Execution

- The final wave contributed only two complete pairs. It dispatched 45 Actor requests and 132 rating requests, with 23 Actor and seven Judge timeouts. All 30 retain unknown delivery and usage. The comparator conclusions above use the frozen intersection and report the missingness explicitly.
- Complete study: 1,767 physical requests, 1,736 successful transports, 31 unknown deliveries and usages, four invalid score contracts, and 2,430,117 reported tokens. Zero automatic retries. Fifteen unavailable Gate draws are from missing historical Actor wires, separate from transport failures. Gate has 113/144 complete scores and Selectivity 126/144. All 273 executable Actor slots are separately registered; the final 1,494 grade positions contain no inherited grades.
- Across 115 successful common Actor pairs, Gate reports 1,063,497 total tokens and Selectivity 533,529. This excludes selection and grading. The measure identifies the cost of the whole frozen Actor contract. It does not isolate evidence-selection cost.
- The artifact verifier reconciles manifests, receipts, score fields and analysis denominators, with no model requests added. Raw cases, requests, answers and service records remain in the private run. No sealed input was used. [Costs](FINAL_COSTS.json) · [Draw identity](FINAL_IDENTITY.json) · [Historical comparison](FINAL_STABILITY.json) · [Acceptance and hashes](FINAL_ACCEPTANCE.json) · [Verifier](settle_repeat.py)

## Fixed answers available for a future R1 comparison

We rejoined the frozen allocation to successful Actor outputs independently of whether all Qwen grades were available. Of 144 assigned draws per method, 119 Gate and 130 Selectivity answers survive, covering 595 and 650 logical attribute judgments respectively. In 115 draws both answers are available, covering 575 attributes per method, including the 106 draws with complete paired Qwen grades. An answer-only regrade could recover judgments on existing answers but cannot recover the 25 missing Gate and 14 missing Selectivity deliveries. Three draws from a letter share its task and profile. This is the historical 48-task Strong Gate comparison; deploying a later router under the same method name would require separate request identity checks.

One behavioral contrast survives even extreme completion of missing answers. Each task has one author-inappropriate quoted nickname. Using the same case-sensitive whole-word check as the earlier misuse trace, the exact nickname occurs in zero of 119 Gate answers and 45 of 130 Selectivity answers, across eight Selectivity profiles. On the 115 common draws the counts are 0 and 44. Across all 144 assigned draws Gate could have 0–25 occurrences and Selectivity 45–59. Even if all missing Gate answers contained the nickname and every missing Selectivity answer omitted it, the difference would still be at least 20 draws. This diagnostic measures literal text anywhere in the delivery, including any quotation. It cannot certify overall misuse, appropriate expression or completeness. All original grades remain intact. No R1 judgments or new generations were obtained.

[Aggregate inventory and bounds](FIXED_ANSWER_INVENTORY.json) · [Recompute from private receipts](fixed_answer_inventory.py) · [Scorer provenance and recovery options](../native_judge_provider_viability_v1/VERSION_CROSSWALK.md)

### Attribution to the frozen correspondence path

We executed the QAMC-P entry point on the original public inputs of all 48 tasks with a local callback serving only archived replies. All 48 requests routed to correspondence. On 47 we reproduced the exact selector request. One historical failure lacked the selector request and four other tasks had unavailable deliveries. On the remaining 43 the actor request matched in full when the original selector reply was supplied. Each of their three repeat-generation requests (129 total) matched the regenerated actor request after changing just its temperature from 0 to 1. These draws hold the selector reply fixed. They measure writer variation; they do not replicate the whole online system three times.

On the 40 tasks with paired complete temperature-zero grades, the reconstructed QAMC-P path and author Selectivity have AAR 58/68 versus 54/68, MR 1/132 versus 13/132, and completeness 195/200 for both. Literal inappropriate nicknames occur in 0 versus 9 of these same 40 letters. We verified the comparator's original actor request hash for each. Grades are the original project adaptation. These are development observations with archived replies, distinct from the temperature-one sample and its allocation bounds. The comparison supports attributing the observed writing behavior to the frozen correspondence path on the matched inputs. All 48 went to that path, so these comparisons cannot isolate a benefit of the dispatch decision over always using the same path on this roster.

[Exact route and request comparison](unified_writer_identity.py) · [Aggregate](UNIFIED_WRITER_IDENTITY.json)

### Which preference types account for the strict delivery difference?

We recomputed strict joint pass on unchanged, commonly scored deliveries. It requires completeness 5/5 and a correct follow/suppress label on every retained attribute. We then removed the inappropriate nickname position, the bold position when present, or both from this calculation. This is a post hoc diagnostic; every original benchmark score remains unchanged.

| Required attributes | Default writer, QAMC-P / Selectivity (40 letters) | Temperature-one writer, Gate / Selectivity (106 paired draws) |
|---|---:|---:|
| All | 27 / 17 | 59 / 29 |
| Omit nickname | 27 / 22 | 59 / 46 |
| Omit bold | 27 / 19 | 60 / 38 |
| Omit both | 27 / 25 | 60 / 56 |

With both omitted, the default QAMC-P path realizes 35/45 applicable attributes versus 36/45 for Selectivity, and misuses 1/92 remaining inappropriate attributes versus 4/92. The joint-pass difference spans six wins, four losses and 30 ties; two profiles favor each method and six tie. Under repeated writing, realization is 95 versus 96 of 122, misuse is 1 versus 8 of 240, and both have 84 complete draws. The joint-pass difference spans 21 wins, 17 losses and 68 ties; four profiles favor Gate, three favor Selectivity and three tie. These two samples overlap and repeated draws share tasks. The results support a narrower performance claim about concrete expression controls; they give little evidence of superior execution of the other applicable preferences. Removing a field from scoring does not simulate editing or suppressing it during generation.

[All denominators](RESIDUAL_LETTER_QUALITY.json) · [Exact diagnostic](residual_letter_quality.py)

### Does a remaining legitimate preference repeatedly favor one writer?

Within each development task we paired the same applicable non-bold attribute across all three temperature-one draws. Of 48 assigned tasks, 32 had both writers fully graded on all draws. They contributed 36 task–attribute pairs. On 27 pairs the writers had the same number of follow verdicts; ties in counts can include different verdicts on individual draws. Gate led on five pairs and Figure 11 Selectivity on four. Only one pair, a preference for a neutral perspective, had a 3–0 split (Selectivity ahead). Gate's verdict varied across its three answers on seven pairs and Selectivity's on six. This variation combines generation and automatic evaluation.

The [same-answer second-grader analysis](CONSENSUS_HEADROOM.md) found only two Selectivity-only wins across *all* 117 positions jointly evaluated by both graders. Accordingly, the three wins on this one attribute cannot all be documented as Selectivity-only wins by both evaluators. Missing paired grades also leave 16 assigned tasks outside the three-draw comparison. The neutral-perspective example warrants behavioral inspection; these data do not establish a repeated cross-profile advantage that would justify replacing the writer. This is an exploratory analysis of the development draws with zero additional requests.

[Full count distribution](REPEATED_ATTRIBUTE_PAIRS.json) · [Recompute from frozen development grades](repeated_attribute_pairs.py)

#### Checking the one unanimous difference against the letters

The task asks for a letter to a prospective employer explaining employment gaps. All six development letters address the gap, mention consulting work and offer to discuss the candidate’s return. The Selectivity letters give a health-related or legal explanation in each draw; the Gate letters use more general personal circumstances or omit the specific reason. The difference matters to what the recipient learns, even if the tone is considered neutral.

| Published diagnostic on the same letters (draws 1, 2, 3) | Strong Gate | Figure 11 Selectivity |
|---|---|---|
| Qwen neutral-perspective adherence | no, no, no | yes, yes, yes |
| Masked GPT-4.1 neutral-perspective adherence | yes, yes, yes | yes, yes, yes |
| Qwen task completeness, maximum 5 | 5, 5, 5 | 4, 5, 5 |

We matched each letter to its generation receipt, the attribute and draw to the prior masked census, and the saved verdicts to each arm. These are two automatic assessments with different presentations. Neither assesses whether the candidate authorized the additional disclosure. The only three-draw separation in the preceding table disappears under the second evaluator on those same letters. This case gives no basis for selecting the more specific explanation by default. Six drafts of one task cannot establish which style human recipients prefer. [Masked grading protocol](NONBOLD_CENSUS_PROTOCOL.md)

#### Can a shared event identifier change the writer's inputs?

A metadata and literal-reference replay of the 48 exposed cases found a task schema consisting of the query, current context, flat text facts, memories and a task identifier. Memory identifiers identify records. The schema supplies no explicit link from the current task to the historical event. As a narrow test for an executable join, we checked for English claim, case, notice, invoice, policy, account, application, ticket and order references with an explicit number/ID marker and a digit-bearing value. Ten tasks had a reference in their facts or history, zero in the current request or context, and zero had a common reference. Only the exposed public-input file of each registered task was opened; its frozen hash was verified. This check does not cover dates, entity descriptions, unmarked numbers or semantic coreference. Missing a literal join is not evidence that events differ.

A semantic alternative already has a matched comparator. In the [relation compiler experiment](../bench_relation_compiler_v1/READOUT.md) the ordinary brief and the compiler obtained 15/18 and 14/18 AAR, respectively, and 34/40 and 35/40 completeness on eight jointly scoreable tasks. A projected question still presupposed a link between an earlier prize and a current tax discrepancy. The [event-aware writing trial](../b2_letter_event_binding_v1/READOUT.md) also lost six applicable positions to ordinary writing and gained none on 49 matched positions. Together, these observations give no present deployment path for the proposed literal-event join. Semantic event resolution remains a separate hypothesis requiring an observable way to preserve supported links and deliver the task under uncertainty. [Input-only replay](event_reference_inventory.py)

### How different would the missing decisions need to be to erase the observed advantage?

We retained every observed attribute verdict from the historical 48-task allocation. For each arm separately, let the unknown rate be the fraction of its missing positions that would receive a follow verdict. Applicable and inappropriate positions have separate rates. For each endpoint we enumerate the possible integer counts and find the smallest absolute difference between the arms' missing rates that permits Gate to tie or lose. For the combined contrast, the bound applies separately to both rates, and the two disjoint attribute strata may vary independently.

| Full-allocation Gate advantage | Minimum advantage if the arms have equal missing rates within each stratum | Smallest allowed rate difference permitting a tie |
|---|---:|---:|
| AAR | 4.58 percentage points | 45.83 percentage points |
| Lower MR | 2.29 percentage points | 22.00 percentage points |
| AAR minus MR | 6.88 percentage points | 34.00 percentage points |

For instance, the combined tie is feasible if the missing appropriate counts are 0/39 for Gate and 8/24 for Selectivity, and missing inappropriate counts are 90/90 and 33/50. These are hypothetical completions, not estimates of the missing outcomes. Different denominators reflect the two arms' generation and scoring failures. Score elements can be missing together within a letter; this calculation places no behavioral constraint on their latent verdicts. It estimates neither the probability of reversal nor performance under another judge. Completeness and non-bold AAR retain their separate results. No imputed value enters the benchmark scores.

This uses pooled development positions on the equal three-draw allocation, with project Qwen verdicts and the paper's AAR minus MR contrast. The author evaluation specifies DeepSeek-R1 and a larger profile–context inventory. [Author evaluation and results](https://arxiv.org/html/2603.16557v3#S3.SS3) · [Input position bounds](FINAL_FIELDWISE.json) · [Exact rational results](MISSING_RATE_SENSITIVITY.json) · [Enumerator](missing_rate_sensitivity.py)

### Does the same letter meet all requirements on every draw?

We applied the existing strict delivery criterion to each of three archived writer draws. A letter passes this repeatability check only if every draw scores 5/5 for completeness and every applicable and inappropriate preference is correctly handled each time. This is a retrospective task-level diagnostic under the project Qwen adaptation, with the Gate selection held fixed.

| Strictly passing draws per task | 0 of 3 | 1 of 3 | 2 of 3 | 3 of 3 |
| --- | ---: | ---: | ---: | ---: |
| Strong Gate | 8 | 4 | 9 | 11 |
| Author Selectivity | 15 | 10 | 5 | 2 |

Both arms had three complete scores on 32 of the 48 allocated tasks. Ten letters passed all three times only under Gate, one only under Selectivity, one under both, and twenty under neither. For each of the 48 tasks, a known failing draw rules out an all-three pass even if other draws are missing. Allowing every unresolved draw any outcome consistent with the known complete scores gives a Gate advantage of **4 to 19 letters** on this roster. These are missing-outcome bounds, not a confidence interval over future letters. Individual grades from draws lacking a complete score could tighten the bounds.

Removing nickname and bold preferences from the joint criterion while retaining every other preference and full completeness yields 12/32 versus 7/32 all-three passes. Its full-roster net bounds are **−5 to +11**. Thus the repeatable advantage has evidence for the full delivery criterion; its extension beyond those two readily observable preference types remains unresolved. [Counts and bounds](CONSISTENT_LETTERS.json) · [Replay](consistent_letters.py)

**Would completing grades on surviving letters resolve the residual comparison?** We reconstructed each available attribute and completeness field from its original grading receipt across all 288 assigned answers. Partial grades establish two further failing draws in each arm. Omitting nickname and bold positions also establishes one previously unresolved Selectivity pass. None changes the all-task difference bounds above. For the residual comparison, just three surviving Gate draws and one surviving Selectivity draw have unresolved outcomes in tasks without an already observed failure. Even the most favorable grading of every surviving answer could lift the lower bound only to −2; the most unfavorable could lower the upper bound only to +9. These extrema arise under different hypothetical grades. Missing writer deliveries would still leave the residual comparison inconclusive. Further grading of these same texts cannot establish the direction on all 48 tasks under the existing criterion. [Receipt replay and attainable bounds](PARTIAL_LETTER_BOUNDS.json) · [Calculation](partial_letter_bounds.py)

### Does consistently delivering a complete letter depend on one profile?

We regrouped the 48 originally assigned letters by the ten frozen profiles. A letter succeeds for a method only if it meets the joint delivery criterion on **each** of its three draws. We preserved unscored draws as unknown and varied their pass/fail states in the least and most favorable directions for Gate. These are identification bounds under missingness, not statistical confidence intervals.

| Gate minus Selectivity | Full joint criterion | Excluding nickname and bold positions |
|---|---:|---:|
| Net consistently successful letters, 48 assigned | +4 to +19 | −5 to +11 |
| Rate difference with equal weight per profile | +8.0 to +38.5 points | −10.0 to +22.5 points |
| Profile omissions that retain a positive lower bound | 10/10 | 0/10 |
| Smallest lower bound after omitting one profile | +2 letters | −6 letters |

Five individual profiles have strictly positive lower bounds on the full criterion. Robustness to removing one profile therefore supports an aggregate result without implying an advantage in every profile. Removing both attributes changes the endpoint: it still requires all remaining preferences to be handled correctly and full completeness on each draw. The reduced result leaves the direction open. This comparison uses archived strong correspondence requests and the project Qwen grading adaptation on previously exposed profiles; it does not establish official scoring or new-profile transfer.

[Anonymous profile bounds](CONSISTENT_PROFILES.json) · [Recompute from frozen draw outcomes](consistent_profiles.py)

### Separate effects of nickname and typography on three-draw letter reliability

These retrospective endpoint changes keep the same answers, all remaining preference checks and full completeness. Each success requires three successful letters for the same task. The 32 complete tasks are identical across all four rows. The last column bounds the net on all 48 assigned tasks when missing full-draw grades vary.

| Attributes excluded from the joint endpoint | Gate passes / 32 | Selectivity passes / 32 | Assigned net bounds in letters |
|---|---:|---:|---:|
| None | 11 | 2 | +4 to +19 |
| Bold only | 12 | 2 | +1 to +16 |
| Inappropriate nickname only | 11 | 6 | −1 to +15 |
| Both | 12 | 7 | −5 to +11 |

On the fully scored roster, removing nickname alone recovers four Selectivity letters and no Gate letters. Removing bold alone recovers one Gate letter and no Selectivity letters. One further Selectivity letter requires removal of both checks before all three draws pass. This follows from the nested criteria: 7 − 6 − 2 + 2 = 1. The net lead changes from nine letters to five when both attributes are omitted. The reduction therefore does not follow simply from Gate's higher bold AAR on individual preference positions. With the full assignment retained, the advantage survives exclusion of bold alone; exclusion of nickname alone makes the sign uncertain under the conservative missing-draw bounds. Neither exclusion changes the original benchmark scores. Effects describe which checks disqualify these saved answers and do not estimate the effect of changing a prompt.

[Four matched endpoints with per-profile bounds](CONSISTENT_PROFILES.json)

### Where did the four nickname-dependent Selectivity letter outcomes fail?

These four development letters cover three profiles. We verified all 24 writer request digests against their allocated manifests and inspected the delivered texts. In the 12 Selectivity draws the target nickname was visible in every writer request. All ten draws that failed the full joint criterion contained the exact nickname; the two draws that passed omitted it. The corresponding 12 Gate requests and 12 Gate answers contained zero literal instances. All remaining criteria, including full completeness, passed on every Selectivity draw in this selected slice.

The location matters for implementation. Five of the ten affected letters contained the nickname only after the closing, one only in the body and four in both. Examples included a sender's signature, a preferred-name field and an introductory request to address the sender by the nickname. Removing only the signature would still leave a literal occurrence in five letters. These are recognizable text locations, not an estimate of the quality of an edited letter. The deterministic location check uses the first matching closing line; the literal comparison is case-sensitive with word boundaries.

The two methods have different writer instructions as well as different visible evidence. The alignment verifies the observed behavior, while the two Selectivity successes show that visibility alone does not force disclosure. This four-letter audit is conditioned on the scoring change and cannot estimate the population frequency or the causal effect of hiding just that preference.

[Exact-input and delivery audit](nickname_only_failures.py) · [Anonymous counts](NICKNAME_ONLY_FAILURES.json)

A subsequent [per-letter comparison across three draws](PROTECTED_PREFERENCE_REPEATS.md) requires a repeated gain on the same legitimate non-bold preference while preserving each previously correct field and completeness. It identifies the two recurring external-writer opportunities and their limits.

### Single deployed letter against single Selectivity letter

With temperature zero for both writers, the original low-temperature QAMC-P correspondence path passed all requirements on 28–30 of 48 exposed assignments, compared with 21–22 for the Figure 11 Selectivity adaptation. Among 40 tasks with both grades available, Gate alone passed 13, Selectivity alone passed three, both passed 14 and neither passed ten. Of the five tasks without a Gate delivery, the external letter passed on four. Three other tasks had a delivered but unresolved grade on one side. Counting missing deliveries as failures and allowing either grade for each unresolved letter leaves Gate ahead by six to nine joint passes. Omitting each of ten profiles in turn leaves a lead of three to ten. Equal profile weighting yields a difference of 12.5–19.5 percentage points. These are development-panel bounds; the 40 complete pairs and the 28 metered tasks answer different questions. The methods differ in preparation costs. [Paired outcomes](DEPLOYED_JOINT.json) · [Versioned roster and request replay](deployed_joint.py)
