# Executable memory conditions on NLSI public validation

Program closure improved exact action execution over one pass on four development groups. It did not establish a gain over the two-call model control, so this version does not advance. NLSI is an auxiliary action-execution diagnostic. The RPEval, BenchPreS, and PersistBench evaluation sets remain unchanged.

## Frozen comparison

The 24 groups consisted of six declared design witnesses and 18 hash-selected groups from the public validation split. The two compilers independently read the current task and the fixed standing instructions. The program applied their guarded effects to a shared action state until no further change. The shared-input one-pass control ran one program round. RULE-FREE reused both compiler returns and the original inputs for an unrestricted response. DIRECT and DIRECT-2 were the one- and two-call model controls. All model stages used `qwen3.8-flash`. The frozen panel and scoring rules are in [the protocol](PROTOCOL.md) and [the evaluator](evaluate.py).

| Arm | Available / 24 | Symmetric exact | Possible exact count including missing | NLSI strict exact | TAPS slot-set exact |
|---|---:|---:|---:|---:|---:|
| RULE-SOLVE | 15 | 5 | 5–14 | 4 | 5 |
| RULE-ONE-PASS | 15 | 1 | 1–10 | 1 | 6 |
| RULE-FREE | 5 | 4 | 4–23 | 3 | 4 |
| DIRECT | 6 | 2 | 2–20 | 2 | 2 |
| DIRECT-2 | 0 | unavailable | 0–24 | unavailable | unavailable |

Symmetric exact scoring requires equality of action, argument, and value multisets. The pinned NLSI and TAPS comparisons apply their own scoring rules. TAPS exact is a slot-set measure and can forgive extra calls, so it reverses the ordering of the two program variants here. The author scoring functions do not make this a reproduction of the corresponding systems.

RULE-SOLVE versus RULE-ONE-PASS was 5/15 versus 1/15, with four wins and zero losses. The design witnesses contributed one win on four shared valid outputs. The other groups contributed three wins on 11. On the five RULE-FREE pairs, closure scored 3/5 and free generation 4/5. On the six DIRECT pairs, closure scored 3/6 and DIRECT 2/6, with two wins and one loss. The primary two-call pair is unavailable because all DIRECT-2 outputs failed the frozen output contract.

## What changed in the action

- In public validation case `val_0141`, both program variants kept separate Southern and curry restaurant searches. A second rule round supplied the standing-instruction restaurant name for the Southern search alone. The one-pass result left it out. DIRECT and RULE-FREE also solved that case.
- Three hash-selected groups showed the same type of missing binding after one pass. Closure filled the provider name for a doctor search, the event name for a baseball search, and the shop name for a unisex salon search.
- Nine groups lacked a usable pair of compiler returns. The diagnostic found 11 missing reference calls across that subset. Among seven missing calls with usable compiler returns, five needed at least one literal absent from the representation. The other two passed only an over-approximation of literal availability. Closure cannot recover missing input bindings and available literals do not prove the corresponding rule is derivable. See [execution diagnostics](execution_diagnostics.py).

## Output availability and scoring sensitivity

A single-space action-symbol replay frozen before score inspection accepted one saved compiler return by resolving a spaced action name to its unique exact match in the author schema. It raised RULE-SOLVE availability to 16/24 and exact results to 6. The original results remain above. See [the symbol replay](SYMBOL_REPLAY.md).

A separate post-hoc [surface grammar replay](output_grammar_replay.py) accepted more already emitted model call strings using the same recognized actions and fields, including generic `Get` with an explicit domain and values that were left unquoted. The procedure did no semantic repair or completion. It scored each arm on its intersections with the original, strict RULE-SOLVE output.

| Control | Control available / 24 | Shared tasks with strict RULE-SOLVE | RULE-SOLVE exact | Control exact |
|---|---:|---:|---:|---:|
| DIRECT | 21 | 14 | 5 | 4 |
| DIRECT-2 | 16 | 11 | 4 | 4 |
| RULE-FREE | 13 | 13 | 4 | 8 |

Thus a reasonable representation sensitivity recovered an equal-call comparison, in which the observed exact counts tied. The higher-budget shared-input free control scored four more than closure on their intersection. These are post-hoc diagnostics on the available pairs. The frozen output contract and its missingness remain the primary analysis.

## Execution and disposition

The ledger recorded 135 requests, of which 134 returned successfully and one streaming request had unknown delivery and usage. The provider reported 972,306 tokens. Failed requests were not resent. The original frozen experiment is traceable to research commit `c757634bb9` and the scoring implementation to `1d5514afd8`. Model replies, reference rows, and the request ledger are held in the local run directory. No test split or QAMC sealed data entered the experiment.

Retain the four observed rule-closure repairs as evidence for explicitly bound action parameters. The experiment does not support replacing free generation or expanding this auxiliary benchmark.
