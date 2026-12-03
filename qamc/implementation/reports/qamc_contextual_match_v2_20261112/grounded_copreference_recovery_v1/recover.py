"""Writer-input adapter for a partially decoded preparation response."""
from copy import deepcopy
import json
from pathlib import Path
import sys

SIBLINGS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SIBLINGS / "b2_top_rank_recovery_v1"))
from recovery import prefixes


def writer_request(original, source_rows, active, preparation):
    """Retain the writer's settings and promote only omitted raw grounding text."""
    if preparation.get("status") != "OK" or set(active) != {"grounding", "influence"}:
        return original
    ranks = prefixes(source_rows, active, preparation["answer"])
    if not ranks:
        return original
    try:
        packet = json.loads(original["messages"][1]["content"])
    except (ValueError, TypeError):
        return original
    if not isinstance(packet, dict) or set(packet.get("uses", {})) != {"grounding"}:
        return original
    grounded = packet["uses"]["grounding"]
    visible = {r["memory_id"] for r in packet["history"]}
    heads = {mid for mid, order in ranks.items() if order.startswith("C")}
    if not heads.intersection(grounded):
        return original
    extras = [r for r in source_rows if r["memory_id"] in heads - visible]
    if not extras:
        return original
    packet["history"].extend({k:r[k] for k in ("memory_id","text")} for r in extras)
    grounded.extend(r["memory_id"] for r in extras)
    amended = deepcopy(original)
    amended["messages"][1]["content"] = json.dumps(packet, ensure_ascii=False)
    return amended


def run_generator(task, sources, dispatch):
    """Run the frozen generator with an interceptor on the two relevant stages."""
    from recovery import frozen
    state = {}
    def request(stage, wire):
        if stage == "PacketPreparation":
            result = dispatch(stage, wire)
            state["active"] = json.loads(wire["messages"][1]["content"])["active"]
            state["preparation"] = result
            return result
        if stage == "Writer" and "preparation" in state:
            wire = writer_request(wire, sources, state["active"], state["preparation"])
        return dispatch(stage, wire)
    return frozen.generate(task, sources, request)
