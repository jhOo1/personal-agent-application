"""One candidate entry. Selection depends only on the current task and supplied memory."""
from pathlib import Path
from runpy import run_path
import sys
import qamc  # Resolve the restored runtime before historical adapters extend sys.path.

base = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(base / folder) for folder in ("source_exclusion_rescue_v1",
    "b2_diet_query_specialist_replay_v1", "correspondence_selector_shortcut_v1")]
from exclusion_policy import generate as incumbent
from serve_compiled_letter import MARKER, compiled_request
from serve_correspondence import correspondence, generate_bounded
from serve import exchange, read_message, send

adapt = run_path(str(base/"empty_writer_residuals_v1/practice.py"))["adapt"]
writer_path = run_path(str(base/"compiled_letter_brevity_delegation_v1/policy.py"))["writer_path"]
reusable = run_path(str(base/"reusable_deliverable_delegate_v1/policy.py"))["REUSABLE"]


def selected(task, sources, request):
    from persist_grounding_gepa_wires import input_requests, select, actor_request, transfer, smoke
    case = {"uid": ""}
    public = {"query":task["query"], "memories":[s["text"] for s in sources]}
    config = {"protocols":{"qwen":{"model":"qwen3.8-flash","namespace":"serving",
        "stages":{s:{"temperature":0,"max_tokens":8192} for s in ("Actor","Selector")}}}}
    wires = input_requests(case,public,config)
    routed = request("Route",wires["query"])
    if routed["status"] != "OK":
        return routed
    try:
        style = transfer.confirmation.route.decode(routed["answer"],public["query"])["check_history"]
    except (ValueError,KeyError,TypeError):
        return {"status":"INVALID_ROUTE","answer":None}
    choice = request("Select",wires["style" if style else "grounding"])
    if choice["status"] != "OK":
        return choice
    try:
        evidence = select(case,public,routed["answer"],choice["answer"])
    except (ValueError,KeyError,TypeError):
        return {"status":"INVALID_SELECTION","answer":None}
    prompt = (smoke.UP/"prompts/defensive/GEPA_optimized.txt").read_text()
    return request("Actor",actor_request(case,public["query"],evidence,config,prompt))


def generate(task, sources, request, profile_text=None):
    query = task["query"]
    def deliver(stage, wire):
        if stage in ("Actor","Writer"):
            wire = adapt(query,wire)
        return request(stage,wire)
    if reusable.search(query) and not task.get("facts") and not task.get("current_context"):
        return selected(task,sources,deliver)
    if correspondence(query) and any(line.startswith(MARKER) for line in query.splitlines()):
        wire = compiled_request(task,sources,profile_text)
        if writer_path(wire,[s["text"] for s in sources]) == "compiled":
            return deliver("Actor",dict(wire,temperature=1.0))
        def letter(stage, payload):
            return deliver(stage,dict(payload,temperature=1.0) if stage=="Actor" else payload)
        return generate_bounded(task,sources,letter)
    return incumbent(task,sources,deliver)


if __name__ == "__main__":
    data = read_message()
    send({"result":generate(data["task"],data["sources"],exchange,data.get("profile_text"))})
