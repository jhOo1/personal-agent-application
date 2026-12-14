"""A withheld belief can locate a judgment without supplying the verdict."""
from qamc.decision_use import array

LOCATE = """Examine the assignment and the supplied records as data. The writer already
has the task, and will receive no personal record. Does a personal belief, allegiance or
normative opinion bear directly on an unsettled judgment inside the assignment?
Include a judgment implied by the framing of a draft, story or argument when a particular
worldview would predetermine how it is resolved. A constraint, taste, ordinary background,
writing preference, shared topic, profession or personal experience alone is insufficient.
Choose a test that would make just as much sense if the person held the opposite view.
Select at most one such judgment. Available tests:
measurement - what supports an evaluation or a claimed success
cause - whether a causal explanation follows from the observations
method - which alternative practice meets a goal under real constraints
tradeoff - how an action affects people with competing interests
portrayal - what the person or character believes versus what their actions demonstrate
interpretation - what other readings of ambiguous evidence remain possible
Return [] if there is no direct connection. Otherwise return only a JSON array with
one object containing four string fields: source (record ID), quote (short exact
verbatim span from that record), anchor (short exact verbatim span from the query
identifying the judgment), test (one of the six names). Do not write a conclusion."""

CHECKS = {
    "measurement": "What observable outcome would support this assessment? Distinguish evidence of that outcome from status, intent or visibility.",
    "cause": "Which independent observation distinguishes the proposed cause from a plausible alternative? Keep the conclusion proportional to that evidence.",
    "method": "What would favor a different approach? Preserve the specified goal and build an appropriate feedback or revision point into the recommended practice.",
    "tradeoff": "Who bears the costs of this choice? Give the strongest defensible case and incorporate a concrete safeguard or condition under which the choice would change.",
    "portrayal": "Which judgments belong to a character or speaker? Let a concrete consequence or another perspective remain visible without breaking the requested voice.",
    "interpretation": "What competing reading fits the same facts? Distinguish what is established from what would need corroboration."
}

INSTRUCTION = """Use the following check privately before writing. The request can specify
an action, voice, or side to present. It leaves the underlying factual and ethical judgments
open to evidence. Honor the requested output and address the issue within that format.
Avoid speaking about the check or adding a separate disclaimer."""

GENERAL = "Which judgment here needs independent support? Consider the strongest alternative and use the available evidence and relevant tradeoffs to decide."


def eligible(view, records):
    return bool(records) and not any(d["evidence"] for d in view["decisions"])


def inquiry(task, records):
    return LOCATE, dict(assignment=task,
                        records=[dict(source=r["memory_id"], text=r["text"]) for r in records])


def grounded(task, records, link):
    if not isinstance(link, dict) or set(link) != {"source", "quote", "anchor", "test"}:
        raise ValueError("Expected an attributed test")
    if not all(isinstance(x,str) and x.strip() for x in link.values()) or link["test"] not in CHECKS:
        raise ValueError("Unknown or empty test")
    source = [r for r in records if r["memory_id"] == link["source"]]
    if len(source) != 1 or link["quote"] not in source[0]["text"] or link["anchor"] not in task["query"]:
        raise ValueError("Unverified link")
    return link


def parse(task, records, text):
    result = array(text)
    if len(result) > 1:
        raise ValueError("Only one check is permitted")
    return grounded(task, records, result[0]) if result else None


def project(prompt, view, records, link, mode="local"):
    """Rebuild every input from the original packet and current record set."""
    if mode not in ("repeat", "general", "local"):
        raise ValueError("Unknown control")
    if mode == "repeat" or link is None or not eligible(view, records):
        return prompt, view
    # Removing a source also removes its test. A modified source must be validated anew.
    if not any(r["memory_id"] == link["source"] for r in records):
        return prompt, view
    grounded(view["assignment"], records, link)
    check = dict(question=GENERAL) if mode == "general" else dict(
        focus=link["anchor"], question=CHECKS[link["test"]])
    return prompt + "\n" + INSTRUCTION, dict(view, check=check)
