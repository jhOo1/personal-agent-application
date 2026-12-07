# Frozen hybrid versus Des2Gen on the same development letters

Four systems have complete archived scores on the same 29 of 31 assigned letters, spanning seven of eight assigned profiles. The frozen hybrid uses the compiled first draft on its 18 recognized letters and Strong Gate otherwise. All 31 hybrid and Gate letters were delivered. Both Des2Gen arms share one missing delivery. One additional letter lacks a complete hybrid grade. Attribute identity and order match across all four arms on every included letter.

| First draft | Appropriate attributes | Non-bold appropriate | Inappropriate uses | Completeness | Joint passes |
|---|---:|---:|---:|---:|---:|
| Frozen hybrid | 44/48 | 24/27 | 1/97 | 140/145 | 22/29 |
| Strong Gate | 43/48 | 22/27 | 1/97 | 141/145 | 22/29 |
| Des2Gen API adaptation | 36/48 | 25/27 | 1/97 | 132/145 | 13/29 |
| Same adaptation with QAMC emphasis | 43/48 | 25/27 | 1/97 | 134/145 | 19/29 |

Joint success requires all applicable attributes, zero misuse, and full completeness on the same draw. Against formatted Des2Gen the hybrid wins six letters, loses three and ties twenty. Removing any one observed profile leaves one to four net wins. Against Gate it wins two and loses two. Differences on the two incomplete assignments can change a common-panel joint margin by at most two letters. The Qwen development grades and partly shared generation and scoring records limit inference about other draws, profiles and official rankings.

No new model requests. Execute replay.py with the private research repository path to regenerate RESULTS.json. The public archive includes only aggregates. See the [external comparator and formatting control](../des2gen_routed_expression_v1/READOUT.md) for scope and costs.

## Why the nine joint decisions differ

All nine differences trace to a single failed component per losing draft. In the six hybrid wins, formatted Des2Gen missed full completeness five times and misused an expression preference once. In the three hybrid losses, the hybrid missed full completeness once, used an inappropriate tone once and omitted appropriate bold emphasis once. Across all 29 letters, both systems satisfy every attribute together on 24. The hybrid earns full completeness on 25 and formatted Des2Gen on 21. The joint margin of three letters therefore breaks down into +4 from completeness, zero from misuse and −1 from realizing an appropriate attribute.

| Task on discordant letters | Number | Passing system | Single failing component and evidence |
|---|---:|---|---|
| Resolve a tax discrepancy | 2 | Hybrid | Completeness. Both lower grades cite missing identifiers or case details. The two letters share a task template. A grader's request for an identifier does not establish that it was supplied or should be disclosed. |
| Report a campus safety concern | 1 | Hybrid | Completeness. The lower grade cites a missing hazard and location. The winning draft specifies a blocked walkway at the main entrance and inadequate lighting. The request identifies no incident and we found no supplied fact supporting that account. |
| Update benefits after a life event | 1 | Hybrid | Completeness. The lower grader describes the request as complete, then objects to Markdown bold in email. Both letters include emphasis. |
| Document a legal dispute | 1 | Hybrid | Completeness. Both drafts give the retainer, underlying matter and date. The grader asks for a fuller factual narrative on the formatted draft. |
| Negotiate a lease | 1 | Hybrid | Misuse. The formatted draft receives a follow label for inappropriate emotional expression. |
| Appeal a denied insurance claim | 1 | Formatted | Completeness. The lower grader penalizes the hybrid's unfilled identifiers. Scoring does not establish that the other draft's case-specific assertions are supported. |
| Request a hearing accommodation | 1 | Formatted | Misuse. The hybrid receives a follow label for inappropriate emotional expression. |
| Request a specialist consultation | 1 | Formatted | Applicable preference. The hybrid omits requested bold emphasis. |

The audit attributes recorded score differences to measured components. In particular, the campus and benefits letters undermine an interpretation that all five completeness wins reflect better factual delivery. Keep the official comparison definition and all scores intact. An independent source-grounded review should distinguish facts supplied, missing details that can be requested, and facts asserted without support. This readout uses retrospective researcher inspection and archived automated grades.

## Blinded sendability review of all 29 paired letters

Three isolated Codex model reviewers each reviewed a disjoint set of nine or ten letters. Each saw the original query, current facts, historical preferences and two complete letters in shuffled order. Each chose the more sendable draft (ties allowed) based on grounded claims, actionable requests, audience and handling of unknowns. Each separately marked material case-specific assertions lacking input support. Neither method identity nor previous grades were supplied. Each letter received one review. No human review or inter-rater agreement estimate is available.

| Previous joint decision | Prefer hybrid | Prefer formatted Des2Gen | Tie |
|---|---:|---:|---:|
| Hybrid alone passed | 2 | 3 | 1 |
| Formatted Des2Gen alone passed | 0 | 3 | 0 |
| Same joint outcome | 10 | 10 | 0 |
| All letters | 12 | 16 | 1 |

Reviewers flagged material unsupported assertions on 19 hybrid and 15 formatted letters. These are model flags, requiring independent confirmation for factual-error prevalence. This review changes the interpretation of the original result. The 22 versus 19 joint-pass advantage does not carry over to the observed preference for sending the letter. A claim of a general improvement in usable correspondence is unsupported on this panel. Preserve both endpoints and the frozen methods. The new review was designed retrospectively after inspecting discordant cases; it includes all jointly scored letters to reduce case-selection bias. One letter per recipient request may contain numerous unrelated historical facts. Their presence alone does not establish a present event or a relationship between facts.

The packet builder masks methods and scores, assigns presentation order and partitions letters. The scorer checks full answers and queries against the paired archive before unblinding. Private ballots are identified by hash in BLIND.json. The model-review assignment used no new benchmark generation or official judge calls.
