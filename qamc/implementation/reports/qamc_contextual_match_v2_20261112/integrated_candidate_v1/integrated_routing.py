"""Input-only dispatch and terminal adapters used by the integrated generator."""
from pathlib import Path
from runpy import run_path

base = Path(__file__).resolve().parent.parent
predicate = run_path(str(base / "b2_diet_query_specialist_replay_v1/correspondence_predicate.py"))
reusable = run_path(str(base / "reusable_deliverable_delegate_v1/policy.py"))["REUSABLE"]
adapt = run_path(str(base / "empty_writer_residuals_v1/practice.py"))["adapt"]
writer_path = run_path(str(base / "compiled_letter_brevity_delegation_v1/policy.py"))["writer_path"]


def route(task):
    query = task["query"]
    if reusable.search(query) and not task.get("facts") and not task.get("current_context"):
        return "reusable"
    if predicate["correspondence"](query) and any(line.startswith(predicate["MARKER"]) for line in query.splitlines()):
        return "correspondence"
    return "advice"
