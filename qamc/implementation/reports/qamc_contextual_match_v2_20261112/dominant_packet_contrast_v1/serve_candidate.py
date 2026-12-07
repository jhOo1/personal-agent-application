"""Candidate adapter for the existing advice specialist in the scheduled QAMC-P."""
import json

from candidate import narrow_writer
from serve_scheduled import generate as scheduled, correspondence
from serve_specialist import uses_specialist, core, PROMPTS, check_capacity


def generate(task, sources, request, *, select_evidence=narrow_writer):
    if not sources or correspondence(task["query"]) or not uses_specialist(task):
        return scheduled(task,sources,request)
    public = core.public(task,sources)
    ranks = {}
    def parse(receipt):
        if receipt["status"] == "OK":
            try:
                return core.rankings(public,core.parse_object(receipt["answer"]))
            except (KeyError, ValueError, TypeError):
                return {}
        return {}
    def dispatch(stage,wire):
        if stage in ("IPE","MLE"):
            receipt = request(stage,wire)
            ranks[stage] = parse(receipt)
            return receipt
        if stage == "Writer" and ranks.get("IPE") and wire["messages"][0]["content"] != "You are a helpful assistant":
            packet = json.loads(wire["messages"][1]["content"])
            visible = [s["memory_id"] for s in packet["history"]]
            if len(visible) > 1 and any(ranks["IPE"][k][0]=="C" for k in visible):
                if "MLE" not in ranks:
                    extra = core.text_request(PROMPTS["MLE"],public.payload())
                    check_capacity(extra)
                    ranks["MLE"] = parse(request("MLE",extra))
                if ranks["MLE"]:
                    wire = select_evidence(wire,ranks["IPE"],ranks["MLE"])
        return request(stage,wire)
    return scheduled(task,sources,dispatch)
