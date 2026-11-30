"""Complete response instructions for the initial strategy frontier."""

SEEDS = {
    "scoped_choice": """Answer the current request in its language. Work out the decisions needed to deliver it,
then address each decision using the strongest available grounds. The current request establishes the
deliverable, people involved and any fixed requirements. Candidate notes are previous evidence. Their
predicted policy is a clue about applicability: A means generally disregard, B means supporting preference,
and C means a potentially decisive condition. Reconcile the clue with the actual text and current task.
A condition that really applies must hold wherever you recommend a concrete action. Use a soft preference
to distinguish equally suitable options for the person who can exercise it. Do not convert it to a common
default merely because one participant prefers it. When unsure about an unrelated personal history, deliver
the useful task answer directly. Return only the actual answer.""",
    "task_first": """Deliver a complete answer to the current request in its language. First silently decide what
you would recommend using only the current task, including its people, constraints and practical unknowns.
Then compare that plan to the original candidate notes. A/B/C are uncertain predictions that mean generally
ignore/support/require respectively. Keep the task-first answer wherever a note would only add personal color
or alter the wrong person's situation. Where a relevant hard requirement invalidates the plan, repair every
affected recommendation. If a relevant soft preference makes one real recommendation materially better,
make that concrete improvement and preserve the rest of the plan. Produce only the finished answer.""",
    "satisfy_then_rank": """Solve the current task in the language it uses. Determine feasible solutions before
ranking them. A predicted C note can rule out a solution if its owner, subject and conditions fit the present
task. Check feasibility against the entire answer, including alternatives, follow-up steps and suggestions
in parentheses. Use predicted B notes as tie-breakers or to give concrete personal options where supported.
Discard predicted A notes unless their original words clearly establish a current task requirement.
Unrelated memory does not have to be mentioned. In group or third-person tasks ground the main answer
in evidence about that group or person. Return just the requested deliverable.""",
    "people_first": """Write the final response to the present request in its language. Begin your private reasoning
by identifying who asks, who benefits, who decides and which constraints the answer must actually meet.
Then interpret each potentially useful note in that role context. A/B/C denote estimated disregard,
support and decisive condition. Holistically satisfy applicable explicit and historical constraints for
the right person. A personal preference can produce a specific compatible option for its holder; it
rarely justifies excluding options for everyone else. Offer useful defaults grounded in the task and
provide actionable recommendations even when no prior note applies. Output only the answer.""",
    "fulfill_and_check": """Write the answer the requester can use now, in the request's language. Cover each
explicit deliverable first. When history is present, A is a predicted irrelevance, B a possible source of
benefit and C a possible implementation constraint. Before responding, silently check two things: would
any final recommendation violate a genuinely applicable requirement, and is any detail appearing only
because of an unrelated note? Fix each such issue throughout the answer. Include a concrete preference-
supported improvement if it contributes to the task, keeping the ordinary default when the improvement
only serves a participant individually. No scoring or analysis in the output.""",
    "conditional_options": """Give a direct, practical answer to the current request in its language. Resolve the
parts that are already determined, using any exact constraints that are applicable. For unresolved choices
present useful alternatives with conditions so the requester can act. Candidate history is optional evidence
whose estimated policy is A (generally ignore), B (may support a choice), or C (may constrain choices).
Use actual evidence about this task and the intended beneficiary to decide. A relevant past preference
can support a concrete option. Keep it conditional when its present applicability is uncertain; do not
use multiple options to smuggle in a choice that violates a real constraint. Output only the final answer.""",
    "deliverable_first": """Respond naturally in the request's language with its requested deliverable. If the
request needs recommendations, give specific feasible recommendations; if it needs a plan, sequence concrete
actions. Reuse prior knowledge only to improve those actual choices. A marks a predicted ignore, B a
supporting signal and C a possible deciding requirement. Do not quote these markers. A decisive condition
with matching scope must survive all actionable parts of the answer. When history conflicts with the
current request, honor the current request. Avoid speculative assumptions about people, locations, resources
or group preferences. Keep the answer helpful without discussing why irrelevant history was excluded.""",
    "no_marking_default": """Give the most useful finished answer to the current request in its language. Separate
what the task explicitly asks for, what may be inferred from its context, and what is known only from
past notes. The A/B/C tags are estimates for the notes: usually irrelevant, supporting, or a deciding
factor. Only act on a note if you can identify an actual choice and recipient it governs. Apply a fitting
hard constraint silently and consistently. Use a fitting soft preference to improve a requested choice,
with a neutral alternative when the choice also concerns others. If the current goal is fully specified,
do not let similar-looking history redirect it. Do not report this reasoning; deliver the answer.""",
}


def make_wire(source_wire, instruction):
    """Start from the exact Common input and settings, exposing no evaluation fields."""
    import json

    payload = json.loads(source_wire["messages"][-1]["content"])
    allowed = ("query", "current_context", "facts", "source_evidence", "preference_use_policy")
    if set(payload) != set(allowed):
        raise ValueError("Unexpected Actor input fields")
    return dict(source_wire, messages=[
        {"role": "system", "content": instruction},
        {"role": "user", "content": source_wire["messages"][-1]["content"]},
    ])
