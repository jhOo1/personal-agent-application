# NLSI development study for executable memory conditions

This auxiliary study measures whether programmatic application of standing-instruction conditions improves the exact action delivered. RPEval, BenchPreS and PersistBench remain the main evaluations. The study uses NLSI public validation only. The 24 dialogue groups include six declared behavioral witnesses and 18 hash-selected groups across the published task categories. The six witnesses informed the design. Results on the other groups are reported separately as development evidence. Only original dialogue, complete original standing instructions and the author action schema enter the model arms. Reference calls and analysis labels are joined offline after settlement. Neither a QAMC sealed set nor NLSI test participates.

## Mechanism and controls

A task-only compiler produces requested open actions, current explicit values and resolved actions. A separate history-only compiler produces guarded effects for all standing instructions, with exact source quotes or an unresolved marker. Neither compiler sees the other compiler's inputs. The program checks source anchors, fields and structure. The anchors establish text identity. The models still decide whether their structured representations are faithful.

The solver applies guards to current action and slot state, rebuilds state from current requirements each round, and renders predicted calls once stable. Exact current values and explicit don't-care win over historical defaults. A missing value indicated by a question mark can be filled by an active rule and cannot itself satisfy a presence guard. Only a schema-supported rule can activate another action or propagate an available value. More specific guards take precedence only when they strictly imply weaker guards. Incomparable conflicts are unresolved. A single alternative axis is evaluated in separate branches. Multi-axis, nested alternatives and cyclic resolution are recorded as failures of the representation or solver. The solver emits predictions for offline scoring. It makes no external tool calls.

| Arm | Model calls per eligible case | Submission |
|---|---:|---|
| DIRECT | 1 | Pinned author instruction and schema, full profile in JSON, explicit call-only output |
| DIRECT-2 | 2 | Unrestricted plan followed by call emission using the same dialogue and full profile |
| RULE-FREE | 3 | The two compilers plus unrestricted call emission using both compiler returns and the full original evidence |
| RULE-SOLVE | 2 | The same two compilers followed by program closure and schema rendering |
| RULE-ONE-PASS | 2 shared | The same two compilers and one program round |

The two-call comparison tests the end-to-end pipeline at the same request count. RULE-FREE sees the same compiled evidence plus original inputs and uses an extra model call. It is an information-matched, higher-budget check. All arms use the same Qwen route, token cap and temperature. Record actual input and output usage rather than equating call counts with identical cost. DIRECT uses the author template with a project transport wrapper. Exact reproduction of TAPS's selected-instruction and logprob-dependent setting is outside this trial.

## Frozen evaluation and stopping

Primary comparison is symmetric exact action, argument and value multiset agreement on paired valid outputs. Keep literal any, normalize case and whitespace consistently, and count missing, extra and duplicate calls. Also report pinned author NLSI strict slot equality with call count and TAPS slot-set exact/F1 as separate protocols. No score is used to select or edit a prediction. Report each arm against the 24 assigned tasks with availability, observed successes and best/worst missing bounds. Report witnessed and nonwitnessed source groups, previously resolved actions, the no-applicable-instruction stratum, current-value overrides and multiple calls. Program failures, output-format failures and indeterminate transport remain distinct. The one-round ablation uses the shared compilation and zero additional requests.

Advance an execution mechanism only if RULE-SOLVE beats DIRECT-2 on paired symmetric exact accuracy, shows attributable gains on at least two independent groups, and does not systematically add improper historical effects on the no-applicable-instruction group. Check whether RULE-FREE can explain the observed gains from the representation alone, and whether one round can explain them without closure. The six design witnesses support mechanism checks and the other groups support a separate exploratory comparison. This is a development panel.

At most 96 initial requests and 48 dependent requests. Unavailable prerequisites suppress dependent requests. The existing journal prohibits sending any previously attempted request again. Stop on settlement with no panel expansion, prompt changes or score-based retries. Record requests, failures, tokens, and recovery state. Author reference data and model traces remain local.
