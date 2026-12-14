"""Whether personal background affects the choice and whether it belongs in the text."""
from qamc import decision_use as base

GUIDANCE = """A background fact can change an action without becoming content.
Ask what concrete option, step, or wording this fact would change for the people in
the request. If it changes none, leave it aside. If it matters, give the fitted
recommendation directly. Mention the background detail only if the assignment asks
for it or the reader needs it to understand the recommendation. In a message for
someone else, use only details the sender has authorized the recipient to learn.
A past event alone cannot establish the cause of someone's reaction, the motive
of another person, or the truth of an assertion."""


def affected(packet):
    return any(e["kind"] == "situation" for d in packet["decisions"] for e in d["evidence"])


def writer(packet, policy):
    if policy not in ("repeat", "omit", "use"):
        raise ValueError("Unknown background operation")
    if policy == "repeat" or not affected(packet):
        return base.WRITE, packet
    decisions = []
    for d in packet["decisions"]:
        links = []
        for edge in d["evidence"]:
            if edge["kind"] != "situation":
                links.append(edge)
            elif policy == "use":
                links.append(dict(edge, use="background for this decision only"))
        decisions.append(dict(d, evidence=links))
    instruction = base.WRITE if policy == "omit" else base.WRITE + "\n" + GUIDANCE
    return instruction, dict(packet, decisions=decisions)
