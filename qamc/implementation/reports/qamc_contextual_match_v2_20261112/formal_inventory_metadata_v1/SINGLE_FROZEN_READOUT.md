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
