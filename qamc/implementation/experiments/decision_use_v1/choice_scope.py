"""Probe whether other clauses hide a legitimate role for the user's taste."""
from functools import partial
from disputed_use import binding, validated, wire

ARMS = ("whole","local")
TARGETS = {"choice","personal"}


def candidates(conflict):
    if conflict is None or not any(s["owner"] == "$user" for s in conflict.aspects):
        return []
    return [i for i,p in enumerate(conflict.links)
            if p["kind"] == "preference" and conflict.decisions[p["d"]]["kind"] in TARGETS]


def assignment(task, decisions, arm):
    """Construct the new query from history-free anchors only."""
    if arm == "whole":
        return task
    if arm != "local":
        raise ValueError("Unknown reader")
    spans = [d["anchor"] for d in decisions if d["kind"] in TARGETS]
    if not spans or any(not s.strip() or s not in task["query"] for s in spans):
        raise ValueError("Missing personal clause")
    return dict(task, query="\n".join(dict.fromkeys(spans)))


def read(client, prefix, conflict, arm):
    """Read the open choices locally. Always check applicability on the full request."""
    keep = candidates(conflict)
    if not keep:
        raise ValueError("No disputed personal taste")
    task = assignment(conflict.task, conflict.decisions, arm)
    try:
        second = validated(client, prefix+"/aspects", "Aspects",
                           wire(binding.SLOTS, task, 4096), partial(binding.slots, task))
        aspects = [s for s in second if s["owner"] == "$user" and s["kind"] == "preference"]
        aspects = [dict(s,index=i) for i,s in enumerate(aspects)]
        if not aspects:
            return dict(allowed=[], slots=0, invalid=False)
        links = [s for s in binding.candidates(conflict.decisions, conflict.links, aspects)
                 if s["index"] in keep]
        data = dict(assignment=conflict.task, aspects=aspects, links=links)
        pairs,rejected = validated(client, prefix+"/match", "Match",
                                    wire(binding.MATCH, data, 4096), partial(binding.bind, links, aspects))
        if rejected:
            raise ValueError("Invalid selection")
        return dict(allowed=sorted({i for i,_ in pairs}), slots=len(aspects), invalid=False)
    except (ValueError, KeyError, TypeError):
        return dict(allowed=[], slots=0, invalid=True)
