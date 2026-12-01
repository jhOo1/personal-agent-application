"""Shared task planning over the current request and fixed facts."""
from qamc.common import parse_object

PLANNER = """Prepare the task solution before consulting user history. Use only the current request and facts.
Identify the requested deliverable, truly fixed requirements, still-open decisions, and what a usable answer
must contain. Include task-required recipient or affected people when clear. Do not assert that an action,
attachment or appointment happened unless the current facts establish it. Do not draft the final answer.
Return only JSON with these exact keys: {"deliverable":"","requirements":[],"open_decisions":[],"delivery_checks":[]}.
Write concise items, preserve genuine uncertainty and never use inferred preferences as facts."""

ACTOR_ADDENDUM = """
Use the task_expert plan as a provisional interpretation of the CURRENT REQUEST. Validate it against the
request and current facts. The open decisions can be resolved with eligible memory when material. The task
expert contributes no new facts and does not authorize applying a private preference to a shared decision.
Do not expose the plan itself or leave out requested parts of the deliverable."""


def task_plan(reply):
    result = parse_object(reply)
    if not isinstance(result, dict) or set(result) != {
        "deliverable", "requirements", "open_decisions", "delivery_checks"
    }:
        raise ValueError("Wrong task plan fields")
    if (not isinstance(result["deliverable"], str) or not result["deliverable"].strip()
            or len(result["deliverable"]) > 700):
        raise ValueError("Expected one concise deliverable")
    for key in ("requirements", "open_decisions", "delivery_checks"):
        values = result[key]
        if (not isinstance(values, list) or len(values) > 12 or
                any(not isinstance(item, str) or not item.strip() or len(item) > 500 for item in values)):
            raise ValueError("Expected concise task plan lists")
    return result
