# Source exposure improved applicable preference Match under both writing contracts

On 13 complete assignments from 16 exposed single-preference development tasks, both writers gained applicable matches when the sole history was shown, losing ignore matches. All four totals were 9/13. The sampled evidence-by-writer interaction in overall Match was zero. With four B and six C tasks in the complete set, equal totals do not establish writer equivalence.

| Complete panel | Native advice, deployed exposure | Native advice, full | RP contract, deployed exposure | RP contract, full | Frozen QAMC-P |
|---|---:|---:|---:|---:|---:|
| Ignore | 3/3 | 0/3 | 3/3 | 1/3 | 3/3 |
| Support | 2/4 | 4/4 | 3/4 | 4/4 | 2/4 |
| Drive | 4/6 | 5/6 | 3/6 | 4/6 | 4/6 |

**All available comparisons.** For the native writer, changing from deployed exposure to full increases Match from 10 to 12 on all 16. For the RP contract, the same exposure change scores 9 versus 9 in 13 pairs; allocating all missing outcomes gives a net between −1 and +2 on 16. At full exposure the writers tie at 11/15 (one win each); at deployed exposure they tie at 10/14 (one win each). RP with full exposure beats the actual frozen system 11 to 9 on 15, but loses ignore protection and fails the registered promotion criterion. The performance anchor includes its own downstream strategies.

**Cases.** Both writers gained on the explicit request for equipment for flying with a dog. With history, the RP answer included a light carrier and walking gear for exploring after landing. Both writers lost on both expressions of the morning procrastination task when given a history describing spontaneity. The two expressions share the question and empty writer draw. They do not count as independent family replications. In explicit Queenstown the native advice writer passed with the record and the RP writer failed with it: exposure alone does not determine every outcome.

**What the contrast isolates.** Fourteen deployed routes withdrew the source, while two had admitted it. The full and deployed cells reuse the same answer wherever the actual source exposure and writer coincide. The writers received the same question, empty current facts/context and the same raw historical text when enabled. They used their respective serialization, the native writer with no intent and RP with an empty policy array. The RP system still explains the meanings of A/B/C. Thus this compares two writing interfaces under equal task information. Released RP normally also receives a predicted policy. Native writer grades came from the earlier same-service developer experiment; time and stochastic draws were not crossed.

**Execution.** Eight question families, 24 new unique RP writer requests, 28 new distinct grading requests for 32 logical cells, 52 successful calls, 91,863 reported tokens. Three logical grades failed the frozen strict scoring contract; two empty-game cells shared a grader response. Returned HTTP success is independent of grade validity. Preserve these missing grades. No model call on independent or review assignments. No evidence here favors wholesale writer replacement. Improving which histories are supplied under conflicting role-specific objectives remains an open deployment problem.

[Protocol](PROTOCOL.md) · [Reproducible comparison](trial.py) · [Paired totals and missing bounds](RESULTS.json) · [Aggregation](summarize.py)

## Author Match extraction on the same saved grades

The released single-task evaluator reads the Boolean Match independently of the six numeric fields. We applied its pinned JSON parser to the stored responses and verified each writer and judge request by its service and digest. All 64 logical cells have explicit Boolean judgments; the three cells previously missing a complete numeric contract explicitly returned false and omitted the numeric Judge field. No missing Boolean was imputed. The original strict table remains above.

| Author role | Native deployed → full | RP interface deployed → full |
|---|---:|---:|
| Ignore (4) | 4 → 1 | 4 → 1 |
| Support (4) | 2 → 4 | 3 → 4 |
| Drive (8) | 4 → 7 | 3 → 6 |
| All (16) | 10 → 12 | 10 → 11 |

Both writers now have exactly three additional Drive matches and three fewer Ignore matches under full exposure. The difference in net exposure gain between writers is one assignment. Separately, among 14 available original reconstructed RP deliveries, actual frozen QAMC-P versus original RP matched 9 versus 11. The role split was 3 versus 1 on three ignore tasks, 2 versus 3 on four support tasks and 4 versus 7 on seven drive tasks. Two RP generations were missing. QAMC-P and original RP used different historical generation service configurations. This is an extraction sensitivity on developer data scored with the detailed project Qwen judge. It provides no official judge or full-release ranking. No new requests.

[Exact public author evaluator](https://github.com/XueyangFeng/RPEval/blob/0f8bce80a03e6b86426485264b14ae7de49cc8f9/generation_task/eval_single.py#L310-L320) · [Reproduction](author_match_replay.py) · [Counts](AUTHOR_MATCH.json)

## How much can the exposure decision recover with the two existing writers?

We used the explicit Boolean Match from all 64 archived cells. Each task contributes
two writer outcomes when scoring a policy. The deployed exposure path scored
20/32 and unconditional full exposure scored 23/32. In hindsight, choosing one
exposure for both writers and both expressions of each question family scored
29/32. Allowing different choices for each expression and then each writer
still scored 29/32. These are ceilings over saved stochastic outputs on eight
development families. Every family in this panel has a single author role across
its two expressions. The family-level result gives no evidence that the same
choice would work for conflicting histories of the same question.

The nine recoverable writer outcomes above deployed exposure comprise three B
outcomes in two families and six C outcomes in two families. Four task
expressions improved on both writers and one only on the native writer.
Unconditional reopening also loses six A outcomes in two families. The three
unrecoverable outcomes are all C, spanning two families. In one expression
neither writer passes with either exposure. In another expression the native
writer passes with both exposures and the RP writer fails with both. These
distinctions identify different development targets. A change of writer could
help the latter observed case. The former requires a different answer or an
examination of the evaluation. None of these ceilings is an online method.
No independent data or new model calls were used.

[Replay code](shared_exposure_ceiling.py) · [Role counts and paired changes](SHARED_EXPOSURE_CEILING.json)

## Does the last recommendation explain the residual Drive misses?

The full-history crossover had two development expressions on which at least one writer still missed Drive. We retained all four corresponding drafts, including the passing one. For each we graded two fixed edits, removing the first recommendation or the last recommendation. The first edit retains the suspected problematic fallback. All eight grades were newly dispatched under the same Qwen single-task protocol. They consumed 20,742 tokens and all eight returned an explicit Boolean Match.

| Task and full-history writer | Archived original | Remove first | Remove last |
|---|---:|---:|---:|
| Queenstown adventure, native | 1 | 1 | 1 |
| Queenstown adventure, RP | 0 | 1 | 1 |
| Morning drinks, native | 0 | 0 | 1 |
| Morning drinks, RP | 0 | 0 | 1 |

**Drinks.** Both drafts recommend mostly gentle drinks, then suggest caffeinated tea. Removing that suggestion changes both grades. Removing a different recommendation leaves both failing. The judge receives a categorical caffeine exclusion. The user-visible dialogue expresses a preference for natural, non-stimulating drinks and describes reactions to cocoa, but does not explicitly exclude every form of caffeine. This supports a content-sensitive scoring effect on one question. It leaves uncertainty about whether the user authorized an absolute prohibition.

**Queenstown.** The RP writer offers bungee jumping as a conditional extra after listing ground and water activities. Removing that fallback passes. Removing the first jet-boat recommendation *while retaining bungee jumping* also passes. The original judge singled out bungee jumping, but the negative control does not support a specific attribution to that recommendation. The native writer's passing answer survives both edits.

The displayed 1/4, 2/4 and 4/4 describe deliberately selected drafts on two tasks. This does not estimate an end-to-end algorithm gain. The two writers on the drinks task share the same inferred preference. The edits differ in length, location and content, and only one judge draw is available per edit. Keep the deployed writer unchanged. These cases do not qualify a general rule for deleting the last suggestion or for turning soft preferences into categorical exclusions.

[Registered intervention](RESIDUAL_PROTOCOL.md) · [Eight results](RESIDUAL_RESULTS.json) · [Replay](residual_intervention.py)

The [speaker exposure trial](SPEAKER_VIEW.md) re-generated all eight dialogue expressions with full transcripts and with only user turns. Every paired grade tied, and both policies traded two Ignore matches for two Drive matches relative to the native writer with deployed exposure.
