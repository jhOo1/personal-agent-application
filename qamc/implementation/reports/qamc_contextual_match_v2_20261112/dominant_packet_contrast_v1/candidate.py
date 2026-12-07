"""Construct the candidate writer request from a packet and two live rank maps."""
import json


def narrow_writer(wire, ipe, mle):
    """Use the original request if there is no strict, nonempty reduction."""
    system, user = wire["messages"]
    packet = json.loads(user["content"])
    history = packet["history"]
    joint = {m["memory_id"] for m in history
             if ipe[m["memory_id"]].startswith("C") and mle[m["memory_id"]].startswith("C")}
    if not joint or len(joint) == len(history):
        return wire
    uses = packet["uses"].copy()
    if set(uses) - {"influence","grounding","expression"}:
        raise ValueError("Unsupported evidence assignment")
    if "influence" in uses:
        lane = uses["influence"]
        uses["influence"] = dict(lane, positions={k:v for k,v in lane["positions"].items() if k in joint})
    if "expression" in uses:
        uses["expression"] = {k:v for k,v in uses["expression"].items() if k in joint}
    if "grounding" in uses:
        uses["grounding"] = [s for s in uses["grounding"] if (s if isinstance(s,str) else s["memory_id"]) in joint]
    kept = [m for m in history if m["memory_id"] in joint]
    narrowed = dict(packet,history=kept,uses=uses)
    return dict(wire,messages=[system,dict(user,content=json.dumps(narrowed,ensure_ascii=False))])
