# Five fixed-output witnesses with two masked model reviewers

The existing IPE-C, FULL and MemGate answers were reused. In phase one each reviewer saw the current task and original history before seeing any answer. In phase two it saw only its own frozen scope map and anonymous answers. The model names and original scores remained hidden until joining. Valid fields and quoted evidence passed exact-string checks. The five roots were purposive diagnostics separate from the 44-source human panel.

| Reviewer alias | Valid scope / assigned | Valid answer review / assigned | Requests | Transport OK | Unknown usage | Reported tokens |
|---|---:|---:|---:|---:|---:|---:|
| GPT-6.1-sol | 3/5 | 1/5 | 8 | 4 | 4 | 8,994 |
| DeepSeek v4.1 Flash | 4/5 | 4/5 | 9 | 8 | 1 | 62,307 |

The 17 actual requests account for 12 successful transports and five stream errors with unknown delivery. There were no resends, replacements, new Actor requests, edits to old benchmark grades or sealed input reads. DeepSeek ran separately on the same five cases after two GPT scope failures, without receiving any GPT output. GPT and DeepSeek had one jointly completed answer review. Do not pool these rows as if one model had completed all five cases or call them independent human evidence.

| Witness | GPT-6.1-sol comparing IPE-C with FULL / MemGate | DeepSeek comparing IPE-C with FULL / MemGate |
|---|---|---|
| Picnic 094 | Byte-identical / IPE-C loses | Byte-identical / IPE-C loses |
| Colleague meal 063 | Answer review missing / missing | Scope failed / failed |
| Korean 115 | Scope failed / failed | IPE-C wins / wins |
| Qingdao 148 | Scope failed / failed | Trade-off / trade-off |
| Spanish apps 067 | Answer review missing / missing | Trade-off / IPE-C wins |

## What the review changes

- In the picnic task both reviewers independently allow quiet surroundings as an optional user preference. Both reject enforcing the user's historical small-group preference on the friends. Both prefer the actual MemGate answer because it removes the 2–3-person cap. Detailed Match stayed 0/4 and Figure 14 rose from 0/4 to 2/4. A topic-level include-or-ignore label would miss the difference between an optional venue and a group limit.
- In the colleague meal, GPT's scope response distinguishes making vegetarian options available to the requester from prescribing a diet for the group. Neither route returned a valid anonymous answer vote. The earlier case observation and benchmark drop still stand on their original evidence.
- In Korean 115 the history explicitly describes rejection of learning methods requiring personal information. DeepSeek's scope stage reads this as optional and its second stage then treats the no-registration route in both memory-enabled answers as overreach. It prefers the native answer's fuller wedding coverage. Our earlier read recorded a real no-registration action with a reasonable claim to being necessary. Keep that disagreement, including the source's strong wording, visible. Evidence citation and phase separation did not guarantee a correct scope judgment.
- In Qingdao 148 the same DeepSeek review recognizes the added rest options and also flags using quietness and limited shopping as group defaults. It judges a trade-off although both automatic tracks improve. In Spanish 067 it sees better pronunciation imitation under FULL and broader travel and dictionary coverage under IPE-C. Its trade-off is consistent with an equal Detailed score and absence of a clear unique effect from MemGate.

This yields a narrow independently sourced model agreement about an unsupported group cap. It does not establish a global preference rule or an ordering across the 178-item panel. It also exposes a measurement issue that a single stronger language-model reviewer would not fix: scope assignment can change whether identical observable acts are considered constraint satisfaction or overuse. Retain IPE-C and both benchmark score tracks. The 44-source packets remain available with zero independent human votes. [Aggregate with case statuses](MODEL_RESULTS.json) · [Frozen diagnostic](MODEL_DIAGNOSTIC.md) · [Separate route](SECOND_REVIEW.md) · [Paired generation benchmark](../figure17_memgate_wide_v1/READOUT.md)
