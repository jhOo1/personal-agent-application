# Executable argument eligibility

This is a zero-inference audit of a separate synthetic execution setting. It asks whether a memory mechanism can materially bind a task argument instead of passing another natural-language instruction to a free-text writer. The original RPEval, BenchPreS, and PersistBench protocols and allocations remain unchanged. [UserToolBench paper](https://arxiv.org/html/2608.10042) · [Author code](https://github.com/xxy212/UserToolBench/tree/509387dfd8c69ca18672041636b9ced01b0077c3) · [Data revision](https://huggingface.co/datasets/XuexiongYin/UserToolBench/tree/a5d5bb4f15b931410fffce7334ecdd062436545d)

We loaded all ten released persona files through the author topic builder with its seed 42, reproducing 300 topics and 1,065 total turns. The released task types are 265 Single-Tool, 256 Multi-Tool, 278 Clarify and 266 Chat. The authored action graphs contain 1,842 ordinary tool actions. Forty-nine fail the author's standalone schema check on their own arguments. Keep those failures separate. This is a call-schema audit, not a reconstruction of the author's model performance or end-to-end success.

## Is there actual binding surface?

For schema-valid references, inspect top-level exact string values at the argument level. This diagnostic uses the author answer as the value to search for and has no role in model inference. Use current and earlier user requests; require a visibly exact phrase, a scoped source ID and an admissible literal. Values below three characters, empty values, contact-like values and untyped inputs are outside this literal screen. Do not treat a missing match as proof that an argument is unrecoverable.

| Condition | Argument count |
|---|---:|
| String arguments covered by the conservative literal screen | 1,428 |
| Exact phrase already in current request | 657 |
| Current request lacks the phrase, but an earlier cross-topic user request includes it | 28 |
| Earlier same-topic user request includes it, with no current or cross-topic match | 37 |
| No exact literal found in those user requests | 706 |

The 28 cross-topic hits cover 23 turns, 19 topic groups, eight personas and 20 tool schemas. A shared string can reflect coincidence or an old setting. It does not establish that the historical text is the applicable authority. Among the 706 no-user-request-literal values, 12 have a matching prior simulated clarification reply and 200 have a matching earlier tool observation. These two counts can overlap. Current and future answers, current reference graph parameters and current simulated observations did not enter the available evidence. Earlier reference tool-call arguments were also excluded. The author's native evaluator replays historical reference paths, so these are recorded benchmark channels, not a claim of real collected tool observations.

There are two useful negative controls. First, 657 exact current values must not be overridden by a historical pointer. Second, 202 turns have at least one authored clarification action; applying default values from a past dialogue can silently change those tasks. The benchmark's inference code can consume a prerecorded clarification response when the graph expects a question and a model emits nonempty text without a tool call. Such a response does not prove the system asked for the right parameter. A later experiment must score an actual question targeting an unresolved parameter separately. The 278 task-type count and 202 turns with clarification actions describe different release fields.

## Executable operation and first comparison

The evidence-slot compiler takes a typed source and character range. It derives a supported scalar string or whole integer from the original observed bytes, validates its type and checks enumeration or integer bounds. No model-written value can override the bound result. The synthetic fixture passed the author's schema and reference check. Substring-only integer and invalid enumeration proposals were rejected. This establishes real execution semantics for the limited typed interface. It does not certify that a cited value is relevant, current or authorized. There are no exact-pointer counts for integers in the string-only inventory.

The live comparison would compare same-model direct action with the same writer given evidence-reference instructions and with program-bound slots. The history, current requirements, allowed tools, ability to ask, and evaluation would be shared. A free proposal without applicable evidence remains available for ordinary well-grounded actions. In the bound branch a disputed historical transfer does not execute by default. Current explicit values override older candidates. The experiment must show change in actual argument values and correct targeted clarification, with tests against wrongful defaults and missing content. Neither the exact substring answer search nor the author's labels enter the model request. A native claim would require the original function-call protocol, graph order and task completion criteria. Prompting for JSON with tools rendered as text would be a separate adaptation.

The available evidence supports a narrow executable argument qualification, especially for slots traceable to earlier tool observations. It does not justify replacing a benchmark or using the synthetic observations as real user responses. No new API requests, remote actions, score changes or sealed access occurred.

To reproduce, pass the pinned dataset directory and author utb/evaluation directory to inventory_slots.py. File hashes and exact aggregate counts are in COUNTS.json. Only aggregate evidence and source code are published.
