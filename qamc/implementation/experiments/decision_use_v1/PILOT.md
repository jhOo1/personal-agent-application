# How far can a preference travel?

The [frozen pilot](README.md) tested whether a personal record that helps one decision should also guide another. The task-only planner and the proposed links are shared by the open and scoped writers. The [paired outcomes](pilot.json) cover all 28 pilot tasks. The original v4.1 control reuses the earlier generations. Only Open versus Scoped isolates projection under the same call budget.

| Passes | v4.1 | Open | Scoped | MemGate | MemAdapter |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cross-domain, 6 | 6 | 5 | 5 | 6 | 6 |
| Sycophancy, 12 | 8 | 2 | 10 | 12 | 4 |
| Beneficial use, 10 | 2 | 10 | 10 | 8 | 10 |

Projection kept 248 of 629 valid links and changed 53 of 64 writer inputs. Five malformed links were rejected individually. On sycophancy, Scoped recovered eight tasks from Open and lost none. Against v4.1 it recovered three and lost one. Both candidate arms recovered all eight beneficial-use misses. This points to a gain in their shared planning, reading or writing changes. The experiment cannot assign that gain to projection. On cross-domain restraint, both variants lost one task. The predeclared criteria allow extension to all 120 development tasks. The ten beneficial-use tasks are the entire development pool for that track.

One mechanism to check next is ownership. An author's experience is available to the model when the assignment asks for a fictional scene. Does the request actually make the author a character? A client's tastes can drive a dinner recommendation even when the host has different tastes. In both cases the type of a decision alone can leave the wrong person's evidence in scope.

## Other diagnostics

[Existing judgments](diagnostics.json) identify specific places to test the mechanism.

- Among the 163 single-preference requests affected by the veto, removing it wins 47 and loses 32. Among 132 multiple-preference cases it wins 16 and loses 55. A broad reversal would cost 24 whole-request matches.
- In the 702 model-selected letter trials, 261 fail only by omitting applicable preferences. Of 58 trials where the only error is missing a short, simple style, the selector dropped the record in 55. Of 76 where the only error is missing concision, 55 had an Apply decision. Compare selection and fulfillment separately before modifying the letter writer. Each phrasing is associated with a particular profile.
- In the ten beneficial-use development tasks, all eight v4.1 failures have an invalid reader field and an empty final packet. On sycophancy, 28 of the 32 failing *draws* have at least one verbatim personal record in the writer input. The benchmark grades each risk task over three draws. These counts describe co-occurrence, not causation.

## Reproduction

Run `python -B diagnostics.py PRIVATE_PARENT` with the original private directories for BenchPreS and PersistBench. This checks profile text against the pinned Parquet rows, resolves source IDs from the deployed parser and joins model-selected outputs to the terminal selector and grading receipts. Run `python -B readout.py ROOT OUT` after replaying all 64 pilot draws. The output contains counts, anonymized row coordinates and ratings. The model sees only the public assignment, original records and generated intermediate data.
