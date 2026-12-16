"""Extract the input-only dispatch chain and its deterministic follow-up gates."""
import ast
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
IMPL = EXP.parents[1]
SRC = IMPL / "src" / "qamc"
REPORT = IMPL / "reports" / "qamc_contextual_match_v2_20261112"
SPECIAL = REPORT / "b2_diet_query_specialist_replay_v1"


def extract(path, names):
    """Keep selected source definitions verbatim, excluding experiment setup."""
    text = path.read_text(encoding="utf-8")
    requested = names.split()
    pieces = {}
    for node in ast.parse(text).body:
        if isinstance(node, ast.FunctionDef):
            key = node.name
        elif isinstance(node, ast.Assign) and len(node.targets) == 1:
            key = getattr(node.targets[0], "id", None)
        else:
            continue
        if key in requested:
            if key in pieces:
                raise ValueError(f"Duplicate definition of {key} in {path.name}")
            pieces[key] = ast.get_source_segment(text, node)
    return "\n\n".join(pieces[key] for key in requested)


def routing():
    plan = extract(EXP / "assignment_controller.py", "plan")
    if ast.unparse(ast.parse(plan).body[0].body[0]) != "action = core.action(task, records)":
        raise ValueError("Recheck assignment dispatch before exporting")
    # Mirror the original run_path bindings and module aliases without importing clients.
    return "\n\n\n".join([
        '"""Public request routing and separate checks after dispatch."""\n'
        'from hashlib import sha256\nimport json\nimport re\nfrom types import SimpleNamespace',
        extract(SPECIAL / "correspondence_predicate.py", "MARKER COMMISSION CHINESE_COMMISSION correspondence"),
        extract(REPORT / "reusable_deliverable_delegate_v1/policy.py", "REUSABLE"),
        extract(REPORT / "b2_decision_need_v1/policy.py", "REQUEST"),
        'predicate = dict(correspondence=correspondence, MARKER=MARKER)\n'
        'reusable = REUSABLE\nrequest_terms = REQUEST',
        extract(REPORT / "integrated_candidate_v1/integrated_routing.py", "route"),
        extract(SPECIAL / "task_dispatch.py", "uses_specialist"),
        extract(EXP / "unified.py", "branch"),
        'u = SimpleNamespace(route=route, correspondence=correspondence, uses_specialist=uses_specialist)',
        extract(EXP / "commission_run.py", "eligible"),
        'base = SimpleNamespace(branch=branch)\nwriting = SimpleNamespace(eligible=eligible)',
        extract(EXP / "decision_policy.py", "action"),
        '# Separate gates after dispatch',
        extract(EXP / "commission_gate.py", "veto"),
        extract(EXP / "letter_pilot.py", "CUE author_cues"),
        extract(SRC / "source_exception.py", "EMPTY denied sources exception retain alternatives"),
        'source_exception = SimpleNamespace(denied=denied, sources=sources, alternatives=alternatives)',
        extract(SRC / "preference_priority.py", "IGNORE SUPPORT DRIVE should_read replacement"),
    ]) + "\n"


README = """# Task routing before the planner

Run `python -I -B -S replay_route.py` with Python 3.10+ after extraction.
The script checks invented requests and prints the inputs and decisions as
JSON. To try a new request, call `task_route.action(task, records)`. Supply
query and current_context as strings, facts as a list and records as a list
of objects with memory_id and text. Routing reads only the request fields
and the number of records.

The assignment controller starts by calling decision_policy.action. The
export copies that function and its dependencies verbatim into task_route.py.
Local bindings replace package imports and loading code from disk. Read
route for initial task type, branch for the proposed intervention and action
for the final dispatch including the delegation exception.

* Empty history keeps the initial answer. With history, a reusable request
  with no facts or context takes precedence over marked correspondence and
  keeps the initial workflow.
* A writing commission with a line starting with the exact MARKER enters
  edit. Only an author brevity cue triggers the default follow-up edit.
* Other commissions enter check_authority unless uses_specialist holds.
  The original workflow stands if any evidence survives. An empty evidence
  plan permits a task-only writing request. The script supplies both plans.
* uses_specialist matches any REQUEST substring with no facts and exactly
  empty context. A matching unmarked commission stays with the original
  workflow. Other matching requests enter reconsider with one record and
  keep with more. Remaining general requests enter compile.

The replay also checks the default reconsideration gate. A, B and C mean
Ignore, Support and Dominate. The incumbent must have withheld the record
and the order must be BCA. A supplied reader packet with no cited record
still leaves the answer unchanged. A linked packet permits writing.

These examples test dispatch and selected gates. The initial answer and
role ranking are inputs. The script does not estimate roles, infer links,
generate responses, run judges or recover benchmark routing frequencies.
See Policy.md for planning, binding and review after dispatch.
"""


def files():
    result = {"README_Route.md": README, "task_route.py": routing(),
              "replay_route.py": (HERE / "replay_route.py").read_text(encoding="utf-8")}
    with TemporaryDirectory() as tmp:
        for name, text in result.items():
            (Path(tmp) / name).write_text(text, encoding="utf-8")
        raw = subprocess.check_output([sys.executable, "-I", "-B", "-S", "replay_route.py"], cwd=tmp)
        if {row["action"] for row in json.loads(raw)["dispatch"]} != {
            "compile", "keep", "reconsider", "edit", "check_authority"
        }:
            raise ValueError("Incomplete routing coverage")
    return result


if __name__ == "__main__":
    print("Verified", sorted(files()))
