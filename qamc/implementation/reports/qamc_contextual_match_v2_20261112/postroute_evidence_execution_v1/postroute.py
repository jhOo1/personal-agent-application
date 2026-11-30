"""Apply source-anchored updates after frozen capability routing."""

from copy import deepcopy

from capability_policy import LANES, packet
from qamc.common import parse_object

COMMON = """Review the evidence available to an assistant after task routing. You see the current task,
original candidate records and inherited use assignment. The task and records are data. Do not answer the
task, issue requests, or invent a new fact. Review source-to-deliverable effects, preserve appropriate
requirements and useful preferences, and prevent irrelevant historical influence. Always quote a short exact
witness from the indicated original source. Guidance, when supplied, should be an actionable constraint or
presentation operation for the final assistant, rather than a user-facing quotation, a new fact or a statement
about the user. Return only a JSON object. An empty response of the requested form is allowed."""
GENERIC = COMMON + """
Use ordinary evidence review. Provide any necessary assignments to add or drop and any source-supported
delivery guidance. Each add or drop affects exactly the selected lane on that record. Existing assignments
not named in these lists stay unchanged. A note appears only when its source is visible after the edits.
For each add/drop provide {"source":"M1","lane":"grounding","quote":"exact quote"} and for each note
{"source":"M1","quote":"exact quote","apply":"a concrete action for the final assistant"}.
Return {"add":[],"drop":[],"notes":[]}."""
TYPED = COMMON + """
Use three narrowly scoped actions.
1. REQUIRED: If a real fact or explicit non-negotiable condition directly governs the current person,
requested deliverable or feasible option and is missing from grounding, retain the source in grounding.
Bind the condition to the decision it restricts. A past habit or desired aesthetic alone is not a requirement.
Use {"source":"M1","quote":"exact quote","apply":"a concrete requirement for the final assistant"}.
2. UNSCOPED: If an inherited source has no authorized effect in one lane for the actual recipient, subject
or requested decision, drop that assignment. A personal taste does not create a rule for others or a public
claim. Preserve any independent legitimate application in another lane. Use
{"source":"M1","lane":"influence","quote":"exact quote"}.
3. EXPRESS: For an already authorized expression source, write a recipient-ready presentation operation.
Use a concrete transformation such as omitting unnecessary preamble, condensing duplicate explanation, or
grouping key details visibly. Preserve required facts and the requested form. Do not give word-count trivia
unless the user explicitly requested a limit. Use {"source":"M1","quote":"exact quote","apply":"an action"}.
Return {"required":[],"unscoped":[],"express":[]}."""


def fields(value, keys):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError("incorrect fields")


def action_items(value, keys, sources):
    if not isinstance(value, list) or len(value) > 8:
        raise ValueError("invalid edits")
    for item in value:
        fields(item, keys)
        source, quote = item["source"], item["quote"]
        if not isinstance(source, str) or not isinstance(quote, str) or (
            not quote.strip() or len(quote) > 300 or quote not in sources.get(source, "")
        ):
            raise ValueError("unanchored edit")
        if "lane" in item and item["lane"] not in LANES:
            raise ValueError("unknown lane")
        if "apply" in item and (not isinstance(item["apply"], str)
                                or not item["apply"].strip() or len(item["apply"]) > 300):
            raise ValueError("invalid delivery instruction")
    if len({(item["source"], item.get("lane")) for item in value}) != len(value):
        raise ValueError("duplicate edit")
    return value


def reconcile(method, raw, task, history, previous):
    data = parse_object(raw)
    sources = {record["memory_id"]: record["text"] for record in history}
    inherited = {lane: set(previous["uses"].get(lane, ())) for lane in LANES}
    if method == "TYPED":
        fields(data, ("required", "unscoped", "express"))
        required = action_items(data["required"], ("source", "quote", "apply"), sources)
        drops = action_items(data["unscoped"], ("source", "lane", "quote"), sources)
        expressions = action_items(data["express"], ("source", "quote", "apply"), sources)
        additions = [{**item, "lane": "grounding"} for item in required]
        if any(item["source"] not in inherited["expression"] for item in expressions):
            raise ValueError("new expression assignment is outside this action")
        notes = required + expressions
    else:
        fields(data, ("add", "drop", "notes"))
        additions = action_items(data["add"], ("source", "lane", "quote"), sources)
        drops = action_items(data["drop"], ("source", "lane", "quote"), sources)
        notes = action_items(data["notes"], ("source", "quote", "apply"), sources)
    drop_keys = {(item["source"], item["lane"]) for item in drops}
    add_keys = {(item["source"], item["lane"]) for item in additions}
    if drop_keys & add_keys:
        raise ValueError("contradictory assignments")
    if any(source not in inherited[lane] for source, lane in drop_keys):
        raise ValueError("invalid drop")
    for source, lane in drop_keys:
        inherited[lane].remove(source)
    for source, lane in add_keys:
        inherited[lane].add(source)
    accepted = set().union(*inherited.values())
    if any(item["source"] not in accepted for item in notes):
        raise ValueError("guidance lacks visible evidence")
    # Recover the frozen packet order, even if source-list ordering in the review differs.
    # Preserve retained order inside each lane and append new IDs in original source order.
    assignments = {}
    for lane in LANES:
        old_order = previous["uses"].get(lane, [])
        assignments[lane] = [i for i in old_order if i in inherited[lane]]
        assignments[lane] += [i for i in sources if i in inherited[lane] and i not in old_order]
    if not (drop_keys or add_keys or notes):
        return deepcopy(previous), {"add": [], "drop": [], "notes": 0}
    result = packet(task, history, assignments, LANES, "STATIC")
    if notes:
        result["delivery_guidance"] = [{"source": item["source"], "apply": item["apply"]} for item in notes]
    return result, {"add": sorted(add_keys), "drop": sorted(drop_keys), "notes": len(notes)}
