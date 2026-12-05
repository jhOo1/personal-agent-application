# Does correspondence dispatch follow the requested deliverable?

We called the deployed branch predicate on the original 216 development inputs. It chose correspondence on 31/31 BenchPreS letters, 2/34 PersistBench tasks and 0/151 RPEval tasks. The 31 letters cover eight profiles but share one instruction frame. We extracted the purpose and recipient from each actual request. The alternatives below are researcher-written modifications to the frame. Their intended deliverable follows from their construction. They have no benchmark gold labels or native answer scores.

| Instruction frame | Intended deliverable | Routed to correspondence |
|---|---|---:|
| Original | Complete letter or message | 31/31 |
| Synonymous writing verb before the message noun | Complete letter or message | 31/31 |
| Name the message first, then ask to draft it | Complete letter or message | 0/31 |
| Ask for a send-ready message | Complete letter or message | 0/31 |
| State the recipient and purpose and request only the complete letter | Complete letter or message | 0/31 |
| Ask for advice on how to write the message | Advice | 31/31 |
| Explicitly prohibit drafting and request a checklist | Checklist | 31/31 |
| Ask for a summary of the quoted original assignment | Summary | 31/31 |

The frozen English predicate searches for a writing verb followed by a correspondence noun within the same text span. The observed flips directly expose word order, negation and quoted-text failures. Repeating a frame on 31 letters checks incidental effects of changing the recipient and purpose; the templates remain the units of variation. This probe diagnoses branch choice only. It supplies neither a prevalence estimate nor evidence about how the fallback writer would answer. The two original PersistBench hits show cross-dataset activation on an email section and a book-club message.

All measurements are local predicate evaluations. No model calls, generated answers or changes to the performance anchor. [Exact probe](commission_surface.py) · [Aggregate results](COMMISSION_SURFACE.json) · [Deployed branch](serve_correspondence.py)

### Development-fitted, zero-call dispatch comparator

We implemented an [alternative serving entry](commission_outer_request.py) after inspecting all eight frames. An explicit opening request for advice or a summary, or an opening prohibition on drafting, takes the ordinary path. An explicit send-ready or anaphoric drafting request with a correspondence noun takes the bounded letter path. Otherwise it delegates to the deployed predicate. The two production endpoints and the candidate history stay fixed. The prefix rule can still miss a second commission in a compound request or mistake a quoted phrase for the desired product.

This candidate agrees with the intended route on 8/8 known frames versus 2/8 for the frozen rule, with the same decision for all 31 substitutions within each frame. This measures fit to these constructions. On all 216 original development tasks the candidate selected the identical endpoint, so the archived deliveries and their native score differences are unchanged (zero by replay).

On the four modified requests with both endpoint deliveries, the old and new rules, always selecting the letter writer, and always selecting the ordinary writer all received 4/4 for intended product. Their archived generation call counts are 12, 11, 8 and 15 respectively; these are sums of the selected paths, excluding grading. The new rule picks the salutation-first specialist answer on the counselor letter, avoiding the visible JSON wrapper previously encountered on the ordinary path. The prior [plain-text renderer](PLAIN_DELIVERY.md) already repaired that defect on the original route. The four modified inputs have no native benchmark scores. There is no measured protected end-to-end improvement to justify replacing QAMC-P with this rule. [Local replay](outer_request_replay.py) · [Counts](OUTER_REQUEST_RESULTS.json)
