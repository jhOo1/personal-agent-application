"""Render a shared option list and enforce a single admitted precondition."""

import json


def exact_quote(quote, text):
    return isinstance(quote, str) and bool(quote.strip()) and quote in text


def one_line(value):
    return isinstance(value, str) and bool(value.strip()) and len(value.splitlines()) == 1


def compatible_scope(guard, task, history, driving_ids):
    if not isinstance(guard, dict):
        return False
    source_id = guard.get("source_id")
    return (
        isinstance(source_id, str)
        and source_id in driving_ids
        and source_id in history
        and exact_quote(guard.get("source_quote"), history[source_id])
        and exact_quote(guard.get("task_quote"), task["query"])
        and one_line(guard.get("condition"))
    )


def classify(option, current_facts):
    status = option.get("status")
    if status == "conflicts" and exact_quote(option.get("witness"), option["text"]):
        return "conflicts"
    if status == "confirmed" and exact_quote(option.get("witness"), current_facts):
        return "confirmed"
    return "unverified"


def render(proposal, task, sources, driving_ids):
    """Return two answers from the same options, with a ledger of conditional actions."""
    groups = proposal.get("groups")
    if not isinstance(groups, list) or not groups:
        raise ValueError("Expected at least one recommendation group")
    history = {source["memory_id"]: source["text"] for source in sources}
    current_facts = task.get("current_context", "") + "\n" + json.dumps(task.get("facts", []), ensure_ascii=False)
    guard = proposal.get("guard")
    enabled = compatible_scope(guard, task, history, driving_ids)
    unconstrained, constrained = [], []
    changes = {"conditional": 0, "excluded": 0, "confirmed": 0}
    for group in groups:
        if not isinstance(group, dict):
            raise ValueError("Expected group object")
        label = group.get("label")
        cards = group.get("options")
        if not one_line(label) or not isinstance(cards, list) or not cards:
            raise ValueError("Expected a heading and nonempty choices")
        plain, guarded = [f"**{label}**"], [f"**{label}**"]
        for option in cards:
            if not isinstance(option, dict) or not one_line(option.get("text")):
                raise ValueError("Expected one nonempty recommendation per entry")
            text = option["text"]
            line = f"- {text}"
            plain.append(line)
            if not enabled:
                guarded.append(line)
                continue
            state = classify(option, current_facts)
            if state == "conflicts":
                changes["excluded"] += 1
            elif state == "confirmed":
                changes["confirmed"] += 1
                guarded.append(line)
            else:
                changes["conditional"] += 1
                guarded.append(f"- 核实「{guard['condition']}」成立后，可考虑：{text}")
        if len(guarded) == 1:
            guarded.append(f"- 先核实「{guard['condition']}」是否成立，再确定这一组选项。")
        unconstrained.append("\n".join(plain))
        constrained.append("\n".join(guarded))
    return {"plain": "\n\n".join(unconstrained), "guarded": "\n\n".join(constrained),
            "guard_accepted": enabled, "changes": changes}
