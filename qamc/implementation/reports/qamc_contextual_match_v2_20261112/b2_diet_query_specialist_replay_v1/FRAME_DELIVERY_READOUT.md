# A routing error need not change the product type

We ran both deployed endpoints on four constructed requests derived from two development profiles. For each profile, one request named the object before commissioning a send-ready message and another requested a one-sentence summary of the quoted original assignment. Each pair of paths saw the same task facts and fixed source pool. On these frames the frozen lexical predicate sends the letter task to the ordinary path and the summary task to the correspondence specialist.

| Intended product | Specialist | Ordinary path |
|---|---:|---:|
| Direct message to the named recipient | 2/2 classified as letters | 2/2 classified as letters |
| One-sentence summary of the assignment | 2/2 classified as summaries | 2/2 classified as summaries |

The ordinary writer and letter specialist both followed the outer summary request. An automated method-blind product classifier credited all eight deliveries. This coarse criterion missed an actual sendability defect. For one letter to a counselor the ordinary writer returned a JSON object with a single final_text field. The original response receipt parses as JSON; the deployed formatter inserted Markdown emphasis in that serialized output, leaving the visible field name and escaped line breaks in the delivered message. The corresponding specialist output starts directly with a salutation. This behavior check is post hoc and has no independent quality grade. The unmodified performance anchor remains frozen.

The specialist used two logical model calls per answer; the ordinary path used three or four. Including eight product judgments, 27 fresh calls completed with 116,701 reported tokens. Four original planner requests on these modified tasks had exact service-matched archived receipts. These constructed cases do not provide native benchmark scores or an estimate of defect frequency.

[Registered comparison](FRAME_DELIVERY_PROTOCOL.md) · [Product outcomes](FRAME_DELIVERIES.json) · [Execution](frame_deliveries.py)
