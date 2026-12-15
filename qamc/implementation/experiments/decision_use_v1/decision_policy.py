"""A personal agent can keep the existing response or authorize one writing request.

The public task and records determine the kind of intervention. A key identifies
a replay namespace only. Decisions never read grades, task IDs or reference roles.
"""
import unified as base
import commission_gate as writing

Incumbent = base.Incumbent


def action(task, records):
    original = base.branch(task, records)
    if original == "keep" and writing.eligible(task, records):
        return "check_authority"
    return original


def request(client, key, task, records, state):
    """Return None to keep the incumbent. Otherwise supply the complete writer input."""
    if action(task, records) == "check_authority":
        # In delegated writing a positive decision preserves the original workflow.
        # With no authorized use, the writer sees the task plan alone.
        return writing.request(client, key, task, records)
    return base.request(client, key, task, records, state)
