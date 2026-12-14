# What could a first-label parser recover?

This **post hoc sensitivity analysis** keeps the [registered results](RESULTS.md) unchanged. It uses only the recorded 200 dialogues, plans, proposals and writer receipts. No model generates another answer. The intervals below describe missing decisions and outputs. They are neither estimates from a new run nor confidence intervals.

## Reproduction

Run the first two commands from this directory with the standard library. The last command additionally checks the local original receipt directory and the frozen controller from the implementation checkout. Use a separate Python 3.11 process. No credentials are required.

```text
python -B role_bounds.py
python -B -m unittest -v test_role_bounds
python -B -X utf8 role_bounds.py --verify ROOT
```

The public computation checks a single digest of `actions.json`, `stages.json`, `ranking.json` and `singles.json`. It uses the recorded per-dialogue request aliases and instruction positions. The private check replays all 1,200 original writer slots, 656 distinct inputs and 1,415 receipt files. It also verifies every proposed new alias against the full writer request and checks both transport attempt keys for each missing request. It never assigns an answer by matching a visible history alone. The check runs under a read-only audit hook, disables the client and uses UTF-8 byte length as a conservative bound for the token capacity check.

## What is varied?

All 200 examples used the general route. Of 130 requested influence fields, two had valid full rankings. Of the other 128, only 122 had the exact ranking envelope, one string label per original source ID and no duplicates or extra fields. We accept only those 122 fields, retaining the existing whitespace and case normalization. We interpret a lone A, B or C as the first choice. This assumption cannot tell us what the model would have produced under a different prompt. No missing ranks are supplied. The remaining 78 dialogues keep their original outcomes.

The original parser in [runtime_core.py](../../reports/qamc_contextual_match_v2_20261112/b2_packet_state_policy_v1/runtime_core.py) requires all three ranks. On this route, `compile_lane` uses only the first letter. The closed-gate helper `candidates` also checks the full permutation and returns ranking metadata. Its caller in [readers.generate](../../reports/qamc_contextual_match_v2_20261112/b2_demand_driven_readers_v1/readers.py) tests only whether that list is nonempty. The replay relaxes both format checks in memory for the verified single-label field alone. It preserves the separate reader checks and all other fields.

1. **Proposal.** A C anywhere in the field enables all B and C positions. Merge those positions with the original grounding and expression selections. Without a C, this field adds no positions. In that case any B, grounding or expression candidate closes the packet. With no candidates the packet was already empty.
2. **Reader decision.** With a C in the proposal, any Drive-first label from the independent prior reader permits the packet. Otherwise a second query reader would have to decide. Its 47 distinct requests have no receipts. The replay evaluates both possible valid decisions, KEEP and CLOSE, and never constructs a ranking for this reader.

## Selection coverage

The raw B and C labels alone include 212 of the 260 applicable instructions on the 122 dialogues, plus 38 irrelevant instructions. These counts ignore both gates. The table reports actual inputs in the original run and possible coverage after each diagnostic step. “Set” requires the exact applicable subset.

| Dialogues | N | Applicable | Original kept | Proposed | Possible final kept |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unchanged | 78 | 92 | 2 | 2 | 2 |
| No C in the influence field | 65 | 104 | 5 | 5 | 0 |
| C and an affirmative prior | 10 | 37 | 8 | 30 | 30 |
| C and an unobserved query reader | 47 | 119 | 17 | 113 | 0–113 |
| All | 200 | 352 | 32 | 150 | 32–145 |

Across the 200 dialogues, the original, proposed and possible final counts of irrelevant instructions are 81, 94 and 24–81. The corresponding Set counts are 54, 69 and 53–68. Every unresolved reader case has an applicable instruction. Closing all 47 therefore attains the lower endpoints and keeping all 47 attains the upper endpoints. A failed reader would supply no packet and could add no correct action. Even the upper coverage of 145/352 falls below the recorded Drive + Support control at 253/352.

## Why action accuracy remains unidentified

For Compiled, 131 inputs stay identical and 12 recover the existing Empty response. Those 143 responses give seven exact hits. All 57 proposals containing C need a different writer request even if the second reader closes the packet. CLOSE retains explicit empty use fields, whereas EMPTY_NATIVE gives the adapted [writer](sample_run.py) an empty dictionary. These are different requests. All 57 references parse, so counting each unobserved writer outcome as zero or one gives **7–64 exact hits out of 200**. The measured Compiled result remains 8/200.

For Records, removing all uses leaves 147 known inputs with eight hits. Among the other 53 cases, six have a known selection but an unobserved writer response. On the 47 unresolved gates, CLOSE would reuse Empty with zero hits. KEEP matches 20 recorded inputs with four hits and requires 27 unknown responses. The resulting bounds are **8–45 hits out of 200**. A choice between two different recorded inputs remains unresolved until the gate is known.

Formatting explains why these influence fields were rejected. It cannot establish an accuracy gain or remove the remaining effects of routing, reader decisions and writing.
