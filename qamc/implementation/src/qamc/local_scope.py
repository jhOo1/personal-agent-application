"""Isolate invalid references within a task plan or a list of personal aspects."""
import json
from qamc import decision_use as decisions
from qamc import beneficiary_binding as binding


def salvage(task, raw, stage):
    """Keep independently grounded items after the normal parser has exhausted its retries.

    An unsupported reference cannot authorize access. If no decision is grounded,
    the original request still defines a history-free writing task.
    """
    if stage not in ("Plan", "Aspects"):
        raise ValueError("Unsupported reference type")
    plan = stage == "Plan"
    parse = decisions.plan if plan else binding.slots
    cap = 6 if plan else 12
    try:
        items = decisions.array(raw)
    except ValueError:
        items = []
    kept = []
    for item in items:
        try:
            valid = parse(task, json.dumps([item], ensure_ascii=False))[0]
        except (ValueError, TypeError, KeyError):
            continue
        valid.pop("index")
        if valid not in kept:
            kept.append(valid)
        if len(kept) == cap:
            break
    if plan and not kept:
        kept = [dict(kind="independent", anchor=task["query"])]
    result = json.dumps(kept, ensure_ascii=False)
    parse(task, result)
    return result
