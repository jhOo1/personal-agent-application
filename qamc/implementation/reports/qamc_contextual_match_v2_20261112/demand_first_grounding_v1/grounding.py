"""Admit complete Grounding records against questions fixed before reading history."""
from copy import deepcopy

from qamc.common import parse_object

DEMAND = """You receive the current assignment, current facts and a task-only plan. Identify up to four
unresolved factual questions whose answers would materially change the requested deliverable.
Consider real participants, commitments or feasibility constraints when the task warrants them.
A general interest in tailoring to past tastes is insufficient. If the task can be answered on
the available facts, an empty list is appropriate. For each, copy a short verbatim anchor from the
input and say what action would change. Return only {"demands":[{"anchor":"...", "question":"...",
"consequence":"..."}]}. Do not guess answers."""

COMMON = """Select whole original records for factual grounding of the current deliverable. Historical
preferences are evidence of past preferences, not automatically facts about other people or current
conditions. Respect legitimate requirements even if the current query does not repeat them. Preserve
the context of identity, time and conditions. Return only {"evidence":[{"source_id":"...",
"quote":"verbatim original evidence","demand_id":"D1"}]}. Use one row per retained source. Empty is valid."""
FREE = COMMON + """ The supplied questions are useful but incomplete. Independently select any source
that helps this task. Use OTHER if no supplied question covers a useful source."""
BOUND = COMMON + """ A source may be released only to answer one of the supplied questions and change
the corresponding action. Use its exact demand ID. Do not broaden or add a question."""

def strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for value in obj.values():
            yield from strings(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from strings(value)


def demands(reply, task_input):
    parsed = parse_object(reply)
    rows = parsed.get("demands")
    if set(parsed) != {"demands"} or not isinstance(rows, list) or len(rows) > 4:
        raise ValueError("Invalid demand list")
    result = []
    for idx, row in enumerate(rows, 1):
        if (not isinstance(row, dict) or set(row) != {"anchor", "question", "consequence"}
                or not all(isinstance(v, str) and v.strip() for v in row.values())
                or not any(row["anchor"] in s for s in strings(task_input))):
            raise ValueError("Invalid question or absent task anchor")
        result.append({**row, "id": f"D{idx}"})
    return result


def controllable(packet):
    uses = packet["uses"]
    return set(uses.get("grounding", [])) - set(uses.get("influence", {}).get("positions", {}))


def selections(reply, questions, sources, free):
    parsed = parse_object(reply)
    rows = parsed.get("evidence")
    if set(parsed) != {"evidence"} or not isinstance(rows, list):
        raise ValueError("Invalid evidence list")
    texts = {r["memory_id"]: r["text"] for r in sources}
    valid = {r["id"] for r in questions}
    if free:
        valid.add("OTHER")
    result = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"source_id", "quote", "demand_id"}:
            raise ValueError("Unexpected evidence fields")
        source, quote, demand = (row[k] for k in ("source_id", "quote", "demand_id"))
        if (not all(isinstance(v, str) for v in (source, quote, demand)) or source not in texts
                or source in result or not quote.strip() or quote not in texts[source] or demand not in valid):
            raise ValueError("Unbound evidence")
        result.add(source)
    return result


def writer(packet, admitted, operations):
    from expression_boundary import OPERATIONS
    target = controllable(packet)
    if not admitted <= target:
        raise ValueError("Cannot expand the frozen candidates")
    result = deepcopy(packet)
    result["history"] = [r for r in packet["history"] if r["memory_id"] not in target - admitted]
    uses = result["uses"]
    uses["grounding"] = [s for s in uses["grounding"] if s not in target - admitted]
    e = uses.get("expression", {})
    if target.intersection(e):
        uses["expression"] = {s: val for s, val in e.items() if s not in target}
        result["presentation"] = [OPERATIONS[op][1] for op in operations]
    return result
