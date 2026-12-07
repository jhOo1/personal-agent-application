"""One candidate entry. Selection depends only on the current task and supplied memory."""
from pathlib import Path
from runpy import run_path
import sys
import json

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))
import qamc  # Resolve the runtime before historical adapters extend sys.path.

base = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(base / folder) for folder in ("source_exclusion_rescue_v1",
    "b2_diet_query_specialist_replay_v1", "correspondence_selector_shortcut_v1")]
from exclusion_policy import generate as incumbent
from serve_compiled_letter import MARKER, compiled_request
from serve_correspondence import correspondence, generate_bounded
from serve import exchange, read_message, send

from integrated_routing import adapt, route, writer_path
from qamc.common import parse_object
from qamc.pa.core import Memory, PublicTask, compile_view
from selection_codec import decode_route, decode_grounding, expand
from serve_correspondence import assets


def selected(task, sources, request):
    prompts = json.loads(Path(__file__).with_name("selection_prompts.json").read_bytes())
    query = task["query"]
    memories = tuple(Memory(f"M{i}", item["text"]) for i, item in enumerate(sources, 1))
    public = PublicTask("", query, memories)

    def wire(system, user):
        return dict(model="qwen3.8-flash", temperature=0, max_tokens=8192, stream=True,
                    stream_options={"include_usage": True},
                    messages=[{"role":"system","content":system},{"role":"user","content":user}])

    routed = request("Route", wire(prompts["query"], json.dumps({"query":query}, ensure_ascii=False)))
    if routed["status"] != "OK":
        return routed
    try:
        style = decode_route(routed["answer"], query)["check_history"]
    except (ValueError, KeyError, TypeError):
        return {"status":"INVALID_ROUTE","answer":None}
    payload = public.payload() if style else {"query":query, "memories":[
        {"id":m.memory_id,"text":m.text} for m in memories]}
    choice = request("Select", wire(prompts["style" if style else "grounding"],
                                    json.dumps(payload, ensure_ascii=False)))
    if choice["status"] != "OK":
        return choice
    try:
        if style:
            actions = expand(public, parse_object(choice["answer"]), "V1")
            evidence = [s["text"] for s in compile_view(public, actions, "V1")["source_evidence"]]
        else:
            ids = decode_grounding(choice["answer"], len(memories))
            evidence = [m.text for m in memories if m.memory_id in ids]
    except (ValueError, KeyError, TypeError):
        return {"status":"INVALID_SELECTION","answer":None}
    _, bridge = assets()
    prompt = bridge.render(evidence, "qwen3.8-flash", bridge.blobs["GEPA"].decode())
    return request("Actor", wire(prompt, query))


def generate(task, sources, request, profile_text=None):
    query = task["query"]
    def deliver(stage, wire):
        if stage in ("Actor","Writer"):
            wire = adapt(query,wire)
        return request(stage,wire)
    branch = route(task)
    if branch == "reusable":
        return selected(task,sources,deliver)
    if branch == "correspondence":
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
