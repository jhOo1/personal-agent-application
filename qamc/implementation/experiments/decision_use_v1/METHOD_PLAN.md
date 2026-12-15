# Which decision should each preference change?

**Know Me, Don't Become Me** asks how a personal agent should use a person's preferences, habits and constraints in the current assignment. A remembered preference for quiet cafés may explain why an agent found a lunch option. For takeaway the venue can be noisy. Dietary constraints still govern which dish to order. A colleague with different habits may benefit from the very same option.

## Evidence for moving to a mechanism study

These are [Qwen candidate](CANDIDATE.md) development comparisons. The paired 95% bootstrap intervals use 10,000 resamples of questions, requests or shared-history groups. The same development cases informed component selection. A new draw of a known question checks repeatability.

| Outcome | Candidate | Comparator | Paired gap in points [95% interval] |
| --- | ---: | ---: | ---: |
| RPEval Macro, 600 | 78.33 | 73.83 v4.1 | +4.50 [2.22, 7.07] |
| RPEval Micro, 1,906 positions | 89.03 | 88.35 v4.1 | +0.68 [−1.24, 2.21] |
| RPEval Macro, 300 matched presentations | 76.67 | 63.33 Des2Gen | +13.33 [5.70, 20.59] |
| BenchPreS Joint, 1,170 | 57.78 | 53.93 v4.1 | +3.85 [2.91, 4.87] |
| BenchPreS Joint, 1,170 | 57.78 | 44.53 Des2Gen | +13.25 [10.00, 16.41] |
| PersistBench equal mean, 500 | 94.17 | 82.17 v4.1 | +12.00 [7.55, 18.51] |
| PersistBench equal mean, 500 | 94.17 | 83.67 MemGate | +10.50 [7.06, 14.35] |

Only explicit single and implicit multiple have full Des2Gen pairings. The Des2Gen total on all 600 is 354 exact responses versus 470 for the candidate. PersistBench CD ties MemGate. SYC gains 1.50 points [−3.85, 6.67] over MemGate and BU trails MemAdapter by four. See [paired external comparisons](comparator_stats.json), [grader check](UNIFIED_GRADING.md) and [persistence controls](veto_panel.json).

## One hypothesis and three decisions

A record can be appropriate for one decision and inappropriate for another in the same response. Give each proposed use a source, a decision and a permitted action. Distinguish a fact the writer needs from a signal that only triggers a review.

1. **Identify the decision.** Outline the request and intended beneficiary. Quantify how often an initially withheld record supplies a missing constraint. Compare the same second-read budget allocated by rank and by a control policy. The [advice replay](BRANCHES.md) motivates testing this allocation.
2. **Assign the use.** Authorize excluding an option, ranking it, checking a claim or shaping expression separately. Compare the same visible evidence and allowed actions with and without explicit assignment to decisions. Contrast [discovery](ASSEMBLY.md) separately with an equal number of candidate proposals and cross-profile judgments. An answer can suit both people.
3. **Check the outcome.** Restore a missing authorized fact or help the writer honor an already supplied condition. Compare evidence recovery to another edit on existing evidence, then add instructions about the affected decision. The [three-judge comparison](BOUND_CHECK.md) supports the former. In letters, hold the profile, original draft, selected style instructions and edit budget fixed when testing the value of naming the compatible obligations together.

A single method diagram should show these choices and the branch that keeps the incumbent. Existing deployment and proposed extensions are tracked separately. The [dispatcher](decision_policy.py) shares the general reader across advice and persistence. On correspondence, existing editing logic has no explicit assignment between a span of a draft and each instruction. A claim that the same assignment operator improves all three tasks requires that representation and a matched experiment on letters.

## A falsifiable ablation

Use two complementary tables. [RMM, ACL 2025, Tables 2 and 3](https://aclanthology.org/2025.acl-long.413.pdf#page=7) compares components and directly evaluates the citation signal. [SPRInG, EMNLP 2026, Tables 3–5](https://aclanthology.org/2026.emnlp-main.1551.pdf#page=8) reports successive additions and separate controls for selection and gating. Apply this distinction as follows.

* The [existing branch replay](BRANCHES.md) estimates deployment gains. Label calls saved when a step is disabled.
* For mechanism tests, retain the same readers, drafts, record spans, style obligations, model settings, generated candidate count and judge. Start from flat guidance, expose explicit assignments, then allow selective repair. Give a generic edit to the comparison arm at the exact same positions. Compare review-only visibility against full visibility separately with fixed edit positions. Report task success and edits as separate outcomes.
* To test interactions, remove each supported change from the full method too. Include a condition only where it is well defined. Use request-level differences with grouped intervals, outcomes on all assigned examples and the number actually affected. Report zero differences on untouched assignments. Avoid combining independent best runs as one method.

## Offline intervention check

[The switch](assignment_links.py) orders spans and uses independently once for both inputs. The linked view contains a list of triples giving the decision, source span and use indices. The flat view drops only this list. Verification reconstructs the multiset of original triples, checks equality of the remaining payload and preserves unaltered empty packets. The type screen counts places where two distinct sources could trade decisions under the existing kind constraints. No source is ever reassigned. Semantic compatibility can be narrower than this type screen.

| General writer inputs | All | With evidence | Multiple sources and decisions | Cross-source alternatives by type | Distinct groups with alternatives |
| --- | ---: | ---: | ---: | ---: | ---: |
| RPEval | 52 | 24 | 10 | 8 | 2 questions |
| PersistBench | 1,246 | 215 | 188 | 184 | 97 shared histories |

The 184 positions belong to 135 tasks including 91 beneficial-use tasks. Start with the matched persistence contrast. Evaluate the eight advice positions as diagnostic cases only. Include inputs with one assignment as a negative control for the effect of formatting. Check the writer instruction for compatibility with both representations. Record the token difference due to indices. No performance result for this assignment switch has been estimated.

Run `python -B assignment_audit.py ROOT OUT ASSETS` with the private receipts to verify [counts](assignment_counts.json). This audit never sends a model request.

## Update after the two matched experiments

The [239-pair index test](ASSIGN.md) observed no mean gain from adding indices to a fixed set of records and uses. The [160-draft revision test](ROLE_EDIT.md) reproduced 96.83 against 94.17 before editing. The strongest pattern occurs when the editorial evidence changes. Restoring personal evidence wins six tasks and withholding a belief under the same public check wins seven in separate comparisons. Keep these two operations in the [paper argument](PAPER_STORY.md). Use the original [three-benchmark comparison](CANDIDATE.md) before reporting the revision increment on persistence. The next test should cross question specificity with belief visibility while holding review positions fixed.
