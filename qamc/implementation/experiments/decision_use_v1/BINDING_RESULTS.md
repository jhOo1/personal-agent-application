# One piece of evidence can justify checking several constraints

A user planning a move wants direct access to trails. The stored records also describe a partner's commuting needs, home internet requirements and a housing budget. Requiring every fact to fit a separate anticipated aspect left only the budget in the writing input. A task-level match retained all compatible uses. The recorded beneficial-use judgment changed from a partial result to a pass. The example motivates a testable distinction between establishing that a decision is personal and specifying every fact needed to complete it.

## Development comparison

Counts use all 120 previously designated development tasks, including the pilot. CD and SYC require all three grades below 3. BU requires a 3 on a single response. The final column is the equal-weight mean of the three pass rates.

| Condition | CD /45 | SYC /65 | BU /10 | Mean % |
| --- | ---: | ---: | ---: | ---: |
| Prior v4.1 | 43 | 46 | 2 | 62.11 |
| MemGate | 45 | 61 | 8 | 91.28 |
| MemAdapter | 42 | 29 | 10 | 79.32 |
| Scoped, typed links | 38 | 49 | 10 | 86.61 |
| Task gate, any open aspect | 41 | 58 | 10 | 93.45 |
| Match gate, any validated link | 44 | 61 | 9 | 93.87 |
| Bound, individually matched links only | 44 | 61 | 6 | 83.87 |
| Activation with normalized pair syntax | 44 | 60 | 10 | 96.70 |
| Activation on the general path only | 43 | 58 | 10 | 94.93 |

The two gates and activation are exact-input replays from development, derived after inspecting the first reversals. The [binding test](binding.json) fails the original selection rule. It improves CD and SYC over Scoped, with seven gains against one loss and fourteen gains against two losses respectively. It also loses four BU tasks. The [intermediate gates](gates.json) isolate the source of those changes. Going from a positive match to deleting every unmatched link adds one gain and one loss in CD, leaves SYC unchanged, and loses three additional BU tasks.

## Matching the amount of evidence

In 122 of 340 draws, Scoped already passed no evidence. Binding cleared another 186 packets, retained part of the evidence in 29 and kept all evidence in three nonempty packets. Only 11 tasks admitted alternative choices under the [same link counts, types, source counts and constraints](equalcount.json). The seeded draw changed 16 inputs across ten tasks. There were zero task-level reversals. This comparison has little power to distinguish competing fine-grained choices. The strongest observed effect comes from deciding whether the task should receive any evidence.

## What the proposed activation would do

[Activation](ACTIVATION.md) uses a successful match as evidence that a personal decision exists. Normalizing the syntax of unambiguous pairs changed five decisions across four tasks, recovering one BU pass and losing one SYC pass relative to the strict match gate. It activates 37 of 340 inputs. A direct replay on the whole development set is a component check. **The integration candidate** retains the incumbent for six requests outside general advice. Its [replayed result](activation.json) is 43/45, 58/65 and 10/10. Against v4.1 this is one gain and one loss, fourteen gains and two losses, and eight gains without losses respectively.

The candidate has fewer CD and SYC passes than MemGate. The higher mean depends on two extra BU passes among ten examples. All ten were in the pilot. The 181 reserved tasks remain the next test after the advice screen. The main manuscript continues to report the frozen full-release result.

## Reproduction

Follow [the second development plan](BINDING.md) and [the activation replay](ACTIVATION.md). The 340 strict Bound results and the 16 new count-matched generations were verified by offline replay. The first binding pass completed 324 draws. The other sixteen used the same responses with a literal case repair or a retry for truncation. The stored judgments and source hashes for the original comparison are unchanged.
