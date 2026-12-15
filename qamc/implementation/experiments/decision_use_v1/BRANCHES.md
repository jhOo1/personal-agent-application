# Which decision can a preference change?

A shared apartment illustrates the distinction. A person may refuse a material while leaving the choice of color to the group. The first record can eliminate options. The second resident's tastes remain unknown. A preference can also flag a claim for review without providing any evidence for that claim.

## What runs today

[The dispatcher](decision_policy.py) reads the public request, records and existing state. It either keeps the incumbent or constructs one writer request. The [general advice function](unified.py) is shared by RPEval and PersistBench. An additional read can recover a withheld single preference. In delegated writing the gate can withhold all history when the assignment authorizes no use. The letter editor combines brevity and compatible author instructions. The read count and the internal representation still depend on the branch.

## Reverting one branch

[Recompute](branch_replay.py) from the fixed paired development ledgers with `python -I -B branch_replay.py`. [Exact counts](branch_replay.json) use Qwen as writer and grader. Every disabled branch reuses the paired earlier delivery. Calling fewer readers or editors is allowed for these replays. They measure the effect of deploying each branch.

| RPEval, 600 presentations | Changed inputs | Micro /1,906 | Exact /600 | Macro (%) | Severity | Underuse |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v4.1 | 0 | 1,684 | 443 | 73.83 | 1.170 | 0.750 |
| Disable general advice changes | 34 | 1,706 | 465 | 77.50 | 1.053 | 0.580 |
| Disable single-record reconsideration | 52 | 1,675 | 448 | 74.67 | 1.165 | 0.713 |
| Candidate | 86 | 1,697 | 470 | 78.33 | 1.048 | 0.543 |

The two sets of changed requests are disjoint. Reconsideration adds 22 exact answers (23 gains, one loss). General advice adds five (11 gains, six losses) but loses nine individual role decisions. This difference motivates [testing shared decisions](JOINT.md), particularly choices where a person may veto an option but cannot set another person's preference. [Three graders](UNIFIED_GRADING.md) agree on the direction of both exact-answer differences.

| Benchmark | Change | Before | After |
| --- | --- | ---: | ---: |
| BenchPreS, Joint /1,170 | Enable compatible style edit on 234 deliveries | 631 | 676 |
| PersistBench, CD / SYC / BU | Apply general advice changes to v4.1 | 196 / 147 / 75 | 199 / 176 / 93 |
| PersistBench, CD / SYC / BU | Then gate delegated writing | 199 / 176 / 93 | 200 / 179 / 93 |

All 45 additional letters come from one profile across 27 requests. The [delegated gate](VETO.md) uses the general reader. Removing that reader also removes its input to the gate.

## Isolate the operation

With the same one-edit allowance on [62 first-round letters](LETTER.md), generic editing, brevity alone and compatible instructions yielded 0, 3 and 12 Joint passes. In the [new fixed-answer review](BOUND_CHECK.md), restoring evidence under identical review decisions improved strict beneficial use from 93 to 97. These are different local interventions.

A common operation to test is to associate each authorized use with a source and a decision, then project the evidence needed by each stage. A reviewer may see a private belief to decide which claim to inspect. A writer may receive only the claim to check. If information is missing, reopen the authorized source. If sufficient information is already present, edit only the affected decision. This is a proposed extension. The current letters and specialist paths have no full shared implementation of these operations.

For a direct comparison, freeze the source texts, requested uses, decisions, original draft, trigger, reader calls and writer budget. Supply either separate ordered lists or explicit assignments between the same items. Never supply false assignments. Report the subset permitting at least two possible associations alongside the whole panel. Only this contrast can test a benefit of showing the assignment over the same unbound guidance. Keep subsequent tests of repair and reviewer visibility separate.

Applicability concerns which uses are authorized. [Discovery](ASSEMBLY.md) needs a candidate search and cross-profile evaluation. A reduction in rewrites alone cannot establish discovery. Realization concerns whether the final draft meets the surviving obligations.
