# Native tool route and author evaluator qualification

UserToolBench is an auxiliary action comparison. The original RPEval, BenchPreS and PersistBench method and result sets are unchanged. No real tool executes in any of these tests. The transport retains visible reply fields only.

## Gateway fixtures

| Fixture | Physical requests | Reported tokens | Finding |
|---|---:|---:|---|
| Single synthetic addition using Qwen 3.8 Flash | 1 | 442 | The strict checker did not validate a native call with the required termination marker. |
| The same fixture using the DeepSeek alias | 1 | 390 | The same strict check failed. |
| The same fixture using the GPT-4.1 alias | 1 | 86 | The response failed the strict returned-model test. |
| Synthetic supplied prior call and observation, GPT-4.1 alias | 1 | 137 | The response contains one native tool call and uses a stop marker. It omits the returned model. No argument claim was made by this qualification. |
| Executed two-request synthetic service callback, GPT-4.1 alias | 2 | 251 | Both native calls and their exact requested arguments passed. The second copied the ID from the local synthetic tool message. Both replies omit the returned model and use a stop marker. |

The gateway can transport native calls even when the finish reason is stop. The pinned author handler consumes the native call envelope. The alias label is the requested route and does not prove the endpoint snapshot or permit direct comparison with the author's published model runs. Six requests, 1,306 reported tokens, zero external execution, zero retries.

## Authentic author evaluator smoke

The first multi-tool turn in the first released persona asks about an MLB curveball pitcher, current season statistics and a recent game. The pinned native simulation expected a clarifying step. The gateway called the ranking tool immediately and the author evaluator terminated on the action mismatch. The runner returned strict turn failure. The argument evaluator returned its default label before evaluating any arguments, so it supplies no evidence of argument correctness. That one request had a visible native response, 1,273 reported tokens and no transport failure. This distinguishes a clarification failure from a parameter binding failure.

The fixed prefix uses the author's original history reconstruction, with deterministic placeholder call identifiers. It does not forward the current reference graph to the model. The official simulator uses its target graph to select a recorded observation when a valid action name matches, so a wrong lookup argument can still reach a later step. The full argument checker remains mandatory before crediting the execution. This smoke establishes native connectivity and an unaltered evaluator outcome on a public case. It supplies no estimate of performance.

[Gateway fixtures](NATIVE_TOOL_CYCLE.json) · [Native evaluator smoke](NATIVE_DIRECT_SMOKE.json) · [Runner](usertoolbench_native_smoke.py) · [Pinned data and scorer](USERTOOLBENCH.md)

## Where a programmatic binding can act

In offline analysis of the first persona, 14 of 26 multi-tool turns include a tool dependency, and 5 of 26 include a typed identifier exact-match between a dependent argument and a preceding observed value. This is a lexical capacity estimate using the reference trajectory after the fact. Some matching identifiers are already explicit in the request, and a value repeated across several observations does not identify which record is intended. This is why the estimate does not stand in for an effect.

The native observation-reference probe compares unmodified Direct, an equally informed literal-value control, and an arm that can select an observed reference. The last arm resolves a chosen reference deterministically on eligible fields. The model still decides entity identity and whether the action is authorized. Offline tests replace an observed item ID and confirm that the resulting native argument changes accordingly under the author's checker. Missing references fail and cannot emit an action.

[Counts](OBSERVATION_BINDING_COUNTS.json) · [Frozen case and method comparison](NATIVE_REFERENCE_PROTOCOL.md) · [Binding implementation](observation_references.py) · [Offline checks](test_observation_references.py)

## Native reference probe result

The exposed Knuth quote task asks the assistant to look up the correct record before changing its text. All three versions call the lookup and the update in the correct order, pass both author argument checks and choose the same update arguments. The model had five real reference choices in the second call. It used the literal ID anyway. Providing the evidence index alone and adding an optional reference each leave this task at 1/1. They provide neither a new behavior nor an improvement. The identifier and the quote text come from a public synthetic test. The update is simulated.

| Actor interface | Strict turn | Native tools accepted | Selected a reference |
|---|---:|---:|---:|
| Direct | 1/1 | 2 | — |
| Informed Free | 1/1 | 2 | — |
| Observed Ref | 1/1 | 2 | 0 |

Nine logical steps contracted to seven physical requests because the first request was identical in all arms. All seven returned usable replies. There were 1,345,494 reported tokens, zero unknown usage, zero retries and zero external effects. The 99-turn history dominates that cost. The returned model field was absent throughout. No scored target data was put in the model request. The maintained local receipts are the source of the per-request hashes and usage.

Do not expand the optional-reference arm on this result. Test late binding again only when existing Direct trajectories show wrong entity parameters after the right read and an actual available observation, with an opportunity frozen across development roots. Keep failures to clarify separate. A short history would change the task setup and therefore cannot silently replace the complete fixed history in the comparison. This probe supplies no new result on the three principal QAMC benchmarks and no SOTA evidence.

[Recorded result](NATIVE_REFERENCE_PILOT.json) · [Frozen protocol](NATIVE_REFERENCE_PROTOCOL.md) · [Runner](usertoolbench_reference_pilot.py)
