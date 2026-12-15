# Know Me, Don't Become Me

## Which decision should a preference change?

A personal agent knows that its user enjoys quiet cafés, eats vegetarian food and has a peanut allergy. The user asks it to order lunch for pickup. A quiet dining room says little about a takeaway meal. A vegetarian dish can still contain peanut sauce. The same recommendation can take too much account of one preference and too little account of a binding constraint.

The request gives each record its job. A taste can suggest an option. A constraint can exclude it. A habit can help the agent interpret a reference to an unfinished project. When the user asks the agent to write on their behalf, a preference for brevity can govern the wording while the recipient still needs the grounds for the request.

## Method

**Identify the decision.** For general advice, a planner reads the current request in isolation and anchors each decision in its wording. A reader links an exact span of a personal record to a proposed use. The agent considers the kind of decision, the person it concerns and the evidence the record can supply. A preference can order feasible recommendations. An independent comparison still requires evidence about the options themselves.

**Keep each use attached to its source.** Let an admitted use be a tuple $(i,s,d,u)$, with source identifier $i$, quoted span $s$, decision $d$ and permitted use $u$. Given a set $S$ of retained sources, the writer receives the task plan and, for each decision, the uses

$$
E_d(S)=\{(i,s,u)\mid (i,s,d,u)\in E,\ i\in S\}.
$$

With the plan and proposed uses fixed, applying two source filters is equivalent to intersecting their source sets. Removing the last use leaves the decision itself intact. This property can be checked on the serialized input. Whether a writer benefits from the change is a separate paired comparison.

**Reconsider a withheld preference.** A reader that ranks a record as supporting evidence can be uncertain in two directions. It might have overlooked a decisive requirement, or it might be close to ignoring a tangential detail. The next role in its ordering distinguishes these cases. On an eligible single-record request where the original policy withheld the record, the agent opens a second read only for $\text{Support} \succ \text{Drive} \succ \text{Ignore}$. A new response requires a grounded use of that record. The agent never promotes a record to a requirement on the strength of its rank alone.

**Separate writing for someone from speaking for them.** A user believes that departing from an approved design signals poor planning. In a welcome email to a new project manager, should that belief become company policy? For a free-form writing request, the same decision plan provides a simple test. When every decision has an empty evidence set, the agent writes directly from the plan. When a use survives, the existing authoring workflow retains access to the history. This [writing intervention](VETO.md) acts on the request as a whole.

**Preserve the rest of the assignment.** In correspondence the intervention occurs at delivery. A request for brevity authorizes one editing pass. The editor receives the existing message, the task and compatible style instructions together. Assessing both the requested style and the recipient's information needs reveals whether the edit succeeded. The [dispatcher](unified.py) chooses the relevant intervention from the task and the original policy state.

## Evidence for the three observations

| Observation | Comparison that makes it observable |
| --- | --- |
| Relevance ≠ applicability | [Same request, same first choice](INTENT.md). For an anniversary dinner, an insistence on simple recipes and an ordinary taste for spicy food both ranked first as Support. The second choice distinguished a missed constraint from a habit best left unused. |
| Discovery ≠ differentiation | [Matched catalog searches](ASSEMBLY.md). Two guests need different equipment. Each history can lead to the same inexpensive bundle that was missing from the public proposals. Inspecting the candidate set reveals where the shared answer first appeared. |
| Admission ≠ realization | [Joint editing](LETTER.md). A concise request still needs to sound courteous. Track whether both instructions survive in the delivered message, along with the facts the recipient needs. |

The most direct test of the second-choice rule fixes the number of extra reads separately for each question. On [40 additional construction-pool questions](INTENT.md), assigning those reads by the second choice added 11 correct answers. Uniform assignment at the same per-question budgets would have added 1.62 in expectation. The comparison isolates which profile receives the second read. It leaves open the contribution of representing the selected record as structured evidence.

The observed 20 second reads took 92 reader calls and led to 15 rewrites. Conditioning the comparison on exactly those call counts raises the uniform expectation to 3.35 additional correct answers. On the released advice panel, the second choice led to 34 rewrites. [All three graders](UNIFIED_GRADING.md) agreed that 19 improved. Every one of those 19 concerned a decisive preference that the original reader had ranked as supporting.

An [open-ended search experiment](PROPOSAL.md) kept two proposals per attempt and withheld the original competing tastes from the writer. On the 21 beneficial-use tasks affected, letting those tastes guide proposals raised success from 12 to 19. Giving the writer direct access to those preferences yielded 20. In a job search, knowing which employers to consider can still leave the writer without the user's criteria for comparing cities.

What if all the tastes are optional? In [23 additional paired questions](TASTES.md), a writer instructed to use weak preferences only to suggest options answered 30 of 46 presentations correctly. Withholding the personal evidence yielded 38. The distinction turns on the decision at hand. A preference can help find a feasible option when constraints narrow the choice, yet add an unnecessary condition when many answers already work.

See [the paired development results](UNIFIED.md) and [the delegated writing comparison](VETO.md). The search studies test mechanisms separately.
